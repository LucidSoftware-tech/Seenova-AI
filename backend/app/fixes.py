"""The "what to do" half: the cited pages read, the actions made by rule, wrong facts, proof after a fix.

    read_pages      opens the most cited pages (plain HTTP, no model) and notes which tracked brands each names:
                    "are you on them" for a site, and who is named on each page
    sync            the actions a project's latest check calls for, by rule:
                      listing    a site the answers cite, that a business can be listed on, without the client
                      content    a topic whose questions name competitors and never the client
                      technical  a check its website failed
                      fact       a wrong fact found
                    A rule's action keeps its row from check to check (its `key`), so the client's status stays.
    check_facts     a model reads the answers that name the client against the client's own facts
    write_briefs    a model writes what a page must say, for the content actions without a brief

The two that use a model run only inside a live weekly check.
"""

from __future__ import annotations

import datetime
import re
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Callable, Dict, List, Optional, Tuple
from urllib.parse import urlparse

from sqlalchemy import select
from sqlalchemy.orm import Session as Db

from . import cache, domains, engines, metrics, overview, projects, research, translate, website
from .db import Action, Answer, Brand, Mention, Project, Prompt, Run, SessionLocal, Slot, WrongFact, now
from .engines import web
from .firstrun import STR, arr, obj

MAX_LISTINGS = 8
# The cited pages read a check, the first page of every site before the second of any (30 since 6 Dec 2026: 15 left a
# quarter of the sites a business can be listed on unread, each said not to name the client)
PAGES_TO_READ = 30
# Sites that show a post only to a reader who is logged in: their page read without a login is the login screen
LOGIN_ONLY = ("instagram.com", "facebook.com", "tiktok.com", "linkedin.com", "x.com", "twitter.com", "threads.net")
STEP_COUNT = 3  # `ACTION_STEP_COUNT` in the frontend
STATUSES = ("new", "in_progress", "done", "declined")
IMPACTS = ["high", "medium", "low"]
PAGE_TYPES = ("home", "service", "prices", "article", "about", "other")
PRICE_WORDS = ("price", "narx", "цен", "стоим", "tarif", "тариф", "qancha", "сколько")
# How much a fix to the website weighs: what stops AI reading the site, or answering about prices, first; the SEO
# audit's housekeeping last (23 Nov 2026)
CHECK_IMPACT = {
    "ai_bots_blocked": "high",
    # The pages' words only with JavaScript: most AI crawlers read an empty page (25 Nov 2026)
    "js_only": "high",
    "prices_as_images": "high",
    "no_prices": "high",
    "one_language": "high",
    "no_business_markup": "medium",
    "contacts_missing": "medium",
    "no_faq": "medium",
    "weak_meta": "medium",
    "no_sitemap": "low",
    "no_llms_txt": "low",
}


# --- the cited pages -----------------------------------------------------------------------------------


def _on_page(page: Optional[Tuple[str, Any, str]], domain: str, brands: List[Brand], client: Brand) -> Optional[List[str]]:
    """The tracked brands a cited page names, or None when it wasn't read: it didn't answer, or it showed a login screen
    or next to nothing without JavaScript (under `website.THIN_PAGE_WORDS` words, the website reading's rule), so it
    says nothing of who is on it. The client named is found however short the page."""
    if page is None:
        return None
    named = [brand.id for brand in brands if web.names(page[0], [brand.name, *(brand.aliases or [])])]
    if client.id in named:
        return named
    login = any(domain == site or domain.endswith(f".{site}") for site in LOGIN_ONLY)
    return None if login or len(page[0].split()) < website.THIN_PAGE_WORDS else named


def read_pages(project_id: str, run_id: str, again: bool = False) -> None:
    """Reads the run's most cited pages on sites a business can be listed on (`domains.PLACEABLE`), the first page of
    every site before the second of any, PAGES_TO_READ at most, and keeps who each names: whether the client is there,
    and which competitors are; None for a page that couldn't be read (`_on_page`). 6 Dec 2026, the audit: a site past
    the pages read, one that didn't answer and a login screen each read as a site whose pages don't name the client.
    `again`: the pages read before are read again (`python -m app.admin recheck`)."""
    with SessionLocal() as db:
        project, run = db.get(Project, project_id), db.get(Run, run_id)
        if project is None or run is None:
            return
        brands = projects.brands_of(db, project_id)
        client = next(brand for brand in brands if brand.own)
        report = projects.report(db, project, run_id=run_id)
        sites = [source for source in report["topSources"] if source["domainType"] in domains.PLACEABLE]
        pages = [(source["domain"], source["pages"][rank]["url"]) for rank in range(2) for source in sites if len(source["pages"]) > rank]
        known = dict(run.sources or {})
        if not again:
            pages = [(domain, url) for domain, url in pages if url not in ((known.get(domain) or {}).get("pages") or {})]
        pages = pages[:PAGES_TO_READ]
    if not pages:
        return
    with ThreadPoolExecutor(max_workers=5) as pool:
        fetched = list(pool.map(lambda page: web.fetch(page[1]), pages))
    with SessionLocal() as db:
        run = db.get(Run, run_id)
        sources = {domain: dict(found) for domain, found in (run.sources or {}).items()}
        for (domain, url), page in zip(pages, fetched):
            # A site's type is read from `domains` whenever the report is made: only what was found is kept here
            site = sources.setdefault(domain, {"brandListed": False})
            named = _on_page(page, domain, brands, client)
            site["pages"] = {**(site.get("pages") or {}), url: named}
            if named and client.id in named:
                site["brandListed"] = True
        run.sources = sources
        db.commit()


