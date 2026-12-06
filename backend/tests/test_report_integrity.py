"""What a report says stays true after the check, the audit of 6 Dec 2026 (`docs/seenova-report-audit.md`, kept on
this computer): a check's report keeps the questions it asked when one is archived or reworded later, a done action's
before and after count the same assistants' answers on both sides, and a cited site whose pages weren't read is said
to be not read, never "not there". Tests that add rows remove them after, so the baseline stays as it was loaded."""

from __future__ import annotations

import datetime
from collections import Counter
from typing import Any, Dict, Optional, Tuple

import pytest
from sqlalchemy import delete, select

from app import fixes, projects, slots, wave, weekly
from app.db import Action, Answer, Brand, Citation, Mention, Project, Prompt, Run, Slot, now
from test_wave import stand_ins  # noqa: F401  (the stand-in assistants, a fixture)

# --- a question archived or reworded after the check that asked it ---------------------------------------------


def _asked_twice(db: Any, run_id: str) -> Prompt:
    """A buyer question of the baseline's check answered by two assistants."""
    counted = Counter(answer.prompt_id for answer in db.scalars(select(Answer).where(Answer.run_id == run_id)))
    return db.get(Prompt, next(prompt_id for prompt_id, count in sorted(counted.items()) if count == 2))


def _answers(report: Dict[str, Any]) -> int:
    return sum(len(result["answers"]) for result in report["prompts"])


def test_an_archived_question_stays_in_the_report_of_the_check_that_asked_it(db: Any, project: Any, run_id: str) -> None:
    """Archived after the check, a question left the report's lists (15 answers became 13) while the data object kept
    all 15, so one page counted both. A check's report holds every question the check asked; the app's pages leave an
    archived one out, as before."""
    counted = wave.payload(db, project, run_id)["metrics"]["visibility"]["answers"]
    prompt = _asked_twice(db, run_id)
    prompt.archived_at = now()
    db.flush()
    try:
        assert wave.payload(db, project, run_id)["metrics"]["visibility"]["answers"] == counted
        asked = projects.report(db, project, run_id=run_id)
        assert _answers(asked) == counted and asked["history"][-1]["answers"] == counted
        assert _answers(projects.report(db, project, asked=True)) == counted
        assert prompt.id not in {result["prompt"]["id"] for result in projects.report(db, project)["prompts"]}
    finally:
        db.rollback()


def test_a_reworded_question_keeps_its_answers_and_the_words_it_was_asked_in(db: Any, project: Any, run_id: str) -> None:
    """The baseline's check predates the slot log: its slots are rebuilt from its first run, whose questions were matched
    to the project's by their words, so a question reworded later lost its answers (15 became 13) and showed words its
    answers never answered."""
    before = wave.payload(db, project, run_id)
    prompt = _asked_twice(db, run_id)
    words = prompt.text
    prompt.text = "A question reworded after the check"
    db.flush()
    try:
        after = wave.payload(db, project, run_id)
        assert after["metrics"]["visibility"] == before["metrics"]["visibility"]
        assert after["metrics"]["scope"] == before["metrics"]["scope"]
        assert next(found for found in after["wave"]["prompts"] if found["id"] == prompt.id)["text"] == words
    finally:
        db.rollback()


def test_a_logged_check_shows_the_words_it_asked(db: Any, project: Any, stand_ins: None) -> None:  # noqa: F811
    """A check since the slot log (21 Nov 2026) wrote down the words it asked: its data object and its report show
    those, not the question as reworded since."""
    prompts = [prompt for prompt in projects.prompts_of(db, project.id) if prompt.archived_at is None][:2]
    brands = projects.brands_of(db, project.id)
    run = Run(project_id=project.id, kind="weekly", status="running", method={"engine": "ChatGPT + Gemini", "model": "", "webSearch": True, "samples": 1}, sources={})
    db.add(run)
    db.commit()
    words = prompts[0].text
    try:
        weekly._collect(db, project, brands, run, weekly.jobs_of(prompts, ["chatgpt", "gemini"], 1), slots.SlotLog(run_id=run.id, db=db))
        run.status, run.collected_at = "done", now()
        prompts[0].text = "A question reworded after the check"
        db.commit()
        built = wave.payload(db, project, run.id)
        assert next(found for found in built["wave"]["prompts"] if found["id"] == prompts[0].id)["text"] == words
        report = projects.report(db, project, run_id=run.id)
        assert next(result for result in report["prompts"] if result["prompt"]["id"] == prompts[0].id)["prompt"]["text"] == words
    finally:
        prompts[0].text = words
        answer_ids = list(db.scalars(select(Answer.id).where(Answer.run_id == run.id)))
        if answer_ids:
            db.execute(delete(Mention).where(Mention.answer_id.in_(answer_ids)))
            db.execute(delete(Citation).where(Citation.answer_id.in_(answer_ids)))
            db.execute(delete(Answer).where(Answer.id.in_(answer_ids)))
        db.execute(delete(Slot).where(Slot.run_id == run.id))
        db.execute(delete(Run).where(Run.id == run.id))
        db.commit()


