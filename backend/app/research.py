"""Why AI names others and not the client: the win–loss research of report spec §4.5 (Phase 1 there; built on 23 Nov 2026
at the user's "Build research + decision page", after a free check's report read "not enough answers" everywhere).

For each buyer question of a check whose answers name some business and never the client, the page an answer cited for
that business is read beside the client's own website, and the reading model says which facts that page gives and the
client's doesn't, quoting both, with a short section the client could put on its page. Every finding is labelled
`automated` (spec rule 10). What the model returns is checked in code before it is kept (spec rule 2, "the LLM never
types a number"): a quote that isn't word for word on its page is dropped, a fact with a figure is dropped, a number in
the suggested section that isn't on the client's website becomes a blank to fill, and an address of the client's that
wasn't read is dropped. The sentence the assistant said about the business is cut from its answer by code, verbatim.

Kept on the run (`runs.research`) and served with the report (`projects.report`); the page actions take their missing
facts from it (`fixes.suggested`), the briefs their evidence. It asks Gemini on Vertex, without Google Search (the
reading model, `READ_MODEL`); nothing goes to the assistants that answer buyers.
"""

from __future__ import annotations

import re
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Dict, List, Optional, Set, Tuple
from urllib.parse import urlparse

from . import engines, projects
from .db import FirstRun, Project, Run, SessionLocal, now
from .engines import web
from .firstrun import STR, THIN_WORDS, arr, obj, words_of

# At most this many questions are researched a check, and this many pages read for them: a free check has ten questions
QUESTIONS = 10
PAGE_CHARS = 7_000
QUOTE_CHARS = 300
# The client's website as the model gets it for a question (5 Dec 2026): a list of its pages, the text every page repeats
# (menu, header, footer) once, then the pages' own text, the closest to the question first (`client_site`), from the
# website reading's crawl of about 40 pages. Until then the first 14,000 characters of the first check's reading of 8
# pages, on a clinic's site mostly its home page's menu: the "closest page" to a question about its inpatient care was
# the menu's item, and a page on the topic it had was asked for
SITE_CHARS = 24_000
CLIENT_PAGE_CHARS = 5_000
INDEX_CHARS = 4_000
TOPIC_WEIGHT = 3
STEM = re.compile(r"[^\W\d_]{4,}")

RULES = """You compare, for one buyer question, the page of a competitor that an AI assistant cited when it named that competitor, with the client's own website. Your words go into a report for the client's owner.

Give:
- their_passage: the passage of the competitor page's main text that best answers the buyer's question, copied word for word from the page (at most 300 characters; never its menu, header or footer), or "" if no passage does.
- missing: up to 4 facts the competitor's page states that help answer the question and that the client's website does not state. For each: fact (what kind of fact it is, at most 12 words, never a number or a price, written three times: uz in Uzbek in Latin script, ru in Russian, en in English) and quote (the competitor page's words that state it, copied word for word, at most 200 characters).
- client_url: the address of the client's page that comes closest to answering the question: one of the addresses in square brackets in the client's text, or "".
- client_passage: the client's words that come closest to answering the question, copied word for word from the client's text (at most 300 characters), or "".
- fix: a short section of 3 to 6 sentences for the client's page, in the language of the buyer's question, that answers the question with the client's own facts. Where a fact the section needs (a price, a number, a period, a name) is not on the client's website, write a blank in square brackets, such as [price] or [delivery time], instead of inventing it.

Copy quotes exactly as they are written. Never invent a fact. Never write a number that is not on the client's website. If the competitor's page has nothing that answers the question, give an empty list of facts."""

SCHEMA = obj(their_passage=STR, missing=arr(obj(fact=obj(uz=STR, ru=STR, en=STR), quote=STR)), client_url=STR, client_passage=STR, fix=STR)
LANGUAGES = ("uz", "ru", "en")

NUMBER = re.compile(r"\d(?:[\d\s.,]*\d)?")
SENTENCE = re.compile(r"(?<=[.!?…])\s+|\n+")


def _flat(text: str) -> str:
    """For comparing a quote with its page: whitespace and quotes made alike, case ignored."""
    text = text.replace("«", '"').replace("»", '"').replace("“", '"').replace("”", '"').replace("’", "'").replace("ʻ", "'").replace("ʼ", "'")
    return " ".join(text.split()).casefold().strip(" .…\"'")


def found_in(quote: str, page: str) -> bool:
    """Whether a quote is the page's own words."""
    flat = _flat(quote)
    return len(flat) >= 8 and flat in _flat(page)