# --- the actions ---------------------------------------------------------------------------------------


def _named(result: Dict[str, Any], brand_id: str) -> int:
    return sum(1 for answer in result["answers"] if any(mention["brandId"] == brand_id for mention in answer["mentions"]))


def _cites(result: Dict[str, Any], domain: str) -> int:
    return sum(1 for answer in result["answers"] if any(citation["domain"] == domain for citation in answer["citations"]))


def missing_facts(report: Dict[str, Any], prompt_ids: List[str], most: int = 6) -> List[Dict[str, Any]]:
    """What the research found the rivals' cited pages state and the client's site doesn't, for these questions: each
    fact once, with its quote, the business and the page (`research`, 23 Nov 2026)."""
    found: List[Dict[str, Any]] = []
    # The research over every assistant, then Google's AI Overview's own (5 Dec 2026)
    for item in (report.get("research") or []) + (report.get("googleResearch") or []):
        if item.get("status") != "compared" or item["promptId"] not in prompt_ids:
            continue
        for fact in item.get("missing") or []:
            if all(fact["fact"]["en"].casefold() != kept["fact"]["en"].casefold() for kept in found):
                found.append({**fact, "rival": item["rival"]["name"], "url": (item.get("page") or {}).get("url")})
    return found[:most]


def client_page(report: Dict[str, Any], prompt_ids: List[str]) -> Optional[str]:
    """The client's own page the research found closest to these questions (`clientUrl`), when it is a page of its own
    and not the home page: the page action then improves that page rather than asking for a new one (5 Dec 2026: a clinic
    with a page on its inpatient care was told to write one). The page most of the questions found; None when none."""
    found: Counter = Counter()
    for item in (report.get("research") or []) + (report.get("googleResearch") or []):
        url = item.get("clientUrl")
        if item.get("status") != "compared" or item.get("promptId") not in prompt_ids or not url:
            continue
        path = urlparse(url).path.strip("/")
        # The home page, in any of its languages ("/", "/ru"), is no page about a topic
        if not path or re.fullmatch(r"[a-z]{2}", path):
            continue
        found[url] += 1
    return found.most_common(1)[0][0] if found else None


def _others_named(answer: Dict[str, Any], client: str) -> bool:
    """Whether an answer names some business other than the client: a tracked competitor or one not tracked."""
    return any(mention["brandId"] != client for mention in answer["mentions"]) or bool(answer.get("others"))


def content_allowed(results: List[Dict[str, Any]], client: str, rivals: List[str]) -> bool:
    """Whether a topic's questions call for a page: the client named in none of their answers, and another business
    in at least one. The user's choice of 23 Nov 2026 ("Build the full plan"): no minimum of answers (it was
    `metrics.TOPIC_RANK_ANSWERS`, 3, and a tracked competitor, from 21 Nov), since a free check has one or two a
    topic; each action says how many answers it stands on. The report's topic ranking keeps the minimum."""
    return all(_named(result, client) == 0 for result in results) and any(_others_named(answer, client) for result in results for answer in result["answers"])