# --- a done action's before and after ----------------------------------------------------------------------------


def test_a_done_actions_proof_counts_the_same_assistants_on_both_sides(db: Any, project: Any, run_id: str) -> None:
    """A done action showed the client's share on its questions before and after over whatever answered: a later check
    that didn't ask them read as a fall to 0% (0 of 0), and one asked on another assistant compared other answers."""
    client = next(brand for brand in projects.brands_of(db, project.id) if brand.own)
    prompt = _asked_twice(db, run_id)
    first = db.get(Run, run_id)
    action = Action(project_id=project.id, key="test:proof", kind="content", details={}, impact="medium", prompt_ids=[prompt.id], status="done", done_at=first.collected_at + datetime.timedelta(days=1))
    later = Run(project_id=project.id, kind="weekly", status="done", collected_at=first.collected_at + datetime.timedelta(days=7), method={}, sources={})
    db.add_all([action, later])
    db.flush()
    runs = [first, later]

    def answer(engine: str, names_client: bool) -> None:
        row = Answer(run_id=later.id, prompt_id=prompt.id, engine=engine, sample=1, model="stand-in", text="Stand-in answer.", searches=[])
        db.add(row)
        db.flush()
        if names_client:
            db.add(Mention(answer_id=row.id, brand_id=client.id, name=client.name, position=1, tone="positive", recommended=True))
            db.flush()

    try:
        # The later check didn't ask the question
        assert fixes._proof(db, project, action, runs, client) is None
        # Asked on Google's AI Mode alone, an assistant the check before didn't ask it on
        answer("google_ai_mode", True)
        assert fixes._proof(db, project, action, runs, client) is None
        # Asked on Gemini too, naming the client: Gemini's answers on both sides, AI Mode's left out
        answer("gemini", True)
        found: Optional[Dict[str, Any]] = fixes._proof(db, project, action, runs, client)
        gemini = [row.id for row in db.scalars(select(Answer).where(Answer.run_id == run_id, Answer.prompt_id == prompt.id, Answer.engine == "gemini"))]
        named = len(set(db.scalars(select(Mention.answer_id).where(Mention.answer_id.in_(gemini), Mention.brand_id == client.id))))
        assert found is not None and found["counts"] == {"before": [named, len(gemini)], "after": [1, 1]}
    finally:
        db.rollback()


# --- the cited pages read ------------------------------------------------------------------------------------------

LONG = " ".join(["Courses and centres in Tashkent compared, with prices and reviews."] * 20)
PAGES: Dict[str, Optional[Tuple[str, list, str]]] = {
    # Read: long, one naming a competitor and not the client
    "https://kun.uz/news/1": (f"{LONG} Other Co is one of them.", [], "https://kun.uz/news/1"),
    "https://kun.uz/news/2": (LONG, [], "https://kun.uz/news/2"),
    # Not read: the site didn't answer
    "https://olx.uz/list/1": None,
    "https://olx.uz/list/2": None,
    # Not read: a login screen and the site's footer, as Instagram shows a post to a reader that isn't logged in
    "https://www.instagram.com/reel/1/": (" ".join(["Log in Sign up Meta About Blog Jobs Help API Privacy Terms"] * 8), [], "https://www.instagram.com/reel/1/"),
    # Not read: next to nothing without JavaScript
    "https://www.facebook.com/answers/1/": ("Facebook", [], "https://www.facebook.com/answers/1/"),
}


