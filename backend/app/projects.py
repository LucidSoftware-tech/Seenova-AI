"""Projects: a first run saved as a project, and the report the dashboard's pages read.

    create     the setup's last button: the brand, the competitors and the questions the client kept, with the
               first run's answers for the questions that were asked
    report     the `Report` of `frontend/src/shared/types/api.ts`, counted from the answers, mentions and
               citations: over all tracked questions, some of them (a language, a topic), one question, or
               as it stood at a past run

Every number is counted here in plain code, the same way as in a first run (`firstrun.py`).
"""

from __future__ import annotations

import datetime
import hashlib
import math
import re
from collections import Counter, defaultdict
from typing import Any, Dict, Iterable, List, Optional, Tuple

from sqlalchemy import delete as sql_delete
from sqlalchemy import select
from sqlalchemy import update as sql_update
from sqlalchemy.orm import Session as Db

from . import domains, firstrun, slots
from .config import settings
from .db import Action, Answer, Brand, Citation, DomainType, FirstRun, Mention, Project, Prompt, Run, Slot, User, WrongFact, now
from . import billing
from .engines import ENGINE_NAMES, web

# What each plan allows (`frontend/src/shared/constants`, PLAN_LIMITS)
# The plans as the user set them on 15 Nov 2026: "start" is Standard ($34.99 a month since 22 Nov 2026, checked
# weekly), "business" is Pro ($79.99, checked twice a week), "agency" is Enterprise (several projects, custom).
PLAN_LIMITS = {
    "start": {"prompts": 25, "competitors": 5, "facts": 0},
    "business": {"prompts": 50, "competitors": 5, "facts": 20},
    "agency": {"prompts": 300, "competitors": 5, "facts": 50},
}
# The weekdays a paid project is checked on (Monday is 0), at 01:00 UTC, 06:00 in Tashkent
CHECK_DAYS = {"start": [0], "business": [0, 3], "agency": [0, 3]}
# A new project has Standard's limits and is not paid: its free first check is all it gets until it is
DEFAULT_PLAN = "start"
DEFAULT_COUNTRY = "UZ"
TONE = {"positive": 100, "neutral": 50, "negative": 0}


class ProjectError(RuntimeError):
    """A request that can't be done, with the HTTP status and a code the frontend can put into words."""

    def __init__(self, status: int, code: str) -> None:
        super().__init__(code)
        self.status, self.code = status, code


def not_businesses(sources: List[Dict[str, Any]]) -> List[str]:
    """A check's cited sites that are no business of the field (`domains.NOT_A_BUSINESS`), from its typed sites
    (`_Check.sources`): their names in the answers aren't counted among the businesses named."""
    return [source["domain"] for source in sources if source.get("domainType") in domains.NOT_A_BUSINESS]


def iso(moment: datetime.datetime) -> str:
    return moment.replace(tzinfo=datetime.timezone.utc).isoformat(timespec="seconds")


def half_up(value: float) -> int:
    """JavaScript's Math.round, which the frontend's own formulas use."""
    return int(math.floor(value + 0.5))


# --- shapes --------------------------------------------------------------------------------------------


def brand_json(brand: Brand) -> Dict[str, Any]:
    return {"id": brand.id, "name": brand.name, "aliases": brand.aliases or [], "domain": brand.domain, "logo": brand.logo}


def brands_of(db: Db, project_id: str) -> List[Brand]:
    """The brands tracked now: the client and its competitors, a competitor no longer tracked left out (`removed_at`)."""
    return list(db.scalars(select(Brand).where(Brand.project_id == project_id, Brand.removed_at.is_(None)).order_by(Brand.position)))


def prompts_of(db: Db, project_id: str) -> List[Prompt]:
    return list(db.scalars(select(Prompt).where(Prompt.project_id == project_id).order_by(Prompt.position)))


# --- a check's report as it was issued ------------------------------------------------------------------------------
# The audit's last finding (6 Dec 2026): a report of an earlier check read the project as it is today, so it changed
# after it was sent. On the baseline: a competitor removed left the check's report and its data object (6 brands, then
# 5), one added later was counted in it (named in 8 of its 15 answers), a question moved to another topic showed there,
# and a wrong fact found again a week later left it. Once a check's plan is made its report is issued (`fixes.issue`):
# `runs.issued` keeps the tracked brands, the questions, the wrong facts it found and the plan, and every report of the
# check reads them there (`view_of`). The app's pages read the project as it is now.


class View:
    """What a report of a check reads besides its answers: the brands it tracks, the questions, and the check as it was
    issued (`issued`; None: read as the project is now)."""

    def __init__(self, brands: List[Brand], prompts: List[Prompt], issued: Optional[Dict[str, Any]] = None) -> None:
        self.brands, self.prompts, self.issued = brands, prompts, issued


def _moment(value: Any) -> Optional[datetime.datetime]:
    return datetime.datetime.fromisoformat(value).replace(tzinfo=None) if isinstance(value, str) and value else None


def _brand_kept(brand: Brand) -> Dict[str, Any]:
    return {"id": brand.id, "own": bool(brand.own), "name": brand.name, "aliases": list(brand.aliases or []), "domain": brand.domain, "logo": brand.logo, "position": brand.position}


def _prompt_kept(prompt: Prompt) -> Dict[str, Any]:
    return {
        "id": prompt.id,
        "text": prompt.text,
        "language": prompt.language,
        "topic": prompt.topic,
        "location": prompt.location,
        "factCheck": bool(prompt.fact_check),
        "tags": list(prompt.tags or []),
        "position": prompt.position,
        "createdAt": iso(prompt.created_at),
        "archivedAt": iso(prompt.archived_at) if prompt.archived_at else None,
    }


def view_of(db: Db, project: Project, run: Optional[Run]) -> View:
    """What a report of `run` reads: what the check kept when it was issued (rows never added to the session), else the
    project as it is now (a check whose steps after it haven't ended)."""
    issued = run.issued if run is not None and isinstance(run.issued, dict) and run.issued.get("brands") else None
    if issued is None:
        return View(brands_of(db, project.id), prompts_of(db, project.id))
    brands = [
        Brand(id=item["id"], project_id=project.id, own=bool(item.get("own")), name=item.get("name") or "", aliases=list(item.get("aliases") or []), domain=item.get("domain") or "", logo=item.get("logo"), position=int(item.get("position") or 0))
        for item in issued["brands"]
    ]
    prompts = [
        Prompt(
            id=item["id"],
            project_id=project.id,
            text=item.get("text") or "",
            language=item.get("language") or "",
            topic=item.get("topic") or "",
            location=item.get("location") or "",
            fact_check=bool(item.get("factCheck", True)),
            tags=list(item.get("tags") or []),
            position=int(item.get("position") or 0),
            created_at=_moment(item.get("createdAt")) or run.collected_at,
            archived_at=_moment(item.get("archivedAt")),
        )
        for item in issued.get("prompts") or []
    ]
    return View(sorted(brands, key=lambda brand: brand.position), sorted(prompts, key=lambda prompt: prompt.position), issued)


def issued_part(db: Db, project: Project, run: Run) -> Dict[str, Any]:
    """What `fixes.issue` keeps of the project for a check's report, as it is now: the tracked brands, every question
    (archived ones too, in their words and topics) and the wrong facts the check found."""
    return {
        "at": iso(now()),
        "brands": [_brand_kept(brand) for brand in brands_of(db, project.id)],
        "prompts": [_prompt_kept(prompt) for prompt in prompts_of(db, project.id)],
        "wrongFacts": _facts_found(db, project, run),
    }