def suggested(db: Db, project: Project, report: Dict[str, Any]) -> List[Dict[str, Any]]:
    """What the latest check calls for: key, kind, details, impact and the questions each should move."""
    client = report["project"]["brand"]["id"]
    rivals = [brand["id"] for brand in report["project"]["competitors"]]
    results = report["prompts"]
    total = sum(len(result["answers"]) for result in results)
    found: List[Dict[str, Any]] = []

    for fact in db.scalars(select(WrongFact).where(WrongFact.project_id == project.id)):
        if any(wrong["claim"] == fact.claim for wrong in report["wrongFacts"]):
            # A wrong price or opening hour costs customers directly
            # A brand answer's wrong fact carries its three languages, so a report read in another language than the
            # project's quotes it in that one (5 Dec 2026: an English report quoted it in Uzbek)
            said = fact.details or {}
            texts = {"claim": said["claim"], "correct": said["correct"]} if isinstance(said.get("claim"), dict) and isinstance(said.get("correct"), dict) else None
            found.append({"key": f"fact:{fact.id}", "kind": "fact", "details": {"claim": fact.claim, "correct": fact.correct, **({"texts": texts} if texts else {})}, "impact": "high", "promptIds": [fact.prompt_id] if fact.prompt_id else []})

    # Spec §7, third-party placement: a directory, listing, media, UGC or Telegram site with a known route onto it,
    # citing competitors and not the client (Phase 0 item 0.4). Platform docs, competitor sites, search engines and
    # unclassified sites get no action: the report shows them, to watch
    unlisted = [source for source in report["topSources"] if domains.placeable(source["domainType"], source["route"], source["brandListed"], source["rivals"])]
    for source in unlisted[:MAX_LISTINGS]:
        domain = source["domain"]
        citing = [result for result in results if _cites(result, domain) > 0]
        # Questions where the client is missing come first: those are the ones a listing can win
        citing.sort(key=lambda result: (_named(result, client) > 0, -_cites(result, domain)))
        beside = Counter(mention["brandId"] for result in citing for answer in result["answers"] if any(citation["domain"] == domain for citation in answer["citations"]) for mention in answer["mentions"] if mention["brandId"] in rivals)
        share = source["count"] / total if total else 0
        found.append(
            {
                "key": f"listing:{domain}",
                "kind": "listing",
                # `checked`: whether its cited pages were read (6 Dec 2026): one that wasn't says to look, not "they don't name you"
                "details": {"domain": domain, "sourceType": source["type"], "domainType": source["domainType"], "route": source["route"], "answers": source["count"], "competitorIds": [brand_id for brand_id, _ in beside.most_common()], "checked": bool(source["checked"])},
                # A site cited by a tenth of the answers or more is worth the most
                "impact": "high" if share >= 0.1 else "medium" if share >= 0.05 else "low",
                "promptIds": [result["prompt"]["id"] for result in citing],
            }
        )

    # A page about every topic where the answers name other businesses and never the client (`content_allowed`, the
    # user's choice of 23 Nov 2026; until then only with 3 answers and a tracked competitor)
    for topic in dict.fromkeys(result["prompt"]["topic"] for result in results if result["prompt"]["topic"]):
        theirs = [result for result in results if result["prompt"]["topic"] == topic]
        if not content_allowed(theirs, client, rivals):
            continue
        ids = [result["prompt"]["id"] for result in theirs if any(_others_named(answer, client) for answer in result["answers"])]
        found.append({"key": f"content:{topic.casefold()}", "kind": "content", "details": {"topic": topic, "url": client_page(report, ids), "pageType": None, "brief": None, "missing": missing_facts(report, ids)}, "impact": "high" if len(ids) > 1 else "medium", "promptIds": ids})

    found += google_suggested(db, project, report, found)

    for check in project.site_checks or []:
        if not check.get("passed"):
            name = check["check"]
            # Prices as pictures cost the questions about prices; the other fixes help every question
            about = [result["prompt"]["id"] for result in results if name not in ("prices_as_images", "no_prices") or any(word in f"{result['prompt']['topic']} {result['prompt']['text']}".casefold() for word in PRICE_WORDS)]
            found.append({"key": f"technical:{name}", "kind": "technical", "details": {"check": name}, "impact": CHECK_IMPACT.get(name, "medium"), "promptIds": about[:5]})
    return found


def brand_facts(db: Db, project: Project) -> None:
    """The statements of the latest check's brand answers that the website contradicts, kept as wrong facts.
    No model: the brand answers were read when the check was made. The caller commits."""
    run = db.scalar(select(Run).where(Run.project_id == project.id, Run.status == "done").order_by(Run.collected_at.desc()))
    if run is None or not run.brand_view:
        return
    language = (project.report_settings or {}).get("language", "uz")
    language = language if language in ("uz", "ru", "en") else "uz"
    saved = {fact.claim.casefold(): fact for fact in db.scalars(select(WrongFact).where(WrongFact.project_id == project.id))}
    for view in run.brand_view:
        for statement in view.get("statements") or []:
            if statement.get("check") != "contradicted" or not statement.get("correct"):
                continue
            claim = statement["text"][language]
            fact = saved.get(claim.casefold())
            if fact:
                fact.last_run_id = run.id
            else:
                saved[claim.casefold()] = fact = WrongFact(
                    project_id=project.id,
                    claim=claim,
                    correct=statement["correct"][language],
                    prompt_id="",
                    first_run_id=run.id,
                    last_run_id=run.id,
                    details={"claim": statement["text"], "correct": statement["correct"], "question": view.get("question"), "engine": view.get("name")},
                )
                db.add(fact)
    # The answers about the business were compared with its website: "none found" is now a finding, unless the check of
    # its answers against the owner's facts failed (`check_facts`): then not every answer was checked
    if run.facts_checked is not False:
        run.facts_checked = True
    db.flush()


def sync(db: Db, project: Project) -> None:
    """Brings the project's actions in line with its latest check. The caller commits."""
    brand_facts(db, project)
    report = projects.report(db, project)
    if not report["history"]:
        return
    wanted = {action["key"]: action for action in suggested(db, project, report)}
    for action in list(db.scalars(select(Action).where(Action.project_id == project.id))):
        fresh = wanted.pop(action.key, None)
        if fresh is None:
            # No longer called for: an untouched suggestion goes, anything the client took on or added stays
            if action.status == "new" and not action.key.startswith("page:"):
                db.delete(action)
        elif action.status in ("new", "in_progress"):
            # The brief a model wrote stays; the numbers follow the latest check. A brief for a new page goes once the
            # client's own page on the topic is found, and the other way round: it was written for the other
            brief = (action.details or {}).get("brief")
            same_page = (action.details or {}).get("url") == fresh["details"].get("url")
            action.details = {**fresh["details"], **({"brief": brief} if brief and fresh["kind"] == "content" and same_page else {})}
            action.impact, action.prompt_ids = fresh["impact"], fresh["promptIds"]
    for fresh in wanted.values():
        db.add(Action(project_id=project.id, key=fresh["key"], kind=fresh["kind"], details=fresh["details"], impact=fresh["impact"], prompt_ids=fresh["promptIds"]))
    db.flush()