def _compact(text: str) -> str:
    return re.sub(r"[^a-zа-яё0-9]", "", text.casefold())


def site_of(name: str, domain: str) -> bool:
    """Whether a cited site is the named business's own: its name and the site's first word, one inside the other."""
    label = _compact(domain.split(".")[0] if not domain.startswith("www.") else domain.split(".")[1])
    word = _compact(name)
    return len(label) >= 4 and len(word) >= 4 and (label in word or word in label)


def sentence_about(text: str, name: str) -> str:
    """The answer's first sentence that names the business, verbatim (cut by code, never written by the model)."""
    for sentence in SENTENCE.split(text):
        if name.casefold() in sentence.casefold():
            # The answer's Markdown (bold, code) isn't its words
            sentence = " ".join(re.sub(r"\*\*|__|`", "", sentence).split()).strip("*#-•: ")
            return sentence[:QUOTE_CHARS]
    return ""


def blanks(fix: str, site: str) -> str:
    """The suggested section with every number that isn't on the client's website made a blank to fill."""
    have = {_compact(number) for number in NUMBER.findall(site)}
    return NUMBER.sub(lambda match: match.group(0) if _compact(match.group(0)) in have else "[…]", fix)


def lost_questions(report: Dict[str, Any], rivals: Dict[str, Tuple[str, str]], engine: Optional[str] = None) -> List[Dict[str, Any]]:
    """The questions whose answers name some business and never the client, each with the business to compare: the
    first one named that an answer cites a page of its own for, else the first named, with that answer's pages.
    `engine`: one assistant's answers alone (5 Dec 2026: Google's AI Overview, which can leave the client out where the
    others name it)."""
    client = report["project"]["brand"]["id"]
    lost: List[Dict[str, Any]] = []
    for result in report["prompts"]:
        answers = [answer for answer in result["answers"] if engine is None or answer["engine"] == engine]
        if not answers or any(mention["brandId"] == client for answer in answers for mention in answer["mentions"]):
            continue
        chosen: Optional[Dict[str, Any]] = None
        fallback: Optional[Dict[str, Any]] = None
        for answer in answers:
            named = [(rivals[mention["brandId"]][0], rivals[mention["brandId"]][1], True) for mention in answer["mentions"] if mention["brandId"] in rivals] + [(name, "", False) for name in answer.get("others") or []]
            for name, domain, tracked in named:
                pages = [citation for citation in answer["citations"] if (domain and citation["domain"].removeprefix("www.") == domain.removeprefix("www.")) or site_of(name, citation["domain"])]
                found = {"name": name, "tracked": tracked, "answer": answer, "pages": pages}
                if pages and chosen is None:
                    chosen = found
                if fallback is None:
                    fallback = found
        pick = chosen or fallback
        if pick is None:
            continue
        lost.append({"prompt": result["prompt"], **pick})
    return lost[:QUESTIONS]


def client_text(db: Any, project: Project, domain: str) -> str:
    """The client's website as the first check read it, pages headed by their addresses; read again when it wasn't kept."""
    first = db.get(FirstRun, project.first_run_id) if project.first_run_id else None
    kept = ((first.draft or {}).get("siteText") if first else "") or ""
    if kept:
        return kept
    pages = web.read_site(domain, "ru") or []
    return "\n\n".join(f"[{page['url']}]\n{page['text']}" for page in pages)[:40_000]


def client_pages(domain: str, report: Dict[str, Any]) -> Tuple[List[Dict[str, Any]], str]:
    """The client's pages as the website reading crawls them (`website.crawl_kept`, the pages the answers cite among
    them), and the text every page repeats. ([], "") when the site gives no page now: the first check's reading stands in."""
    from . import website  # here: `website` reads this module's helpers as it loads

    try:
        audit = website.crawl_kept(domain, list(website._cited_pages(report, web.domain_of(domain))))
    except Exception as error:  # a site that refuses or breaks the reading: the first check's reading stands in
        print(f"research: {domain} not read: {error!r}")
        return [], ""
    return [page for page in audit["pages"] if page.get("text")], audit.get("common") or ""


def _stems(text: str) -> Set[str]:
    """A text's words of four letters or more, by their first five, so a word's forms match ("кардиолог", "кардиология")."""
    return {word.casefold()[:5] for word in STEM.findall(text)}