@pytest.fixture()
def cited(db: Any, baseline: Dict[str, Any], monkeypatch: Any) -> Any:
    """A made-up project whose check cites four sites a business can be listed on, one page each, and pages as above."""
    import empty_check

    project_id = empty_check.make(db, baseline["tables"]["projects"][0]["user_id"], cites=list(PAGES))
    monkeypatch.setattr(fixes.web, "fetch", lambda url, timeout=20: PAGES[url])
    yield project_id
    empty_check.remove(db, project_id)


def _sites(db: Any, project_id: str) -> Dict[str, Dict[str, Any]]:
    db.expire_all()
    return {source["domain"]: source for source in projects.report(db, db.get(Project, project_id))["topSources"]}


def test_a_site_whose_cited_pages_werent_read_is_not_checked(db: Any, cited: str) -> None:
    """A cited site's pages are read, 15 at most a check: a site past them, one that didn't answer and one that showed
    next to nothing (a login screen) read "No" under "On its cited pages?", and its action said "The pages it cited
    there don't name you"."""
    run_id = db.scalar(select(Run.id).where(Run.project_id == cited))
    fixes.read_pages(cited, run_id)
    sites = _sites(db, cited)
    assert {domain: (site["checked"], site["brandListed"]) for domain, site in sites.items()} == {
        "kun.uz": (True, False),
        "olx.uz": (False, False),
        "instagram.com": (False, False),
        "facebook.com": (False, False),
    }
    # The competitor on the page read stays found; nothing is found on a page not read
    rival = db.scalar(select(Brand.id).where(Brand.project_id == cited, Brand.own.is_(False)))
    assert [page["mentions"] for page in sites["kun.uz"]["pages"]] == [[rival], []]
    assert all(page["mentions"] is None for domain in ("olx.uz", "instagram.com", "facebook.com") for page in sites[domain]["pages"])
    # The data object and its metrics say the same, and the plan's listings carry it
    project = db.get(Project, cited)
    rows = {row["domain"]: row for row in wave.payload(db, project, run_id)["metrics"]["sources"]["rows"]}
    assert {domain: row["checked"] for domain, row in rows.items()} == {"kun.uz": True, "olx.uz": False, "instagram.com": False, "facebook.com": False}
    listings = {item["details"]["domain"]: item["details"]["checked"] for item in fixes.suggested(db, project, projects.report(db, project)) if item["kind"] == "listing"}
    assert listings == {"kun.uz": True, "olx.uz": False, "instagram.com": False, "facebook.com": False}


def test_reading_again_puts_a_page_read_by_the_old_rule_right(db: Any, cited: str) -> None:
    """A check read before 6 Dec 2026 kept a login screen as a page read that doesn't name the client: read again
    (`python -m app.admin recheck`), it is a page not read."""
    run = db.scalar(select(Run).where(Run.project_id == cited))
    run.sources = {"facebook.com": {"brandListed": False, "pages": {"https://www.facebook.com/answers/1/": []}}}
    db.commit()
    assert _sites(db, cited)["facebook.com"]["checked"] is True
    fixes.read_pages(cited, run.id, again=True)
    assert _sites(db, cited)["facebook.com"]["checked"] is False


def test_every_cited_site_gets_a_page_read_before_any_gets_two(db: Any, baseline: Dict[str, Any], monkeypatch: Any) -> None:
    """The pages read are capped: the first page of every site comes before the second of any, so the cap leaves out
    second pages, not sites (both of kun.uz's pages were read before any of the next site's)."""
    import empty_check

    project_id = empty_check.make(db, baseline["tables"]["projects"][0]["user_id"], cites=["https://kun.uz/news/1", "https://kun.uz/news/2", "https://olx.uz/list/1", "https://olx.uz/list/2"])
    monkeypatch.setattr(fixes, "PAGES_TO_READ", 2)
    asked: list = []
    monkeypatch.setattr(fixes.web, "fetch", lambda url, timeout=20: asked.append(url) or PAGES[url])
    try:
        fixes.read_pages(project_id, db.scalar(select(Run.id).where(Run.project_id == project_id)))
        assert sorted(asked) == ["https://kun.uz/news/1", "https://olx.uz/list/1"]
    finally:
        empty_check.remove(db, project_id)