def _proof(db: Db, project: Project, action: Action, runs: List[Run], client: Brand) -> Optional[Dict[str, Any]]:
    """Fix → proof: the client's visibility on the action's questions in the last check before it was done, and in the
    latest one, by the rule "what changed" compares two checks with (`metrics.match`, `metrics.weigh`): the questions
    both answered on the same assistant, asked in the same words from the same place, each counted once; none while the
    two share no such answer. 6 Dec 2026, the audit: a later check that didn't ask the questions read as a fall to 0% (0
    of 0), and one asked on another assistant compared other answers; its second review: the same assistant answering
    question A before and question B after read "0 of 1 → 1 of 1"; its backlog: a question answered more often in one
    check weighed more, and one asked from another city was compared."""
    if action.status != "done" or action.done_at is None or not action.prompt_ids:
        return None
    before = [run for run in runs if run.collected_at <= action.done_at]
    after = [run for run in runs if run.collected_at > action.done_at]
    if not before or not after:
        return None
    texts = {prompt.id: prompt.text for prompt in projects.prompts_of(db, project.id)}

    def asked(run: Run) -> Tuple[List[Dict[str, Any]], metrics.Asked]:
        """The check's answers to the action's questions, each naming the client or not, and how each was asked."""
        rows = list(db.scalars(select(Answer).where(Answer.run_id == run.id, Answer.prompt_id.in_(action.prompt_ids))))
        ids = [row.id for row in rows]
        named = set(db.scalars(select(Mention.answer_id).where(Mention.answer_id.in_(ids), Mention.brand_id == client.id))) if ids else set()
        places = {slot.answer_id: slot.location for slot in db.scalars(select(Slot).where(Slot.run_id == run.id, Slot.answer_id.in_(ids)))} if ids else {}
        # Each question in the words the check asked it, else as it reads now (as its data object has it)
        words = {**texts, **{prompt: text for prompt, (text, _) in projects.asked_words(db, project, run).items() if text}}
        answers = [{"id": row.id, "prompt_id": row.prompt_id, "engine": row.engine, "named": row.id in named} for row in rows]
        return answers, metrics.asked_pairs(words, answers, places)

    (then, asked_then), (latest, asked_now) = asked(before[-1]), asked(after[-1])
    pairs, _, _ = metrics.match(asked_now, asked_then)
    if not pairs:
        return None
    was, now_ = metrics.weigh(then, pairs, lambda answer: answer["named"]), metrics.weigh(latest, pairs, lambda answer: answer["named"])
    # The shares each question counted once; the counts beside them are what came (`even`: then they read the same).
    # The counts too since 21 Nov 2026 (report spec Phase 0 item 0.3): the report shows each share beside its count
    return {
        "before": round(float(was["hits"] / was["of"]), 4),
        "after": round(float(now_["hits"] / now_["of"]), 4),
        "runs": len(after),
        "counts": {"before": [was["k"], was["n"]], "after": [now_["k"], now_["n"]]},
        "even": was["even"] and now_["even"],
    }


def _allowed_now(db: Db, project: Project, actions: List[Action], brands: List[Brand]) -> List[Action]:
    """The actions without an untouched one that its rule no longer allows: a "get listed" one whose site's type or
    route doesn't (spec §7, Phase 0 item 0.4), a page about a topic that no longer has enough answers to judge (0.9).
    Such an action stops showing at once, and `sync` removes it at the next check. One the client started or
    finished stays."""
    refused = set()
    pages = [action for action in actions if action.kind == "content" and action.status == "new" and not action.key.startswith("page:")]
    if pages:
        # A page about a topic only while the topic still qualifies (0.9): judged on the latest check
        report = projects.report(db, project)
        rivals_ids = [brand.id for brand in brands if not brand.own]
        own_id = next(brand.id for brand in brands if brand.own)
        for action in pages:
            topic = str((action.details or {}).get("topic") or "")
            results = [result for result in report["prompts"] if result["prompt"]["topic"] == topic]
            # A page for Google's AI Overview (5 Dec 2026) is judged on the overview's answers alone: the other
            # assistants may name the client there
            engine = (action.details or {}).get("engine")
            if engine:
                results = [{**result, "answers": [answer for answer in result["answers"] if answer["engine"] == engine]} for result in results]
            if not content_allowed(results, own_id, rivals_ids):
                refused.add(action.id)
    untouched = [action for action in actions if action.kind == "listing" and action.status == "new"]
    if not untouched:
        return [action for action in actions if action.id not in refused]
    client = next(brand for brand in brands if brand.own)
    rivals = [(brand.name, brand.domain) for brand in brands if not brand.own]
    sites = {action.id: str((action.details or {}).get("domain") or "") for action in untouched}
    stored = domains.stored_for(db, sites.values(), project.id)
    for action_id, domain in sites.items():
        typed = domains.resolve(domain, client.domain, rivals, stored, project.id)
        if typed["type"] not in domains.PLACEABLE:
            refused.add(action_id)
    return [action for action in actions if action.id not in refused]