def _country(value: Any) -> str:
    """A two-letter country code, or "" when it is none."""
    code = value.strip().upper() if isinstance(value, str) else ""
    return code if len(code) == 2 and code.isalpha() else ""


def project_json(db: Db, project: Project, brands: Optional[List[Brand]] = None) -> Dict[str, Any]:
    """The project; `brands`: the ones a report of an issued check names (`view_of`), else those tracked now."""
    brands = brands if brands is not None else brands_of(db, project.id)
    languages = sorted({prompt.language for prompt in prompts_of(db, project.id) if prompt.archived_at is None}, reverse=True)
    return {
        "id": project.id,
        "brand": brand_json(next(brand for brand in brands if brand.own)),
        "competitors": [brand_json(brand) for brand in brands if not brand.own],
        "category": project.category,
        "city": project.city,
        "country": project.country or DEFAULT_COUNTRY,
        # The free first check it was saved from: its Free Snapshot's address (Phase 0 item 0.8)
        "firstRunId": project.first_run_id,
        "languages": languages or sorted(firstrun.languages_for(project.country or DEFAULT_COUNTRY), reverse=True),
        "description": project.description,
        "services": project.services or [],
        "customers": project.customers or [],
        "identity": project.identity or [],
        "brandQuestions": project.brand_questions or [],
        "plan": project.plan,
        "limits": PLAN_LIMITS[project.plan],
        # Stripe's subscription, or the trial's 7 days (`billing.billing_json`)
        "billing": billing.billing_json(project),
        # When the timer checks it next: a paid project only (a trial is checked once). Every project page shows it
        # (the user, 30 Nov 2026: "time for next run is not showing up")
        "nextCheckAt": next_check(project.plan) if settings.weekly_runs and project.paid else None,
    }


def _translations_of(project: Project, prompts: List[Prompt]) -> Dict[str, Any]:
    """The translations of what a report shows in the project's own languages: its questions, brand questions, topics."""
    known = project.translations or {}
    texts = {prompt.text for prompt in prompts} | {prompt.topic for prompt in prompts if prompt.topic}
    texts |= {question.get("text", "") for question in project.brand_questions or [] if isinstance(question, dict)}
    return {text: known[text] for text in sorted(texts) if text in known}


def prompt_json(prompt: Prompt) -> Dict[str, Any]:
    return {
        "id": prompt.id,
        "text": prompt.text,
        "language": prompt.language,
        "topic": prompt.topic,
        "createdAt": iso(prompt.created_at),
        "archivedAt": iso(prompt.archived_at) if prompt.archived_at else None,
        "location": prompt.location,
        "factCheck": prompt.fact_check,
        "tags": prompt.tags or [],
    }


def own(db: Db, user: User, project_id: str) -> Project:
    project = db.get(Project, project_id)
    if project is None or project.user_id != user.id:
        raise ProjectError(404, "not_found")
    return project


def shared(db: Db, project_id: str) -> Project:
    """A project by its id alone, for the report's link: whoever has the link may read the report, logged in or not."""
    project = db.get(Project, project_id)
    if project is None:
        raise ProjectError(404, "not_found")
    return project


# --- creating ------------------------------------------------------------------------------------------


def domain_taken(db: Db, domain: str, but: Optional[str] = None) -> bool:
    """Whether a project (anyone's) already follows this website: one website, one project (the user's rule,
    16 Nov 2026). `but` is the project asking, which may keep its own."""
    return any(brand.project_id != but for brand in db.scalars(select(Brand).where(Brand.own.is_(True), Brand.domain == domain)))


def delete(db: Db, project: Project) -> None:
    """Removes a project with everything of it: its checks, answers, questions, brands and fixes. The first
    run it came from stays, as what the account spent."""
    runs = list(db.scalars(select(Run.id).where(Run.project_id == project.id)))
    answers = list(db.scalars(select(Answer.id).where(Answer.run_id.in_(runs)))) if runs else []
    if answers:
        db.execute(sql_delete(Mention).where(Mention.answer_id.in_(answers)))
        db.execute(sql_delete(Citation).where(Citation.answer_id.in_(answers)))
        db.execute(sql_delete(Answer).where(Answer.id.in_(answers)))
    if runs:
        # A weekly check's slots go with it; a first run's stay with the first run, free to be saved again
        db.execute(sql_delete(Slot).where(Slot.run_id.in_(runs), Slot.first_run_id.is_(None)))
        db.execute(sql_update(Slot).where(Slot.run_id.in_(runs)).values(run_id=None, prompt_id=None, answer_id=None))
    for table in (WrongFact, Action, Run, Prompt, Brand):
        db.execute(sql_delete(table).where(table.project_id == project.id))
    db.delete(project)


def _clean(text: Any) -> str:
    return " ".join(str(text or "").split())


def _same(a: str, b: str) -> bool:
    return _clean(a).casefold() == _clean(b).casefold()


def _brand_questions(given: Any, name: str, city: str, result: Optional[Dict[str, Any]] = None) -> List[Dict[str, str]]:
    """The questions that name the business, as the client left them in the setup. Not sent at all (None):
    the ones the first run asked, or the two general ones. An empty list is the client's choice: none."""
    if given is None:
        asked = [question for question in (result or {}).get("brandQuestions") or [] if question.get("asked")]
        given = asked or [{"text": firstrun.brand_question(language, name, city), "language": language} for language in firstrun.languages_for((result or {}).get("country") or DEFAULT_COUNTRY)]
    kept: List[Dict[str, str]] = []
    for question in given if isinstance(given, list) else []:
        text = _clean(question.get("text") if isinstance(question, dict) else "")[:300]
        if len(text) >= 5 and all(not _same(text, other["text"]) for other in kept):
            kept.append({"text": text, "language": _language(question.get("language"))})
    return kept[: firstrun.BRAND_QUESTION_LIMIT]


def _logo(value: Any) -> Optional[str]:
    """A logo's address as given, when it is a web address of a sane length."""
    return value if isinstance(value, str) and value.startswith("https://") and len(value) <= 500 else None


def first_run_body(result: Dict[str, Any], first_run_id: str) -> Dict[str, Any]:
    """The project a finished first check is saved as (`projectFromFirstRun` in the frontend): by the check itself
    when it ends (`main.work_check`), by "Save" on its page when that failed, and by the prospects' command."""
    return {
        "name": result["brand"]["name"],
        "aliases": result["brand"].get("aliases") or [],
        "domain": result["domain"],
        "category": result.get("category") or "",
        "country": result.get("country") or DEFAULT_COUNTRY,
        "city": result.get("city") or "",
        "description": result.get("description") or "",
        "services": result.get("services") or [],
        "competitors": [{key: rival.get(key) for key in ("name", "aliases", "domain", "logo")} for rival in result.get("competitors") or []],
        "prompts": [{key: row["prompt"].get(key) for key in ("text", "language", "topic")} for row in result.get("prompts") or []],
        "brandQuestions": [{"text": question["text"], "language": question["language"]} for question in result.get("brandQuestions") or []],
        "firstRunId": first_run_id,
    }