def client_site(question: Dict[str, Any], pages: List[Dict[str, Any]], common: str, rival_title: str = "") -> str:
    """The client's website for one question: every page's address and title; the text every page repeats, once; then
    the pages' own text, those whose address, title and heading share the most words with the question, its topic and
    the rival's cited page first, the rest in the reading's order (the home page, the pages the answers cite, the pages
    with the business's facts), within `SITE_CHARS`."""
    index = "\n".join(f"[{page['url']}] {page.get('title') or ''}".rstrip() for page in pages)[:INDEX_CHARS]
    labels = {page["url"]: _stems(f"{re.sub(r'[/_.-]', ' ', urlparse(page['url']).path)} {page.get('title') or ''} {page.get('h1') or ''}") for page in pages}
    # A word in most pages' titles (the business's name, its city) tells no page from another; the question's topic
    # tells more than its other words ("частная клиника" matches the home page's title as well)
    on = Counter(stem for stems in labels.values() for stem in stems)
    everywhere = {stem for stem, count in on.items() if count > len(pages) / 2}
    asked = _stems(f"{question['prompt']['text']} {rival_title}") - everywhere
    topic = _stems(question["prompt"].get("topic") or "") - everywhere
    near = {url: len(stems & asked) + TOPIC_WEIGHT * len(stems & topic) for url, stems in labels.items()}
    parts = [f"Every page of the website (address and title):\n{index}"] + ([f"[every page]\n{common}"] if common else [])
    used = sum(len(part) for part in parts)
    for page in sorted(pages, key=lambda page: -near[page["url"]]):
        own = page["own"] if "own" in page else page.get("text") or ""
        block = f"[{page['url']}]\n{own[:CLIENT_PAGE_CHARS]}"
        if own and used + len(block) <= SITE_CHARS:
            parts.append(block)
            used += len(block)
    return "\n\n".join(parts)


def compare(question: Dict[str, Any], page: Optional[Tuple[str, str, str]], site: str, language: str, unread: bool = False) -> Tuple[Dict[str, Any], float]:
    """One question's finding: the model's comparison, checked against both pages. `unread`: the client's own website
    gave almost no words, so nothing is said about what it lacks (25 Nov 2026) and the model isn't asked."""
    answer = question["answer"]
    finding: Dict[str, Any] = {
        "promptId": question["prompt"]["id"],
        "question": question["prompt"]["text"],
        "language": question["prompt"]["language"],
        "engine": answer["engine"],
        "rival": {"name": question["name"], "tracked": question["tracked"]},
        "sentence": sentence_about(answer["text"], question["name"]),
        "review": "automated",
    }
    if page is None:
        # The answer cited no page of the business's own: nothing to compare, the question is watched
        return {**finding, "status": "no_page"}, 0.0
    url, title, text = page
    finding["page"] = {"url": url, "title": title or None}
    if unread:
        # The client's website showed almost no words (its text only with JavaScript): "your site doesn't say X" would
        # be about a page we couldn't read. Who AI named, what it said and the page it cited still stand
        return {**finding, "status": "site_unreadable"}, 0.0
    if not text:
        return {**finding, "status": "unreadable"}, 0.0
    content = (
        f"Report language: {language}\nBuyer question ({question['prompt']['language']}): {question['prompt']['text']}\n"
        f"The assistant named {question['name']}: {finding['sentence'] or '(no sentence)'}\n\n"
        f"The competitor's page the assistant cited ({url}):\n<<<\n{text[:PAGE_CHARS]}\n>>>\n\n"
        f"The client's website (pages headed by their addresses in square brackets; [every page] is the menu, header and footer each page repeats):\n<<<\n{site[:SITE_CHARS]}\n>>>"
    )
    try:
        read, usd = engines.read(RULES, content, "win_loss", SCHEMA)
    except engines.EngineError as error:
        print(f"research: {question['prompt']['id']} not compared: {error}")
        return {**finding, "status": "failed"}, 0.0
    addresses = set(re.findall(r"^\[(https?://[^\]\s]+)\]", site, re.MULTILINE))
    passage = str(read.get("their_passage") or "")[:QUOTE_CHARS]
    client_passage = str(read.get("client_passage") or "")[:QUOTE_CHARS]
    client_url = str(read.get("client_url") or "")
    missing = []
    for item in read.get("missing") or []:
        fact = item.get("fact") if isinstance(item.get("fact"), dict) else {}
        words = {language: " ".join(str(fact.get(language) or "").split())[:120] for language in LANGUAGES}
        # A fact the page doesn't state in those words, one missing a language, or one carrying a figure, isn't kept
        if found_in(str(item.get("quote") or ""), text) and all(words.values()) and not any(NUMBER.search(word) for word in words.values()):
            missing.append({"fact": words, "quote": " ".join(str(item.get("quote") or "").split())[:200]})
    missing = missing[:4]
    return {
        **finding,
        "status": "compared",
        "theirPassage": passage if found_in(passage, text) else None,
        "missing": missing,
        "clientUrl": client_url if client_url in addresses else None,
        "clientPassage": client_passage if found_in(client_passage, site) else None,
        "fix": blanks(" ".join(str(read.get("fix") or "").split()), site) or None,
    }, usd