# What stops AI from reading the website at all comes first in every plan, whatever its date (26 Nov 2026, the user's
# "Put them first": a website whose text appears only with JavaScript had that fix tenth, past the eight a report lists)
BLOCKING_CHECKS = ("js_only", "ai_bots_blocked")


def plan_order(action: Action) -> Tuple[int, int, Any]:
    """An action's place in the plan: a fix that lets AI read the website first, then by impact, then the oldest first."""
    blocking = action.kind == "technical" and (action.details or {}).get("check") in BLOCKING_CHECKS
    return (0 if blocking else 1, IMPACTS.index(action.impact) if action.impact in IMPACTS else 1, action.created_at)


def listed(db: Db, project: Project, run_id: Optional[str] = None) -> List[Dict[str, Any]]:
    """The plan: as the check `run_id`'s report was issued (`issue`), else as it stands, which the app's pages read."""
    if run_id is not None:
        run = db.get(Run, run_id)
        if run is None or run.project_id != project.id:
            raise projects.ProjectError(404, "run_not_found")
        if isinstance(run.issued, dict) and isinstance(run.issued.get("actions"), list):
            return run.issued["actions"]
    runs = list(db.scalars(select(Run).where(Run.project_id == project.id, Run.status == "done").order_by(Run.collected_at)))
    brands = projects.brands_of(db, project.id)
    client = next(brand for brand in brands if brand.own)
    actions = _allowed_now(db, project, list(db.scalars(select(Action).where(Action.project_id == project.id))), brands)
    actions.sort(key=plan_order)
    return [action_json(db, project, action, runs, client) for action in actions]


def issue(db: Db, project: Project, run: Run) -> None:
    """The check's report issued as it stands now (the audit's last finding, 6 Dec 2026): the tracked brands, the
    questions, the wrong facts it found (`projects.issued_part`) and the plan, each action with its status and what it
    changed, kept on the check (`runs.issued`), which every report of it reads from then on (`projects.view_of`, `listed`).
    The last step after a check (`after_check`), once its plan is made; again when the team revises it (`app.admin`).
    The caller commits."""
    run.issued = {**projects.issued_part(db, project, run), "actions": listed(db, project)}


def action_json(db: Db, project: Project, action: Action, runs: Optional[List[Run]] = None, client: Optional[Brand] = None) -> Dict[str, Any]:
    if runs is None:
        runs = list(db.scalars(select(Run).where(Run.project_id == project.id, Run.status == "done").order_by(Run.collected_at)))
    client = client or next(brand for brand in projects.brands_of(db, project.id) if brand.own)
    return {
        "id": action.id,
        "status": action.status,
        "impact": action.impact,
        "promptIds": action.prompt_ids or [],
        "createdAt": projects.iso(action.created_at),
        "doneAt": projects.iso(action.done_at) if action.done_at else None,
        "stepsDone": action.steps_done or [],
        "proof": _proof(db, project, action, runs, client),
        "kind": action.kind,
        **(action.details or {}),
    }


def _own(db: Db, project: Project, action_id: str) -> Action:
    action = db.get(Action, action_id)
    if action is None or action.project_id != project.id:
        raise projects.ProjectError(404, "action_not_found")
    return action


def _set_status(action: Action, status: Any) -> None:
    if status not in STATUSES:
        raise projects.ProjectError(422, "bad_status")
    if status == "done" and action.status != "done":
        action.done_at = now()
    elif status != "done":
        action.done_at = None
    action.status = status


def update(db: Db, project: Project, action_id: str, body: Dict[str, Any]) -> Dict[str, Any]:
    action = _own(db, project, action_id)
    if "status" in body:
        _set_status(action, body["status"])
    if isinstance(body.get("stepsDone"), list):
        action.steps_done = sorted({step for step in body["stepsDone"] if isinstance(step, int) and 0 <= step < STEP_COUNT})
    db.flush()
    return action_json(db, project, action)


def update_many(db: Db, project: Project, body: Dict[str, Any]) -> List[Dict[str, Any]]:
    chosen = [_own(db, project, action_id) for action_id in dict.fromkeys(body.get("ids") or [])]
    for action in chosen:
        _set_status(action, body.get("status"))
    db.flush()
    return [action_json(db, project, action) for action in chosen]


BRIEF_RULES = """You prepare a brief for a page on a local business's website, so that AI assistants name the business when customers ask about a topic. Write in the language given. Be concrete and short; promise nothing the facts don't support.

Give: summary (what the page is and whom it is for, two sentences), headlines (two or three titles to choose from), metaTitle (at most 60 characters), metaDescription (at most 155 characters), argue (the one thing the page must make clear), proofPoints (four to six facts the page should show: prices, years, names, numbers; say which kind of fact, don't invent the values)."""