def create(db: Db, user: User, body: Dict[str, Any]) -> Tuple[Project, Optional[str]]:
    """A new project. With `firstRunId`, the first run's answers come with it as the project's first check."""
    name = _clean(body.get("name"))
    if not name:
        raise ProjectError(422, "name_required")
    try:
        domain = firstrun.normalize(body.get("domain") or "")
    except firstrun.FirstRunError as error:
        raise ProjectError(422, error.code) from error
    if domain_taken(db, domain):
        raise ProjectError(409, "domain_taken")

    result: Optional[Dict[str, Any]] = None
    raw: Dict[str, Any] = {}
    if body.get("firstRunId"):
        first = db.get(FirstRun, body["firstRunId"])
        if first is None or first.user_id != user.id or first.status != "done" or not first.result:
            raise ProjectError(404, "first_run_not_found")
        result, raw = first.result, first.raw or {}

    limits = PLAN_LIMITS[DEFAULT_PLAN]
    city = _clean(body.get("city"))
    project = Project(
        user_id=user.id,
        category=_clean(body.get("category")),
        city=city,
        country=_country(body.get("country")) or _country((result or {}).get("country")) or DEFAULT_COUNTRY,
        description=_clean(body.get("description")),
        services=[_clean(service) for service in body.get("services") or [] if _clean(service)],
        customers=[],
        identity=[],
        plan=DEFAULT_PLAN,
        site_checks=result.get("siteChecks") if result else None,
        brand_questions=_brand_questions(body.get("brandQuestions"), name, city, result),
        first_run_id=body.get("firstRunId"),
    )
    db.add(project)
    db.flush()

    client = Brand(project_id=project.id, own=True, name=name, aliases=[_clean(alias) for alias in body.get("aliases") or [] if _clean(alias)], domain=domain, position=0)
    db.add(client)
    competitors: List[Brand] = []
    for given in body.get("competitors") or []:
        rival = _clean(given.get("name"))
        if not rival or _same(rival, name) or any(_same(rival, brand.name) for brand in competitors):
            continue
        if len(competitors) >= limits["competitors"]:
            raise ProjectError(409, "competitor_limit")
        competitors.append(
            Brand(project_id=project.id, name=rival, aliases=[_clean(alias) for alias in given.get("aliases") or [] if _clean(alias)], domain=web.domain_of(given.get("domain") or "") if given.get("domain") else "", logo=_logo(given.get("logo")), position=len(competitors) + 1)
        )
    db.add_all(competitors)

    prompts: List[Prompt] = []
    for given in body.get("prompts") or []:
        text = _clean(given.get("text"))
        if not text or any(_same(text, prompt.text) for prompt in prompts):
            continue
        if len(prompts) >= limits["prompts"]:
            raise ProjectError(409, "prompt_limit")
        prompts.append(Prompt(project_id=project.id, text=text, language=_language(given.get("language")), topic=_clean(given.get("topic")), location=_clean(given.get("location")) or city, tags=[], position=len(prompts)))
    db.add_all(prompts)
    db.flush()

    run_id = _save_first_run(db, project, client, competitors, prompts, result, raw) if result else None
    db.commit()
    return project, run_id


def _save_first_run(db: Db, project: Project, client: Brand, competitors: List[Brand], prompts: List[Prompt], result: Dict[str, Any], raw: Dict[str, Any]) -> Optional[str]:
    """The first run's answers as the project's first check, for the questions the client kept."""
    # The first run's own brand ids ("b0", "b1", ...) to the project's brands, by name; one the client dropped stays a name
    was: Dict[str, Tuple[Optional[Brand], str]] = {result["brand"]["id"]: (client, client.name)}
    for rival in result.get("competitors", []):
        kept = next((brand for brand in competitors if _same(brand.name, rival["name"])), None)
        was[rival["id"]] = (kept, rival["name"])
    tracked_then = [result["brand"]["name"], *result["brand"].get("aliases", [])] + [rival["name"] for rival in result.get("competitors", [])]
    # Competitors the client added in the setup: the first run didn't follow them, the answers may still name them
    added = [brand for brand in competitors if all(kept is not brand for kept, _ in was.values())]

    method = result.get("method") or {}
    try:
        collected = datetime.datetime.fromisoformat(method.get("collectedAt", "")).astimezone(datetime.timezone.utc).replace(tzinfo=None)
    except ValueError:
        collected = now()
    run = Run(
        project_id=project.id,
        kind="first",
        status="done",
        method={key: method.get(key) for key in ("engine", "model", "webSearch", "samples")},
        sources={source["domain"]: {"type": source["type"], "brandListed": bool(source["brandListed"])} for source in result.get("topSources", [])},
        collected_at=collected,
        # Of the first run's brand answers, those to questions the client kept
        brand_view=[view for view in result.get("brandView") or [] if any(_same(view.get("question", ""), question["text"]) for question in project.brand_questions or [])],
    )
    db.add(run)
    db.flush()

    raw_by_question: Dict[int, List[Dict[str, Any]]] = defaultdict(list)
    for answer in raw.get("answers", []):
        raw_by_question[answer["question"]].append(answer)

    saved = 0
    kept: Dict[int, Prompt] = {}
    answer_of: Dict[Tuple[int, str], str] = {}
    for q, asked in enumerate(result.get("prompts", [])):
        prompt = next((prompt for prompt in prompts if _same(prompt.text, asked["prompt"]["text"])), None)
        if prompt is None:
            continue
        kept[q] = prompt
        for index, given in enumerate(asked["answers"]):
            # The first run's raw reading of the same answer: its model, and the businesses it didn't follow
            source = raw_by_question[q][index] if index < len(raw_by_question[q]) else {}
            answer = Answer(run_id=run.id, prompt_id=prompt.id, sample=given.get("sample", index + 1), engine=given.get("engine") or "chatgpt", model=source.get("model"), text=given["text"], searches=given.get("searches") or [])
            db.add(answer)
            db.flush()
            answer_of[(q, answer.engine)] = answer.id
            saved += 1
            mentions: List[Mention] = []
            for mention in given.get("mentions", []):
                brand, written = was.get(mention["brandId"], (None, ""))
                if written:
                    mentions.append(Mention(answer_id=answer.id, brand_id=brand.id if brand else None, name=written, position=mention["position"], tone=mention["tone"], recommended=bool(mention.get("recommended"))))
            # The businesses the first run didn't follow
            others = source.get("order") or source.get("businesses") or []
            for place, other in enumerate(others, start=1):
                written = _clean(other.get("name"))
                if not written or web.names(written, tracked_then) or any(_same(written, known) for known in tracked_then) or any(_same(written, mention.name) for mention in mentions):
                    continue
                brand = next((brand for brand in added if _same(written, brand.name) or web.names(written, [brand.name, *brand.aliases])), None)
                if brand and any(mention.brand_id == brand.id for mention in mentions):
                    continue
                mentions.append(Mention(answer_id=answer.id, brand_id=brand.id if brand else None, name=written, position=place, tone=other.get("tone") or "neutral", recommended=bool(other.get("recommended"))))
            for brand in added:
                if all(mention.brand_id != brand.id for mention in mentions) and web.names(given["text"], [brand.name, *brand.aliases]):
                    mentions.append(Mention(answer_id=answer.id, brand_id=brand.id, name=brand.name, position=max([mention.position for mention in mentions], default=0) + 1, tone="neutral", recommended=False))
            db.add_all(mentions)
            db.add_all(Citation(answer_id=answer.id, url=citation["url"], domain=citation.get("domain") or web.domain_of(citation["url"]), title=citation.get("title")) for citation in given.get("citations", []))
    run.answered = run.total = saved
    # Google's results page around each question kept (5 Dec 2026, the AI Overview advice)
    pages = {kept[int(q)].id: page for q, page in (raw.get("googlePages") or {}).items() if str(q).isdigit() and int(q) in kept}
    if pages:
        run.google = {"collected_at": iso(collected), "reasked": False, "questions": pages}
    # The first run's slot log becomes this check's: the slots of the questions kept, with their answers, and
    # of the brand questions kept. A first run replayed (development) logged none: `wave` rebuilds them.
    if project.first_run_id:
        brand_texts = [question["text"] for question in project.brand_questions or []]
        for slot in db.scalars(select(Slot).where(Slot.first_run_id == project.first_run_id)):
            if slot.prompt_group == "discovery" and slot.question_index in kept:
                slot.run_id, slot.prompt_id = run.id, kept[slot.question_index].id
                slot.answer_id = answer_of.get((slot.question_index, slot.engine)) if slot.status == "completed" else None
            elif slot.prompt_group == "branded" and any(_same(slot.question, text) for text in brand_texts):
                slot.run_id = run.id
    return run.id