def research(project_id: str, run_id: str) -> Optional[Dict[str, Any]]:
    """Researches a check's lost questions and keeps the findings on the run. Returns them; None when the check or the
    project is gone. Never raises: a background step."""
    try:
        with SessionLocal() as db:
            project, run = db.get(Project, project_id), db.get(Run, run_id)
            if project is None or run is None:
                return None
            brands = projects.brands_of(db, project_id)
            own = next(brand for brand in brands if brand.own)
            rivals = {brand.id: (brand.name, brand.domain or "") for brand in brands if not brand.own}
            report = projects.report(db, project, run_id=run_id)
            language = (project.report_settings or {}).get("language") or "en"
            site = client_text(db, project, own.domain)
        # The website as its reading crawls it, each question given its closest pages (`client_site`); the first check's
        # reading when the site gives nothing now
        pages, common = client_pages(own.domain, report) if own.domain else ([], "")
        unread = words_of(" ".join([common] + [page["own"] if "own" in page else page["text"] for page in pages]) if pages else site) < THIN_WORDS
        lost = lost_questions(report, rivals)
        # The same for Google's AI Overview alone (5 Dec 2026, the AI Overview advice): the questions whose overview names
        # others and not the client, with the pages the overview cited; kept apart (`google`), since the other
        # assistants may name the client there
        google_lost = lost_questions(report, rivals, engine="google_aio")
        # Each question's page: the business's own page the answer cited, read once however many questions cite it;
        # not read when the client's own website couldn't be, since nothing is compared then
        wanted = {question["pages"][0]["url"]: question["pages"][0] for question in lost + google_lost if question["pages"]}
        with ThreadPoolExecutor(max_workers=5) as pool:
            texts = {} if unread else dict(zip(wanted, pool.map(lambda url: (web.fetch(url) or ("",))[0], wanted)))

        def page_of(question: Dict[str, Any]) -> Optional[Tuple[str, str, str]]:
            first = question["pages"][0] if question["pages"] else None
            return (first["url"], first.get("title") or "", texts.get(first["url"], "")) if first else None

        def compared(question: Dict[str, Any], page: Optional[Tuple[str, str, str]]) -> Tuple[Dict[str, Any], float]:
            return compare(question, page, client_site(question, pages, common, page[1] if page else "") if pages else site, language, unread)

        with ThreadPoolExecutor(max_workers=4) as pool:
            done = list(pool.map(lambda question: compared(question, page_of(question)), lost))
        findings = [finding for finding, _ in done]
        # A question and page the research above compared already: its comparison, with the overview's own sentence
        already = {(finding["promptId"], (finding.get("page") or {}).get("url")): finding for finding in findings if finding.get("status") == "compared"}

        def google_finding(question: Dict[str, Any]) -> Tuple[Dict[str, Any], float]:
            page = page_of(question)
            same = already.get((question["prompt"]["id"], page[0] if page else None))
            if same is not None:
                return {**same, "engine": question["answer"]["engine"], "rival": {"name": question["name"], "tracked": question["tracked"]}, "sentence": sentence_about(question["answer"]["text"], question["name"])}, 0.0
            return compared(question, page)

        with ThreadPoolExecutor(max_workers=4) as pool:
            google_done = list(pool.map(google_finding, google_lost))
        cost = round(sum(usd for _, usd in done + google_done), 4)
        kept = {"at": now().isoformat(), "model": engines.settings.read_model, "cost": cost, "questions": len(report["prompts"]), "items": findings, "google": [finding for finding, _ in google_done]}
        with SessionLocal() as db:
            run = db.get(Run, run_id)
            if run is None:
                return None
            run.research = kept
            run.cost_usd = round((run.cost_usd or 0.0) + cost, 4)
            db.commit()
        print(f"research: project {project_id}, {len(findings)} questions, {sum(f['status'] == 'compared' for f in findings)} compared; Google's AI Overview {len(google_done)}, {sum(f['status'] == 'compared' for f, _ in google_done)} compared; ${cost:.4f}")
        return kept
    except Exception as error:  # a background step: it must not die silently, nor take the check with it
        print(f"research: project {project_id} failed: {error!r}")
        return None