BRIEF_SCHEMA = obj(summary=STR, headlines=arr(STR), metaTitle=STR, metaDescription=STR, argue=STR, proofPoints=arr(STR))


def _brief(project: Project, client: Brand, topic: str, questions: List[str], page: str = "", evidence: str = "") -> Optional[Dict[str, Any]]:
    """A model writes the brief. None when no model may be asked, or it failed. `evidence`: who the answers named and
    the pages they cited, for the brief to answer better than those pages."""
    from .config import settings

    if settings.first_run_replay or not settings.can_read:
        return None
    language = (project.report_settings or {}).get("language", "uz")
    content = f"Language: {language}\nBusiness: {client.name} ({project.category}, {project.city})\nWhat it offers: {', '.join(project.services or [])}\nTopic: {topic}\nQuestions customers ask, where assistants name competitors and not this business:\n" + "\n".join(f"- {question}" for question in questions)
    if evidence:
        content += f"\n\nWhat the assistants answered instead (the businesses they named, and the pages they cited):\n{evidence[:4000]}"
    if page:
        content += f"\n\nThe page as it is now, to rework:\n{page[:8000]}"
    try:
        return engines.write(BRIEF_RULES, content, "content_brief", BRIEF_SCHEMA)[0]
    except engines.EngineError as error:
        print(f"fixes: no brief for {topic}: {error}")
        return None


def add_content(db: Db, project: Project, body: Dict[str, Any]) -> Dict[str, Any]:
    """"Add a page": an action to rework a page of the client's, from its address or its text."""
    topic = " ".join(str(body.get("topic") or "").split())[:120]
    url = str(body.get("url") or "").strip()
    document = str(body.get("document") or "")
    if not topic or not (url or document.strip()):
        raise projects.ProjectError(422, "topic_and_page_required")
    if url and not url.startswith(("http://", "https://")):
        url = f"https://{url}"
    page_type = body.get("pageType") if body.get("pageType") in PAGE_TYPES else "other"
    client = next(brand for brand in projects.brands_of(db, project.id) if brand.own)
    prompts = [prompt for prompt in projects.prompts_of(db, project.id) if prompt.archived_at is None and prompt.topic.casefold() == topic.casefold()]
    text = document
    if url and not text:
        fetched = web.fetch(url)
        text = fetched[0] if fetched else ""
    action = Action(
        project_id=project.id,
        key=f"page:{datetime.datetime.now().timestamp()}",
        kind="content",
        details={"topic": topic, "url": url or None, "pageType": page_type, "brief": _brief(project, client, topic, [prompt.text for prompt in prompts], text or " ")},
        impact="medium",
        prompt_ids=[prompt.id for prompt in prompts],
    )
    db.add(action)
    db.flush()
    return action_json(db, project, action)


def write_briefs(db: Db, project: Project, limit: Optional[int] = 5) -> None:
    """Inside a live check: briefs for the content actions that have none, at most `limit` of them (None: all)."""
    client = next(brand for brand in projects.brands_of(db, project.id) if brand.own)
    texts = {prompt.id: prompt.text for prompt in projects.prompts_of(db, project.id)}
    waiting = [action for action in db.scalars(select(Action).where(Action.project_id == project.id, Action.kind == "content")) if not (action.details or {}).get("brief") and action.status in ("new", "in_progress")]
    report = projects.report(db, project) if waiting else {"prompts": []}
    results = {result["prompt"]["id"]: result for result in report["prompts"]}
    for action in waiting[:limit]:
        ids = action.prompt_ids or []
        # The client's own page on the topic, when it has one: the brief reworks it, as its own words when this check's
        # reading of the site has it (its menu and footer apart), else as the page reads now
        url = action.details.get("url")
        page = (website.kept_page(url) or (web.fetch(url) or ("",))[0]) if url else ""
        brief = _brief(project, client, action.details["topic"], [texts[prompt_id] for prompt_id in ids if prompt_id in texts], page=page, evidence=_evidence([results[prompt_id] for prompt_id in ids if prompt_id in results], missing_facts(report, ids)))
        if brief:
            action.details = {**action.details, "brief": brief}
    db.flush()


# --- wrong facts ---------------------------------------------------------------------------------------

FACT_RULES = """You check what an AI assistant said about one business against facts the business itself confirmed.

List only statements in the answer that are about this business and contradict one of the facts (a different price, address, phone, opening hour, year, name, service that the facts rule out). A statement the facts say nothing about is not wrong. Something the answer leaves out is not wrong. When unsure, list nothing.

For each: claim (what the answer states, one short sentence, in the answer's language) and correct (what is true according to the facts, one short sentence, in the same language)."""

FACT_SCHEMA = obj(wrong=arr(obj(claim=STR, correct=STR)))