# --- the report ----------------------------------------------------------------------------------------


class _Check:
    """One run's answers over the questions asked for, with what each names and cites."""

    def __init__(self, run: Run, answers: List[Answer], mentions: Dict[str, List[Mention]], citations: Dict[str, List[Citation]]) -> None:
        self.run, self.answers, self.mentions, self.citations = run, answers, mentions, citations

    def named(self, brand_id: str) -> int:
        """The answers of this check that name the brand."""
        return sum(1 for answer in self.answers if any(mention.brand_id == brand_id for mention in self.mentions[answer.id]))

    def scores(self, brands: List[Brand]) -> List[Dict[str, Any]]:
        ids = {brand.id for brand in brands}
        all_mentions = sum(1 for answer in self.answers for mention in self.mentions[answer.id] if mention.brand_id in ids) or 1
        scores = []
        for brand in brands:
            theirs = [mention for answer in self.answers for mention in self.mentions[answer.id] if mention.brand_id == brand.id]
            scores.append(
                {
                    "brandId": brand.id,
                    "visibility": round(len({mention.answer_id for mention in theirs}) / len(self.answers), 4) if self.answers else 0.0,
                    "shareOfVoice": round(len(theirs) / all_mentions, 4),
                    "avgPosition": round(sum(mention.position for mention in theirs) / len(theirs), 1) if theirs else None,
                    "sentiment": half_up(sum(TONE.get(mention.tone, 50) for mention in theirs) / len(theirs)) if theirs else None,
                }
            )
        return scores

    def domains(self) -> List[str]:
        """Every site this check's answers cite."""
        return sorted({citation.domain for answer in self.answers for citation in self.citations[answer.id]})

    def sources(self, brands: List[Brand], stored: Optional[Dict[str, List[DomainType]]] = None) -> List[Dict[str, Any]]:
        """The cited sites, the most cited first. A site's count is the answers citing it. Each has its type by
        the report spec (`domainType`, `control`, `route`, `review`: `domains.resolve`, Phase 0 item 0.4), the
        six kinds the app's other pages show (`type`), whether it lists the client and which tracked competitors
        are beside it (named in the answers citing it, or on its pages once read). `stored` holds the reviews
        and the AI's answers for these sites (`domains.stored_for`)."""
        client = next(brand for brand in brands if brand.own)
        rivals = [brand for brand in brands if not brand.own]
        rival_ids = {brand.id for brand in rivals}
        sites: Dict[str, Dict[str, Any]] = {}
        for answer in self.answers:
            named = {mention.brand_id for mention in self.mentions[answer.id]} & rival_ids
            for citation in self.citations[answer.id]:
                site = sites.setdefault(citation.domain, {"answers": set(), "pages": defaultdict(set), "titles": {}, "rivals": set()})
                site["answers"].add(answer.id)
                site["pages"][citation.url].add(answer.id)
                site["rivals"] |= named
                if citation.title:
                    site["titles"].setdefault(citation.url, citation.title)
        found = []
        for domain in sorted(sites, key=lambda domain: (-len(sites[domain]["answers"]), domain)):
            known = (self.run.sources or {}).get(domain) or {}
            typed = domains.resolve(domain, client.domain, [(rival.name, rival.domain) for rival in rivals], stored or {}, client.project_id)
            on_pages = {brand_id for names in (known.get("pages") or {}).values() for brand_id in names or []} & rival_ids
            pages = sorted(sites[domain]["pages"].items(), key=lambda page: (-len(page[1]), page[0]))
            found.append(
                {
                    "domain": domain,
                    "type": domains.kind(typed["type"]),
                    "domainType": typed["type"],
                    "control": typed["control"],
                    "route": typed["route"],
                    "review": typed["review"],
                    "count": len(sites[domain]["answers"]),
                    "brandListed": typed["type"] == "client_owned" or bool(known.get("brandListed")),
                    # Whether its cited pages were read: one read names the client or says whom it names. A site whose
                    # pages weren't read read "No" (6 Dec 2026, the audit): it is "not read" now (`fixes.read_pages`)
                    "checked": typed["type"] == "client_owned" or bool(known.get("brandListed")) or any(names is not None for names in (known.get("pages") or {}).values()),
                    "rivals": sorted(sites[domain]["rivals"] | on_pages),
                    # Who a page names is known once it was read (`fixes.read_pages`)
                    "pages": [{"url": url, "title": sites[domain]["titles"].get(url), "count": len(cited), "mentions": (known.get("pages") or {}).get(url)} for url, cited in pages[:10]],
                }
            )
        return found

    def results(self, prompts: List[Prompt], brands: List[Brand], sites: Iterable[str] = ()) -> List[Dict[str, Any]]:
        """The questions this run asked, each with its answers; mentions of the tracked brands only. `sites`: the cited
        sites that are no business (`not_businesses`), whose names aren't among the businesses an answer names."""
        ids = {brand.id for brand in brands}
        sites = list(sites)
        by_prompt: Dict[str, List[Answer]] = defaultdict(list)
        for answer in self.answers:
            by_prompt[answer.prompt_id].append(answer)
        return [
            {
                "prompt": prompt_json(prompt),
                "answers": [
                    {
                        "sample": sample,
                        "engine": answer.engine,
                        "text": answer.text,
                        "mentions": [
                            {"brandId": mention.brand_id, "position": mention.position, "tone": mention.tone, "recommended": mention.recommended}
                            for mention in sorted(self.mentions[answer.id], key=lambda mention: mention.position)
                            if mention.brand_id in ids
                        ],
                        # The businesses it names that aren't tracked, in its order: what a page action's evidence names
                        "others": [mention.name for mention in sorted(self.mentions[answer.id], key=lambda mention: mention.position) if mention.brand_id not in ids and not domains.site_named(mention.name, sites)],
                        "citations": [{"url": citation.url, "domain": citation.domain, "title": citation.title} for citation in self.citations[answer.id]],
                        "searches": answer.searches or [],
                    }
                    for sample, answer in enumerate(sorted(by_prompt[prompt.id], key=lambda answer: (answer.engine, answer.sample)), start=1)
                ],
            }
            for prompt in prompts
            if by_prompt[prompt.id]
        ]

    def untracked(self, brands: List[Brand], dismissed: List[str]) -> List[Dict[str, Any]]:
        ids = {brand.id for brand in brands}
        hidden = {name.casefold() for name in dismissed}
        named: Dict[str, set] = defaultdict(set)
        spelled: Dict[str, str] = {}
        for answer in self.answers:
            for mention in self.mentions[answer.id]:
                if mention.brand_id not in ids:
                    key = mention.name.casefold()
                    named[key].add(answer.id)
                    spelled.setdefault(key, mention.name)
        return [{"name": spelled[key], "answers": len(answers), "dismissed": key in hidden} for key, answers in sorted(named.items(), key=lambda item: (-len(item[1]), item[0]))]