def check_facts(db: Db, project: Project, run: Run, answers: List[Dict[str, Any]]) -> float:
    """Inside a live check: the answers that name the client, read against its facts. Returns the cost in US dollars.

    `answers` are the run's answers as collected: each with its `prompt` (a Prompt), `text` and `names_client`.

    A reading that fails is asked again after a pause (`engines.read_again`). One that still fails leaves the check
    unchecked (`facts_checked` False, never "none found"), and the wrong facts the check before found on that question
    stay listed with this one: not checked again is not corrected (the audit's second review, 6 Dec 2026: a failed
    reading recorded no wrong fact and a clean check, and a wrong fact found before left the report as if corrected).
    """
    facts = [fact for fact in project.facts or [] if fact]
    if not facts or projects.PLAN_LIMITS[project.plan]["facts"] == 0:
        return 0.0
    client = next(brand for brand in projects.brands_of(db, project.id) if brand.own)
    about = [answer for answer in answers if answer.get("names_client") and answer["prompt"].fact_check]
    known = "\n".join(f"- {fact}" for fact in facts)

    def read(answer: Dict[str, Any]) -> Any:
        try:
            return engines.read_again(FACT_RULES, f"Business: {client.name}\n\nFacts it confirmed:\n{known}\n\nQuestion: {answer['prompt'].text}\n\nAnswer:\n{answer['text']}", "wrong_facts", FACT_SCHEMA)
        except engines.EngineError as error:
            print(f"fixes: facts not checked on an answer: {error}")
            return None, 0.0

    cost = 0.0
    failed = 0
    unchecked = set()
    saved = {fact.claim.casefold(): fact for fact in db.scalars(select(WrongFact).where(WrongFact.project_id == project.id))}
    with ThreadPoolExecutor(max_workers=6) as pool:
        for answer, (found, usd) in zip(about, pool.map(read, about)):
            cost += usd
            if found is None:
                failed += 1
                unchecked.add(answer["prompt"].id)
                continue
            for wrong in found["wrong"]:
                claim = " ".join(wrong["claim"].split())
                if not claim:
                    continue
                fact = saved.get(claim.casefold())
                if fact:
                    fact.last_run_id = run.id
                else:
                    saved[claim.casefold()] = fact = WrongFact(project_id=project.id, claim=claim, correct=" ".join(wrong["correct"].split()), prompt_id=answer["prompt"].id, first_run_id=run.id, last_run_id=run.id)
                    db.add(fact)
    if unchecked:
        # The check before's wrong facts on a question this one couldn't check stay open with it
        before = db.scalar(select(Run.id).where(Run.project_id == project.id, Run.status == "done", Run.id != run.id).order_by(Run.collected_at.desc()).limit(1))
        for fact in saved.values():
            if before and fact.last_run_id == before and fact.prompt_id in unchecked:
                fact.last_run_id = run.id
    run.facts_checked, run.facts_unchecked = not failed, failed
    db.flush()
    return cost


def _evidence(results: List[Dict[str, Any]], missing: Optional[List[Dict[str, Any]]] = None) -> str:
    """Who a topic's answers named, the pages they cited and what those pages state that the client's site doesn't
    (the research), as lines for a brief."""
    named: Counter = Counter(name for result in results for answer in result["answers"] for name in answer.get("others") or [])
    pages = list(dict.fromkeys(f"{citation.get('title') or ''} {citation['url']}".strip() for result in results for answer in result["answers"] for citation in answer["citations"]))
    lines = ([f"Named: {', '.join(name for name, _ in named.most_common(8))}"] if named else []) + [f"- {page}" for page in pages[:12]]
    if missing:
        lines += ["What their pages state and the client's site doesn't:"] + [f"- {fact['fact']['en']} ({fact['rival']}: \"{fact['quote']}\")" for fact in missing]
    return "\n".join(lines)


def google_suggested(db: Db, project: Project, report: Dict[str, Any], found: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """What Google's AI Overview and the results page around it call for (5 Dec 2026, the AI Overview advice), by the
    spec's action rules (§7):
    - Google Business Profile (third-party placement, a route from our checked list): Google's Maps block shows other
      businesses and not the client on a search of the check;
    - a page about a topic (owned content): its questions' overview names others and not the client, the client's site
      isn't on Google's first page for them, and the research found facts the cited pages give and the client's site
      doesn't (no found fact, no action). A topic that has its page already (`content:<topic>`) gets these facts there,
      through `missing_facts`."""
    run = db.scalar(select(Run).where(Run.project_id == project.id, Run.status == "done", Run.kind != "rerun").order_by(Run.collected_at.desc()).limit(1))
    pages = ((run.google or {}).get("questions") or {}) if run else {}
    keys = {item["key"] for item in found}
    added: List[Dict[str, Any]] = []
    if pages:
        brands = projects.brands_of(db, project.id)
        site = lambda brand: {"id": brand.id, "name": brand.name, "aliases": list(brand.aliases or []), "sites": [brand.domain] if brand.domain else []}  # noqa: E731
        client = next(brand for brand in brands if brand.own)
        gap = overview.maps_gap(pages, site(client), [site(brand) for brand in brands if not brand.own])
        seed = domains.seeded("maps.google.com")
        existing = next((item for item in found if item["key"] == "listing:maps.google.com"), None)
        if gap["missing"] and existing is not None:
            # The answers cite Google Maps too: the same action, which gets the Maps block's facts and its searches
            existing["details"]["maps"] = {"shown": len(gap["shown"]), "missing": len(gap["missing"])}
            existing["promptIds"] = list(dict.fromkeys(gap["missing"] + list(existing["promptIds"])))
            if len(gap["missing"]) >= 3:
                existing["impact"] = "high"
        elif gap["missing"] and seed and seed[1]:
            added.append(
                {
                    "key": "listing:maps.google.com",
                    "kind": "listing",
                    "details": {"domain": "maps.google.com", "sourceType": domains.kind(seed[0]), "domainType": seed[0], "route": seed[1], "answers": len(gap["missing"]), "competitorIds": gap["rivals"], "maps": {"shown": len(gap["shown"]), "missing": len(gap["missing"])}},
                    "impact": "high" if len(gap["missing"]) >= 3 else "medium",
                    "promptIds": gap["missing"],
                }
            )
        own = [client.domain] if client.domain else []
        lost = [item for item in report.get("googleResearch") or [] if item.get("status") == "compared" and item.get("missing")]
        off_page_one = [item for item in lost if (overview.best_rank(pages.get(item["promptId"]) or {}, own) or overview.KEPT + 1) > metrics.GOOGLE_PAGE_ONE]
        topic_of = {result["prompt"]["id"]: result["prompt"]["topic"] for result in report["prompts"]}
        for topic in dict.fromkeys(topic_of.get(item["promptId"]) or "" for item in off_page_one):
            if not topic or f"content:{topic.casefold()}" in keys:
                continue
            ids = [item["promptId"] for item in off_page_one if topic_of.get(item["promptId"]) == topic]
            added.append({"key": f"content:{topic.casefold()}", "kind": "content", "details": {"topic": topic, "url": client_page(report, ids), "pageType": None, "brief": None, "missing": missing_facts(report, ids), "engine": "google_aio"}, "impact": "high" if len(ids) > 1 else "medium", "promptIds": ids})
    return added


def after_check(project_id: str, run_id: str, briefs: Optional[int] = 5) -> None:
    """What follows a check once its answers are saved: the sites nothing else types typed by the AI (Phase 0 item 0.4),
    the cited pages read, why AI names others and not the client (`research`, before the actions, which take their
    missing facts from it), the website read as AI's crawlers read it (`website`; its model asked only in a live check),
    then the actions brought in line and the pages to write given briefs (`briefs` of them; None: all), and last the
    check's report issued as it then stands (`issue`). Each step on
    its own, so one that fails leaves the next ones to run (5 Dec 2026: a cited page that broke off stopped a weekly
    check's research, website reading and plan). Never raises: a background step."""
    from .config import settings

    def step(name: str, work: Callable[[], None]) -> None:
        try:
            work()
        except Exception as error:  # printed, and the next step runs
            print(f"fixes: project {project_id}, {name} failed: {error!r}")

    def types() -> None:
        with SessionLocal() as db:
            project, run = db.get(Project, project_id), db.get(Run, run_id)
            if project and run:
                run.cost_usd = round((run.cost_usd or 0.0) + domains.classify(db, project, run), 4)
                db.commit()

    def plan() -> None:
        with SessionLocal() as db:
            project = db.get(Project, project_id)
            if project:
                sync(db, project)
                db.commit()
                write_briefs(db, project, limit=briefs)
                db.commit()
        cache.touch(project_id)

    def translations() -> None:
        # Its questions and topics in the report's three languages (6 Dec 2026): only what isn't translated yet
        with SessionLocal() as db:
            project, run = db.get(Project, project_id), db.get(Run, run_id)
            if project:
                usd = translate.translate(db, project)
                if run and usd:
                    run.cost_usd = round((run.cost_usd or 0.0) + usd, 4)
                db.commit()
                if usd:
                    cache.touch(project_id)

    def issued() -> None:
        # The check's report as it stands, kept: what is changed after this doesn't change it (`issue`)
        with SessionLocal() as db:
            project, run = db.get(Project, project_id), db.get(Run, run_id)
            if project and run and run.status == "done":
                issue(db, project, run)
                db.commit()
                cache.touch(project_id)

    if not settings.first_run_replay:
        step("the translations", translations)
    step("the sites' types", types)
    step("the cited pages", lambda: read_pages(project_id, run_id))
    if not settings.first_run_replay:
        step("the research", lambda: research.research(project_id, run_id))
    step("the website", lambda: website.analyse(project_id, run_id))
    step("the plan", plan)
    step("the report issued", issued)


def after_creation(project_id: str, run_id: str) -> None:
    """A new project, outside the request that made it: the steps after a check (`after_check`), every page to write
    given its brief here, not five as in a weekly check (23 Nov 2026: a new project waited for a weekly check for them,
    which a trial never has; 24 Nov, the user's live test: 5 of 7, and a free project has no next check)."""
    after_check(project_id, run_id, briefs=None)