# A rerun ends as this, never "done" (`app/rerun.py`): only one question's report counts it
RERUN_DONE = "rerun_done"


def _checks(db: Db, project: Project, prompt_ids: List[str], until: Optional[str], reruns: bool = False) -> List[_Check]:
    """The project's finished runs, oldest first, each over the questions asked for; a run that asked none of them is left out.
    `reruns`: a rerun of these questions counts too (one question's own report)."""
    ended = ["done", RERUN_DONE] if reruns else ["done"]
    runs = list(db.scalars(select(Run).where(Run.project_id == project.id, Run.status.in_(ended)).order_by(Run.collected_at)))
    if until is not None:
        index = next((index for index, run in enumerate(runs) if run.id == until), None)
        if index is None:
            raise ProjectError(404, "run_not_found")
        runs = runs[: index + 1]
    if not runs or not prompt_ids:
        return []
    answers = list(db.scalars(select(Answer).where(Answer.run_id.in_([run.id for run in runs]), Answer.prompt_id.in_(prompt_ids))))
    answer_ids = [answer.id for answer in answers]
    mentions: Dict[str, List[Mention]] = defaultdict(list)
    citations: Dict[str, List[Citation]] = defaultdict(list)
    if answer_ids:
        for mention in db.scalars(select(Mention).where(Mention.answer_id.in_(answer_ids))):
            mentions[mention.answer_id].append(mention)
        for citation in db.scalars(select(Citation).where(Citation.answer_id.in_(answer_ids)).order_by(Citation.id)):
            citations[citation.answer_id].append(citation)
    by_run: Dict[str, List[Answer]] = defaultdict(list)
    for answer in answers:
        by_run[answer.run_id].append(answer)
    return [_Check(run, by_run[run.id], mentions, citations) for run in runs if by_run[run.id]]


def _facts_found(db: Db, project: Project, run: Run) -> List[Dict[str, Any]]:
    """The wrong facts a check found: first found at it or before, and found again (or kept open) at it or after. A
    later check that finds one again moves its last check on (`fixes.check_facts`, `brand_facts`), which took it out of
    the report of the check before when only the last check's were read (6 Dec 2026, the audit's last finding)."""
    when = {row.id: row.collected_at for row in db.scalars(select(Run).where(Run.project_id == project.id))}
    found = [
        (when.get(fact.first_run_id) or run.collected_at, fact)
        for fact in db.scalars(select(WrongFact).where(WrongFact.project_id == project.id))
        if fact.last_run_id in when and (when.get(fact.first_run_id) or run.collected_at) <= run.collected_at <= when[fact.last_run_id]
    ]
    # One from a brand answer has no question of the project's: its own question and assistant come with it,
    # and its claim in the three languages. The first found first
    return [
        {
            "claim": fact.claim,
            "correct": fact.correct,
            "promptId": fact.prompt_id,
            "foundAt": iso(first),
            **({"texts": {"claim": fact.details["claim"], "correct": fact.details["correct"]}, "question": fact.details.get("question"), "engine": fact.details.get("engine")} if fact.details else {}),
        }
        for first, fact in sorted(found, key=lambda item: (item[0], item[1].claim))
    ]


def _wrong_facts(db: Db, project: Project, checks: List[_Check], prompt_ids: set, issued: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
    """The wrong facts the latest of these checks found, each with when it was first found: as its report was issued
    (`issued`), else as they stand."""
    if not checks:
        return []
    # The latest full check: a rerun reads no wrong facts
    latest = next((check.run for check in reversed(checks) if check.run.status == "done"), checks[-1].run)
    found = issued["wrongFacts"] if issued and isinstance(issued.get("wrongFacts"), list) else _facts_found(db, project, latest)
    return [fact for fact in found if fact.get("promptId") in prompt_ids or not fact.get("promptId")]


def asked_words(db: Db, project: Project, run: Run) -> Dict[str, Tuple[str, str]]:
    """The words a check asked each of its questions in, and their language, by the question's id: the slot log's (since
    21 Nov 2026), else a first check's own list, each question the one its answers were saved under (their words are the
    same). A question reworded since shows what its answers answered (6 Dec 2026, the audit)."""
    found: Dict[str, Tuple[str, str]] = {}
    for slot in db.scalars(select(Slot).where(Slot.run_id == run.id, Slot.prompt_group == "discovery").order_by(Slot.run_index)):
        if slot.prompt_id:
            found.setdefault(slot.prompt_id, (slot.question, slot.language))
    if found or run.kind != "first" or not project.first_run_id:
        return found
    first = db.get(FirstRun, project.first_run_id)
    raw = (first.raw or {}) if first is not None else {}
    questions = (raw.get("profile") or {}).get("questions") or []
    saved = {(answer.engine, answer.text): answer.prompt_id for answer in db.scalars(select(Answer).where(Answer.run_id == run.id))}
    for item in raw.get("answers") or []:
        index, prompt = item.get("question"), saved.get((item.get("engine"), item.get("text")))
        if prompt and isinstance(index, int) and 0 <= index < len(questions):
            found.setdefault(prompt, (str(questions[index].get("text") or ""), str(questions[index].get("language") or "")))
    return found


def _in_words(results: List[Dict[str, Any]], words: Dict[str, Tuple[str, str]]) -> List[Dict[str, Any]]:
    """Each question as the check asked it (`asked_words`), where the check wrote that down."""
    return [{**result, "prompt": {**result["prompt"], "text": words[result["prompt"]["id"]][0] or result["prompt"]["text"], "language": words[result["prompt"]["id"]][1] or result["prompt"]["language"]}} if result["prompt"]["id"] in words else result for result in results]


def report(db: Db, project: Project, language: Optional[str] = None, topic: Optional[str] = None, prompt_id: Optional[str] = None, run_id: Optional[str] = None, engine: Optional[str] = None, asked: Optional[bool] = None) -> Dict[str, Any]:
    """The report of the project's latest check, or of `run_id`'s, with every check before it. `asked`: every question
    the checks asked, archived since or not, in the words the latest of them asked it (`asked_words`): a check's report
    is the check as it was, as its data object is (6 Dec 2026, the audit: a question archived after its check left the
    report's lists, 15 answers became 13, while the data object counted 15). A check's own report (`run_id`) is asked so
    by default; the app's pages read the latest without the archived questions, as before."""
    asked = run_id is not None if asked is None else asked
    # A check's own report reads the check as it was issued (`view_of`); the app's pages read the project as it is now
    view = view_of(db, project, db.get(Run, run_id)) if run_id is not None and prompt_id is None else View(brands_of(db, project.id), prompts_of(db, project.id))
    brands = view.brands
    prompts = view.prompts
    if prompt_id is not None:
        # One question's report, archived or not
        prompts = [prompt for prompt in prompts if prompt.id == prompt_id]
        if not prompts:
            raise ProjectError(404, "prompt_not_found")
    else:
        prompts = [prompt for prompt in prompts if (asked or prompt.archived_at is None) and (not language or prompt.language == language) and (not topic or prompt.topic == topic)]
    checks = _checks(db, project, [prompt.id for prompt in prompts], run_id, reruns=prompt_id is not None)
    # The assistants that answered in the latest check, whatever one the page is looking at
    answered = Counter(answer.engine for answer in checks[-1].answers) if checks else Counter()
    assistants = [{"engine": key, "name": ENGINE_NAMES.get(key, key), "answers": answered[key]} for key in ENGINE_NAMES if answered[key]]
    if engine in answered:
        # One assistant's report: every check over its answers alone; a check where it wasn't asked is left out
        checks = [_Check(check.run, theirs, check.mentions, check.citations) for check in checks for theirs in [[answer for answer in check.answers if answer.engine == engine]] if theirs]
    else:
        engine = None
    latest = checks[-1] if checks else None
    before = checks[-2] if len(checks) > 1 else None
    # What only a full check reads (the brand questions, the facts, the research): a rerun asks the questions alone
    full = next((check for check in reversed(checks) if check.run.status == "done"), None)
    # The cited sites' reviews and AI types, read once for every check shown
    stored = domains.stored_for(db, {domain for check in checks for domain in check.domains()}, project.id)

    client_id = next(brand.id for brand in brands if brand.own)
    scores = latest.scores(brands) if latest else [{"brandId": brand.id, "visibility": 0.0, "shareOfVoice": 0.0, "avgPosition": None, "sentiment": None} for brand in brands]
    earlier = {score["brandId"]: score["visibility"] for score in before.scores(brands)} if before else {}
    wrong = _wrong_facts(db, project, checks, {prompt.id for prompt in prompts}, view.issued)
    method = dict(latest.run.method or {}) if latest else {"engine": "ChatGPT", "model": "", "webSearch": True, "samples": 1}
    top = latest.sources(brands, stored) if latest else []
    return {
        "project": project_json(db, project, brands),
        "period": "week",
        "method": {**method, "collectedAt": iso(latest.run.collected_at if latest else now())},
        # When the check's report was issued, which it reads as it was then (`fixes.issue`); null: read as it stands
        "issuedAt": view.issued.get("at") if view.issued else None,
        "scores": [{**score, "trend": round(score["visibility"] - earlier.get(score["brandId"], score["visibility"]), 4)} for score in scores],
        "prompts": _in_words(latest.results(prompts, brands, not_businesses(top)), asked_words(db, project, latest.run) if asked else {}) if latest else [],
        "topSources": top,
        "wrongFacts": wrong,
        # False: nobody checked this run's answers against the client's facts, so an empty list is not "none found"
        "factsChecked": bool(full and full.run.facts_checked),
        # The answers naming the client whose check against its facts failed: while any, never "none found"
        "factsUnchecked": (full.run.facts_unchecked or 0) if full else 0,
        # What each assistant said of the business by name at this check; [] when no brand question was asked
        "brandView": [view for view in (full.run.brand_view if full else None) or [] if not engine or view.get("engine") == engine],
        # Its questions, brand questions and topics in the three languages, as `translate` keeps them: the report shows
        # them in its reader's language (6 Dec 2026). A text not translated yet is shown as written
        "translations": _translations_of(project, prompts),
        "engines": assistants,
        # Each check's answers and those naming the client: Hisobotlar's register and the project cards show the
        # count in the place of the 0–100 score (report spec Phase 0 item 0.2)
        # Since 6 Dec 2026 each with how it was asked: its answers by assistant, and `asked`, the same for two checks that
        # put the same questions to the same assistants as often, so the pages compare only those (the report compared a
        # check on two assistants with one on four, "You rose to 4th place")
        "history": [
            {"runId": check.run.id, "collectedAt": iso(check.run.collected_at), "scores": check.scores(brands), "answers": len(check.answers), "named": check.named(client_id), "engines": dict(Counter(answer.engine for answer in check.answers)), "asked": _asked(check)}
            for check in checks
        ],
        "sourceHistory": [
            {
                "collectedAt": iso(check.run.collected_at),
                "answers": len(check.answers),
                "sources": [{"domain": source["domain"], "type": source["type"], "count": source["count"], "pages": [{"url": page["url"], "count": page["count"]} for page in source["pages"]]} for source in check.sources(brands, stored)],
            }
            for check in checks
        ],
        "untrackedBrands": latest.untracked(brands, project.dismissed or []) if latest else [],
        "nextRunAt": next_check(project.plan) if settings.weekly_runs and project.paid and prompts and run_id is None else None,
        # Why AI names others and not the client, per lost question of the check shown (`research`); null until researched
        "research": (full.run.research or {}).get("items") if full and full.run.research else None,
        # The same research for Google's AI Overview alone: its questions that name others and not the client (5 Dec
        # 2026); null until researched
        "googleResearch": (full.run.research or {}).get("google") if full and full.run.research else None,
        # The client's website as AI's crawlers read it and what to change (`website`, 2 Dec 2026); null until read
        "website": full.run.website if full and full.run.website else None,
    }


def _asked(check: "_Check") -> str:
    """What a check asked, as a short key: the same for two checks that put the same questions to the same assistants as
    many times each."""
    asked = Counter(f"{answer.prompt_id}:{answer.engine}" for answer in check.answers)
    return hashlib.sha1("\n".join(f"{key}={count}" for key, count in sorted(asked.items())).encode("utf-8")).hexdigest()[:12]


def next_check_at(plan: str) -> datetime.datetime:
    """The plan's first check day after now, at 06:00 in Tashkent (01:00 UTC)."""
    moment = now().replace(hour=1, minute=0, second=0, microsecond=0)
    while moment <= now() or moment.weekday() not in CHECK_DAYS.get(plan, [0]):
        moment += datetime.timedelta(days=1)
    return moment


def next_check(plan: str) -> str:
    return iso(next_check_at(plan))


# Around a full check's time, what the bar says (the review of the next check's timer, 6 Dec 2026): the timer asks the due
# projects one after another, so a check may start a while after 06:00 ("waiting" for up to `WAITING`); a finished one is
# "ready" for `READY_FOR`; one that failed or whose process stopped is "delayed" for `DELAYED_FOR` (the team is told and
# finishes it, `weekly --resume`), then the countdown to the next goes on
WAITING = datetime.timedelta(hours=6)
READY_FOR = datetime.timedelta(hours=12)
DELAYED_FOR = datetime.timedelta(hours=24)
# How long the steps after a check may take before its report counts as published without `runs.issued`
PUBLISHED_AFTER = datetime.timedelta(hours=1)


def _due_at(plan: str) -> Optional[datetime.datetime]:
    """The plan's latest check time that has come: 06:00 in Tashkent on its check days, within the last week."""
    moment = now().replace(hour=1, minute=0, second=0, microsecond=0)
    for _ in range(8):
        if moment <= now() and moment.weekday() in CHECK_DAYS.get(plan, [0]):
            return moment
        moment -= datetime.timedelta(days=1)
    return None


def schedule(db: Db, project: Project) -> Optional[Dict[str, Any]]:
    """When the project's next full check is (`nextAt`), and what the one that came due is doing (`due`): `waiting` (its
    time has come, the timer not at it yet), `collecting` (asking: its answers in of all), `reading` (its answers, then
    the steps after it), `ready` (its report published: `runId`) or `delayed`; None the rest of the time. Read from the
    check's own row, never from the browser's clock. None for a project the timer doesn't check."""
    if not (settings.weekly_runs and project.paid):
        return None
    moment = now()
    due = _due_at(project.plan)
    latest = db.scalar(select(Run).where(Run.project_id == project.id, Run.kind == "weekly").order_by(Run.collected_at.desc()).limit(1))
    state: Optional[Dict[str, Any]] = None
    if latest is not None and latest.status in ("running", "analyzing"):
        # Its process stopped: delayed until the team resumes it
        if slots.stopped(db, latest):
            state = {"state": "delayed"}
        else:
            state = {"state": "collecting" if latest.status == "running" else "reading", "answered": latest.answered, "total": latest.total}
    elif latest is not None and latest.status == "done" and moment - latest.collected_at < READY_FOR:
        published = bool(latest.issued) or moment - latest.collected_at > PUBLISHED_AFTER
        state = {"state": "ready", "runId": latest.id} if published else {"state": "reading", "answered": latest.answered, "total": latest.total}
    elif latest is not None and latest.status == "failed" and moment - latest.collected_at < DELAYED_FOR:
        state = {"state": "delayed"}
    elif due is not None and moment - due < WAITING and (latest is None or latest.collected_at < due):
        state = {"state": "waiting"}
    if state is not None:
        state["dueAt"] = iso(due) if due is not None else None
    return {"nextAt": next_check(project.plan), "due": state}


# --- what the pages change -----------------------------------------------------------------------------
# Every function here changes the session and leaves the commit to its caller (`main.in_project`).

FACT_MAX_LENGTH = 300
NAME_MAX_LENGTH = 120


def _names(values: Any, limit: int = 30) -> List[str]:
    """A list of short names as typed: trimmed, no empties, no repeats (case aside)."""
    kept: Dict[str, str] = {}
    for value in values if isinstance(values, list) else []:
        name = _clean(value)[:NAME_MAX_LENGTH]
        if name:
            kept.setdefault(name.casefold(), name)
    return list(kept.values())[:limit]


def _tracked(db: Db, project: Project) -> List[Prompt]:
    return [prompt for prompt in prompts_of(db, project.id) if prompt.archived_at is None]


def _room(db: Db, project: Project, more: int) -> None:
    if len(_tracked(db, project)) + more > PLAN_LIMITS[project.plan]["prompts"]:
        raise ProjectError(409, "prompt_limit")


def _prompt(db: Db, project: Project, prompt_id: str) -> Prompt:
    prompt = db.get(Prompt, prompt_id)
    if prompt is None or prompt.project_id != project.id:
        raise ProjectError(404, "prompt_not_found")
    return prompt


def _language(value: Any) -> str:
    """A question's language: Uzbek, Russian or English (since 16 Nov 2026); Uzbek for anything else."""
    return value if value in firstrun.QUESTION_LANGUAGES else "uz"


def topics(db: Db, project: Project) -> List[str]:
    """The project's topics in their order: those of its tracked questions, then the ones without a question yet."""
    return list(dict.fromkeys([prompt.topic for prompt in _tracked(db, project) if prompt.topic] + list(project.topics or [])))


def tags(db: Db, project: Project) -> List[Dict[str, Any]]:
    counted = Counter(tag for prompt in _tracked(db, project) for tag in prompt.tags or [])
    names = {name.casefold(): name for name in list(project.tags or []) + list(counted)}
    return [{"name": name, "prompts": counted.get(name, 0)} for name in sorted(names.values(), key=str.casefold)]


def add_prompts(db: Db, project: Project, body: Dict[str, Any]) -> List[Dict[str, Any]]:
    """One question or several, all or none. Asked from the next check."""
    existing = prompts_of(db, project.id)
    added: List[Prompt] = []
    for given in body.get("prompts") or []:
        text = _clean(given.get("text"))
        if not text:
            raise ProjectError(422, "text_required")
        if any(_same(text, prompt.text) for prompt in existing + added):
            raise ProjectError(422, "repeated_prompt")
        added.append(Prompt(project_id=project.id, text=text[:500], language=_language(given.get("language")), topic=_clean(given.get("topic"))[:NAME_MAX_LENGTH], location=_clean(given.get("location")) or project.city, tags=[], position=len(existing) + len(added)))
    if not added:
        raise ProjectError(422, "no_prompts")
    _room(db, project, len(added))
    db.add_all(added)
    db.flush()
    return [prompt_json(prompt) for prompt in added]


def update_prompt(db: Db, project: Project, prompt_id: str, body: Dict[str, Any]) -> Dict[str, Any]:
    prompt = _prompt(db, project, prompt_id)
    text = _clean(body.get("text"))
    if not text:
        raise ProjectError(422, "text_required")
    if any(other.id != prompt.id and _same(text, other.text) for other in prompts_of(db, project.id)):
        raise ProjectError(422, "repeated_prompt")
    prompt.text, prompt.language, prompt.topic = text[:500], _language(body.get("language")), _clean(body.get("topic"))[:NAME_MAX_LENGTH]
    prompt.location = _clean(body.get("location")) or prompt.location or project.city
    return prompt_json(prompt)


def update_prompts(db: Db, project: Project, body: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Several questions at once: archive them, track them again, move them to a topic, set tags or fact-checking."""
    chosen = [_prompt(db, project, prompt_id) for prompt_id in dict.fromkeys(body.get("ids") or [])]
    if body.get("archived") is False:
        _room(db, project, sum(1 for prompt in chosen if prompt.archived_at is not None))
    for prompt in chosen:
        if body.get("archived") is True and prompt.archived_at is None:
            prompt.archived_at = now()
        elif body.get("archived") is False:
            prompt.archived_at = None
        if isinstance(body.get("topic"), str):
            prompt.topic = _clean(body["topic"])[:NAME_MAX_LENGTH]
        if isinstance(body.get("tags"), list):
            prompt.tags = _names(body["tags"])
        if isinstance(body.get("factCheck"), bool):
            prompt.fact_check = body["factCheck"]
    return [prompt_json(prompt) for prompt in chosen]


def add_topic(db: Db, project: Project, body: Dict[str, Any]) -> List[str]:
    name = _clean(body.get("name"))[:NAME_MAX_LENGTH]
    if not name:
        raise ProjectError(422, "name_required")
    if any(_same(name, topic) for topic in topics(db, project)):
        raise ProjectError(409, "topic_exists")
    project.topics = list(project.topics or []) + [name]
    return topics(db, project)


def rename_topic(db: Db, project: Project, topic: str, body: Dict[str, Any]) -> List[str]:
    name = _clean(body.get("name"))[:NAME_MAX_LENGTH]
    if not name:
        raise ProjectError(422, "name_required")
    if any(_same(name, other) and not _same(other, topic) for other in topics(db, project)):
        raise ProjectError(409, "topic_exists")
    for prompt in prompts_of(db, project.id):
        if _same(prompt.topic, topic):
            prompt.topic = name
    project.topics = [name if _same(kept, topic) else kept for kept in project.topics or []]
    return topics(db, project)


def delete_topic(db: Db, project: Project, topic: str) -> None:
    """Its tracked questions are archived: they keep their answers."""
    for prompt in _tracked(db, project):
        if _same(prompt.topic, topic):
            prompt.archived_at = now()
    project.topics = [kept for kept in project.topics or [] if not _same(kept, topic)]


def add_tags(db: Db, project: Project, body: Dict[str, Any]) -> List[Dict[str, Any]]:
    have = {tag["name"].casefold() for tag in tags(db, project)}
    project.tags = list(project.tags or []) + [name for name in _names(body.get("names")) if name.casefold() not in have]
    return tags(db, project)


def rename_tag(db: Db, project: Project, tag: str, body: Dict[str, Any]) -> List[Dict[str, Any]]:
    name = _clean(body.get("name"))[:NAME_MAX_LENGTH]
    if not name:
        raise ProjectError(422, "name_required")
    if any(_same(name, other["name"]) and not _same(other["name"], tag) for other in tags(db, project)):
        raise ProjectError(409, "tag_exists")
    for prompt in prompts_of(db, project.id):
        prompt.tags = _names([name if _same(kept, tag) else kept for kept in prompt.tags or []])
    project.tags = _names([name if _same(kept, tag) else kept for kept in project.tags or []] + [name])
    return tags(db, project)


def delete_tag(db: Db, project: Project, tag: str) -> None:
    for prompt in prompts_of(db, project.id):
        prompt.tags = [kept for kept in prompt.tags or [] if not _same(kept, tag)]
    project.tags = [kept for kept in project.tags or [] if not _same(kept, tag)]


def _spellings(brand: Brand) -> List[str]:
    return [brand.name, *(brand.aliases or [])]


def _claim_mentions(db: Db, project: Project, brand: Brand) -> None:
    """A brand tracked from now on gets the mentions the answers already hold under its name, so its numbers appear at once.
    Only a name no brand holds is claimed, one an answer, never in an answer that names the brand already; and none in a
    check whose report was issued with the brand tracked (a competitor tracked again): that report counted what it counted
    (6 Dec 2026). A report issued without the brand reads a claimed mention as the name it was (`view_of`)."""
    runs = list(db.scalars(select(Run).where(Run.project_id == project.id)))
    kept_with_it = {run.id for run in runs if isinstance(run.issued, dict) and any(item.get("id") == brand.id for item in run.issued.get("brands") or [])}
    run_ids = [run.id for run in runs if run.id not in kept_with_it]
    if not run_ids:
        return
    answer_ids = list(db.scalars(select(Answer.id).where(Answer.run_id.in_(run_ids))))
    claimed = set(db.scalars(select(Mention.answer_id).where(Mention.answer_id.in_(answer_ids), Mention.brand_id == brand.id)))
    for mention in db.scalars(select(Mention).where(Mention.answer_id.in_(answer_ids), Mention.brand_id.is_(None))):
        if mention.answer_id not in claimed and (_same(mention.name, brand.name) or web.names(mention.name, _spellings(brand))):
            mention.brand_id = brand.id
            claimed.add(mention.answer_id)


def add_competitor(db: Db, project: Project, body: Dict[str, Any]) -> None:
    name = _clean(body.get("name"))[:NAME_MAX_LENGTH]
    if not name:
        raise ProjectError(422, "name_required")
    brands = brands_of(db, project.id)
    if any(_same(name, brand.name) for brand in brands):
        raise ProjectError(409, "brand_tracked")
    if len(brands) - 1 >= PLAN_LIMITS[project.plan]["competitors"]:
        raise ProjectError(409, "competitor_limit")
    every = list(db.scalars(select(Brand).where(Brand.project_id == project.id)))
    aliases = _names(body.get("aliases"))
    domain = web.domain_of(body["domain"]) if body.get("domain") else ""
    # A competitor added later goes last: the order is a brand's chart color. One tracked before comes back as it was,
    # its answers with it (`remove_competitor` keeps them under its id)
    brand = next((old for old in every if old.removed_at is not None and _same(name, old.name)), None)
    position = max(old.position for old in every) + 1
    if brand is not None:
        brand.removed_at, brand.position = None, position
        brand.aliases, brand.domain = aliases or brand.aliases or [], domain or brand.domain
    else:
        brand = Brand(project_id=project.id, name=name, aliases=aliases, domain=domain, position=position)
        db.add(brand)
    db.flush()
    _claim_mentions(db, project, brand)
    project.dismissed = [hidden for hidden in project.dismissed or [] if not _same(hidden, name)]


def _competitor(db: Db, project: Project, brand_id: str) -> Brand:
    brand = db.get(Brand, brand_id)
    if brand is None or brand.project_id != project.id or brand.own or brand.removed_at is not None:
        raise ProjectError(404, "brand_not_found")
    return brand


def remove_competitor(db: Db, project: Project, brand_id: str) -> None:
    """Not tracked from now on: the pages read its mentions as an untracked name, so it can be tracked again. The row and
    its mentions stay (6 Dec 2026): a report issued while it was tracked still counts it, and the deletion that made its
    mentions nameless took it out of every earlier report."""
    _competitor(db, project, brand_id).removed_at = now()


def _rename(db: Db, project: Project, brand: Brand, body: Dict[str, Any]) -> None:
    if "name" in body:
        name = _clean(body["name"])[:NAME_MAX_LENGTH]
        if not name:
            raise ProjectError(422, "name_required")
        if any(other.id != brand.id and _same(name, other.name) for other in brands_of(db, project.id)):
            raise ProjectError(409, "brand_tracked")
        brand.name = name
    if "aliases" in body:
        brand.aliases = _names(body["aliases"])
    if "domain" in body:
        if brand.own or body["domain"]:
            try:
                domain = firstrun.normalize(body["domain"] or "")
            except firstrun.FirstRunError as error:
                raise ProjectError(422, error.code) from error
            if brand.own and domain != brand.domain and domain_taken(db, domain, but=project.id):
                raise ProjectError(409, "domain_taken")
            brand.domain = domain
        else:
            brand.domain = ""


def update_competitor(db: Db, project: Project, brand_id: str, body: Dict[str, Any]) -> None:
    _rename(db, project, _competitor(db, project, brand_id), body)


def update_project(db: Db, project: Project, body: Dict[str, Any]) -> None:
    """The brand profile: any of the fields, the rest stay."""
    _rename(db, project, next(brand for brand in brands_of(db, project.id) if brand.own), body)
    for field in ("description", "category", "city"):
        if isinstance(body.get(field), str):
            setattr(project, field, _clean(body[field])[:1000 if field == "description" else 200])
    if _country(body.get("country")):
        project.country = _country(body.get("country"))
    for field in ("services", "customers", "identity"):
        if isinstance(body.get(field), list):
            setattr(project, field, _names(body[field]))
    # The brand questions, replaced as a whole (Sozlamalar › Brend savollari); asked from the next check on
    if isinstance(body.get("brandQuestions"), list):
        project.brand_questions = _brand_questions(body["brandQuestions"], "", "")


def dismiss_brand(db: Db, project: Project, body: Dict[str, Any]) -> None:
    name = _clean(body.get("name"))
    hidden = [kept for kept in project.dismissed or [] if not _same(kept, name)]
    project.dismissed = hidden + [name] if body.get("dismissed") and name else hidden


def set_facts(db: Db, project: Project, body: Dict[str, Any]) -> List[str]:
    facts = list(dict.fromkeys(_clean(fact) for fact in body.get("facts") or [] if _clean(fact)))
    if any(len(fact) > FACT_MAX_LENGTH for fact in facts):
        raise ProjectError(422, "fact_too_long")
    if len(facts) > PLAN_LIMITS[project.plan]["facts"]:
        raise ProjectError(409, "fact_limit")
    project.facts = facts
    return facts


def report_settings(project: Project) -> Dict[str, Any]:
    return {"telegramChat": None, "email": "", "language": "uz", "agencyName": "", **(project.report_settings or {})}


def set_report_settings(db: Db, project: Project, body: Dict[str, Any]) -> Dict[str, Any]:
    kept = report_settings(project)
    if isinstance(body.get("email"), str):
        email = body["email"].strip()
        if email and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]{2,}", email):
            raise ProjectError(422, "bad_email")
        kept["email"] = email
    if body.get("language") in ("uz", "ru", "en"):
        kept["language"] = body["language"]
    if isinstance(body.get("agencyName"), str):
        if body["agencyName"].strip() and project.plan != "agency":
            raise ProjectError(403, "agency_plan_only")
        kept["agencyName"] = body["agencyName"].strip()[:NAME_MAX_LENGTH]
    if body.get("telegram") == "connect":
        # The bot doesn't exist yet, and no chat may be shown as tied when none is
        raise ProjectError(501, "telegram_not_built")
    if body.get("telegram") == "disconnect":
        kept["telegramChat"] = None
    project.report_settings = kept
    return kept
