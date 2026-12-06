"""What a check collects stays true on its way to the report, the audit's second review of 6 Dec 2026
(`docs/seenova-report-audit.md`, kept on this computer): answers paid for are kept when reading them fails and read
again later, a free check's reading that fails once is asked again, a fact check that failed never reads as a clean
one, a Google search says where it was really asked from, a done action's before and after compare the same question on
the same assistant, and a question reworded between two checks isn't compared. Each test failed on the code before.
Nothing is asked and nothing is paid: the assistants, the reader and DataForSEO are stand-ins. Tests that add rows
remove them after, so the baseline stays as it was loaded."""

from __future__ import annotations

import dataclasses
import datetime
from typing import Any, Dict, List, Optional

from sqlalchemy import delete, func, select, update

from app import engines, fixes, metrics, places, projects, serp, slots, weekly
from app.db import Action, Answer, Citation, Mention, Run, Slot, WrongFact, now
from test_wave import BRAND_QUESTIONS, first_check, stand_in_ask, stand_in_model, stand_ins  # noqa: F401  (stand_ins: a fixture)

# The real `engines.ask`, which the stand-ins replace: a Google search goes through it to `serp`
ASK = engines.ask


def _remove_run(db: Any, run_id: Optional[str]) -> None:
    if not run_id:
        return
    db.rollback()
    answer_ids = list(db.scalars(select(Answer.id).where(Answer.run_id == run_id)))
    if answer_ids:
        db.execute(delete(Mention).where(Mention.answer_id.in_(answer_ids)))
        db.execute(delete(Citation).where(Citation.answer_id.in_(answer_ids)))
        db.execute(delete(Answer).where(Answer.id.in_(answer_ids)))
    db.execute(delete(Slot).where(Slot.run_id == run_id))
    db.execute(delete(Run).where(Run.id == run_id))
    db.commit()


# --- answers paid for, and the reading of them failing -------------------------------------------------------------


def test_answers_paid_for_are_kept_when_reading_them_fails(db: Any, project: Any, stand_ins: None, monkeypatch: Any) -> None:  # noqa: F811
    """The weekly check asked every question, closed each slot as completed and committed them, then read the answers;
    one reading that failed (the reading model, its stand-in and OpenAI all refusing) rolled the whole analysis back:
    the slots said completed, no answer was left (10 paid for, 0 kept), and what was paid for was lost. Now each answer
    is saved as it comes, the check ends "unread", and `reread` finishes it once the reader answers, asking nobody again."""
    asked: List[str] = []
    reader = {"up": False}

    def ask(engine: str, question: str, *place: str, language: Optional[str] = None) -> Dict[str, Any]:
        asked.append(question)
        return stand_in_ask(engine, question, *place, language=language)

    def read(instructions: str, content: str, name: str, schema: Any, seconds: int = 0) -> Any:
        if name == "answer_reading" and not reader["up"]:
            raise engines.EngineError("stand-in reader refused")
        return stand_in_model(instructions, content, name, schema)

    alerted: List[Any] = []
    followed: List[str] = []
    sent: List[str] = []
    monkeypatch.setattr(engines, "ask", ask)
    monkeypatch.setattr(engines, "read", read)
    monkeypatch.setattr(weekly, "settings", dataclasses.replace(weekly.settings, openai_key="stand-in", answer_engines=["chatgpt"]))
    monkeypatch.setattr(weekly.alerts, "weekly_failed", lambda *args: alerted.append(args))
    monkeypatch.setattr(weekly.fixes, "after_check", lambda project_id, run_id: followed.append(run_id))
    monkeypatch.setattr(weekly.delivery, "deliver", lambda project_id, run_id: sent.append(run_id) or "sent")
    monkeypatch.setattr(weekly.web, "read_site", lambda *args, **kwargs: [])
    run_id = weekly.check(project.id)
    try:
        db.expire_all()
        completed = [slot for slot in db.scalars(select(Slot).where(Slot.run_id == run_id, Slot.prompt_group == "discovery")) if slot.status == "completed"]
        saved = list(db.scalars(select(Answer).where(Answer.run_id == run_id)))
        assert completed, "the stand-ins answered"
        assert len(saved) == len(completed), f"{len(completed)} answers paid for, {len(saved)} kept"
        assert {slot.answer_id for slot in completed} == {row.id for row in saved}
        run = db.get(Run, run_id)
        assert (run.status, run.error) == ("failed", "unread") and alerted == [(project.id, "unread", run_id)]
        # No report from a check that wasn't read
        assert not followed and not sent

        # The reader answers again: the same answers read, no buyer question asked again, the check finished and sent
        reader["up"] = True
        buyers = {slot.question for slot in completed}
        before = len(asked)
        assert weekly.reread(run_id) == "done"
        db.expire_all()
        assert not [question for question in asked[before:] if question in buyers]
        assert len(list(db.scalars(select(Answer).where(Answer.run_id == run_id)))) == len(completed)
        assert followed == [run_id] and sent == [run_id]
        # A check that isn't waiting to be read again is left as it is
        assert weekly.reread(run_id) == "done"
    finally:
        _remove_run(db, run_id)


def test_a_check_that_broke_off_while_asking_is_not_read_again(db: Any, project: Any, stand_ins: None, monkeypatch: Any) -> None:  # noqa: F811
    """Only a check whose every answer came and was saved is read again: one that broke off while asking has questions
    nobody answered, so it stays failed."""
    save = weekly._save_answer
    saved: List[str] = []

    def save_some(db_: Any, run: Any, prompt: Any, sample: int, answer: Dict[str, Any]) -> Any:
        saved.append(prompt.id)
        if len(saved) == 7:
            raise RuntimeError("stand-in database refused")
        return save(db_, run, prompt, sample, answer)

    monkeypatch.setattr(weekly, "_save_answer", save_some)
    monkeypatch.setattr(weekly, "settings", dataclasses.replace(weekly.settings, openai_key="stand-in", answer_engines=["chatgpt"]))
    monkeypatch.setattr(weekly.alerts, "weekly_failed", lambda *args: None)
    run_id = weekly.check(project.id)
    try:
        db.expire_all()
        run = db.get(Run, run_id)
        assert (run.status, run.error) == ("failed", "internal")
        assert weekly.reread(run_id) == "failed"
    finally:
        _remove_run(db, run_id)


def test_a_check_that_broke_off_keeps_every_answer_and_resumes_asking_only_what_didnt_come(db: Any, project: Any, stand_ins: None, monkeypatch: Any) -> None:  # noqa: F811
    """The audit's backlog of 6 Dec 2026: the check committed its answers five at a time, so a save that failed (the
    seventh) took the sixth with it, paid for and gone (5 answers and 5 completed slots kept of 6), and a check that broke
    off could only be asked again whole. Now each answer is committed with its slot as it comes, and `resume` asks only
    the calls that didn't come, never one whose answer is saved, then reads them all and sends the report."""
    save = weekly._save_answer
    saved: List[str] = []
    asked: List[str] = []
    broken = {"on": True}

    def save_some(db_: Any, run: Any, prompt: Any, sample: int, answer: Dict[str, Any]) -> Any:
        saved.append(prompt.id)
        if broken["on"] and len(saved) == 7:
            raise RuntimeError("stand-in database refused")
        return save(db_, run, prompt, sample, answer)

    def ask(engine: str, question: str, *place: str, language: Optional[str] = None) -> Dict[str, Any]:
        asked.append(question)
        return stand_in_ask(engine, question, *place, language=language)

    followed: List[str] = []
    monkeypatch.setattr(engines, "ask", ask)
    monkeypatch.setattr(weekly, "_save_answer", save_some)
    monkeypatch.setattr(weekly, "settings", dataclasses.replace(weekly.settings, openai_key="stand-in", answer_engines=["chatgpt"]))
    monkeypatch.setattr(weekly.alerts, "weekly_failed", lambda *args: None)
    monkeypatch.setattr(weekly.fixes, "after_check", lambda project_id, run_id: followed.append(run_id))
    monkeypatch.setattr(weekly.delivery, "deliver", lambda project_id, run_id: "sent")
    monkeypatch.setattr(weekly.web, "read_site", lambda *args, **kwargs: [])
    run_id = weekly.check(project.id)
    try:
        db.expire_all()
        run = db.get(Run, run_id)
        rows = list(db.scalars(select(Answer).where(Answer.run_id == run_id)))
        completed = [slot for slot in db.scalars(select(Slot).where(Slot.run_id == run_id, Slot.prompt_group == "discovery")) if slot.status == "completed"]
        assert (run.status, run.error) == ("failed", "internal")
        assert len(rows) == len(completed) == 6, f"6 answers paid for, {len(rows)} kept"
        planned = db.scalar(select(func.count()).select_from(Slot).where(Slot.run_id == run_id, Slot.prompt_group == "discovery"))

        broken["on"] = False
        # Left "running" with a call that moved a minute ago, a check is still asking: never resumed under it
        run = db.get(Run, run_id)
        run.status, run.error = "running", None
        db.commit()
        assert weekly.resume(run_id) == "running"
        # Its process stopped half an hour ago and more (its calls and its own mark that old): resumed like one that broke off
        db.execute(update(Slot).where(Slot.run_id == run_id).values(created_at=now() - datetime.timedelta(hours=1), finished_at=None))
        db.execute(update(Run).where(Run.id == run_id).values(moved_at=now() - datetime.timedelta(hours=1)))
        db.commit()
        buyers_before = len(asked)
        assert weekly.resume(run_id) == "done"
        db.expire_all()
        again = [question for question in asked[buyers_before:] if question in {slot.question for slot in db.scalars(select(Slot).where(Slot.run_id == run_id, Slot.prompt_group == "discovery"))}]
        assert len(again) == planned - 6, "only the calls that didn't come are asked"
        rows = list(db.scalars(select(Answer).where(Answer.run_id == run_id)))
        assert len(rows) == planned and len({(row.prompt_id, row.engine, row.sample) for row in rows}) == planned
        assert {slot.status for slot in db.scalars(select(Slot).where(Slot.run_id == run_id, Slot.prompt_group == "discovery"))} == {"completed"}
        assert db.get(Run, run_id).answered == planned
        assert followed == [run_id]
        # A check that isn't waiting to be resumed is left as it is
        assert weekly.resume(run_id) == "done"
    finally:
        _remove_run(db, run_id)


def test_a_free_checks_reading_that_fails_once_is_asked_again(db: Any, stand_ins: None, monkeypatch: Any) -> None:  # noqa: F811
    """The free check read its answers once each: one reading that failed ended the visitor's whole check."""
    refused = set()

    def read(instructions: str, content: str, name: str, schema: Any, seconds: int = 0) -> Any:
        if name == "answer_reading" and content not in refused:
            refused.add(content)
            raise engines.EngineError("stand-in reader refused once")
        return stand_in_model(instructions, content, name, schema)

    monkeypatch.setattr(engines, "read", read)
    first_run_id = "stand-in-first-run-read-again"
    try:
        snapshot, raw, cost = first_check(first_run_id)
        assert refused and snapshot["scores"]
    finally:
        db.execute(delete(Slot).where(Slot.first_run_id == first_run_id))
        db.commit()


# --- the client's facts ------------------------------------------------------------------------------------------------


def test_a_fact_check_that_failed_is_not_a_clean_check(db: Any, project: Any, run_id: str, monkeypatch: Any) -> None:
    """With an answer naming the client and a fact the owner confirmed, the reader failing recorded no wrong fact and
    `facts_checked` True: the report said "No wrong facts found", and a wrong fact found before left the report as if
    corrected, since it shows those seen in the latest check."""
    reader = {"up": False}

    def read(instructions: str, content: str, name: str, schema: Any, seconds: int = 0) -> Any:
        if not reader["up"]:
            raise engines.EngineError("stand-in reader refused")
        return {"wrong": []}, 0.0

    monkeypatch.setattr(engines, "read", read)
    monkeypatch.setattr(engines.time, "sleep", lambda seconds: None)
    prompt = next(prompt for prompt in projects.prompts_of(db, project.id) if prompt.archived_at is None)
    plan, facts = project.plan, project.facts
    project.plan, project.facts = "business", ["Open every day from 9:00 to 18:00"]
    # A wrong fact the check before found on the question
    earlier = WrongFact(project_id=project.id, claim="Open around the clock", correct="Open every day from 9:00 to 18:00", prompt_id=prompt.id, first_run_id=run_id, last_run_id=run_id)
    run = Run(project_id=project.id, kind="weekly", status="running", method={}, sources={})
    db.add_all([earlier, run])
    db.flush()
    answers = [{"prompt": prompt, "text": "The client is open around the clock.", "names_client": True}]
    try:
        fixes.check_facts(db, project, run, answers)
        assert (run.facts_checked, run.facts_unchecked) == (False, 1), "a check whose every reading failed reads as clean"
        # Not checked again is not corrected: it stays listed with this check
        assert earlier.last_run_id == run.id
        # The brand answers compared with the website don't make it a clean check
        latest = db.get(Run, run_id)
        latest.facts_checked = False
        fixes.brand_facts(db, project)
        assert latest.facts_checked is False

        # Checked with the reader back: a clean check, and what the check before found isn't carried
        reader["up"] = True
        earlier.last_run_id = run_id
        again = Run(project_id=project.id, kind="weekly", status="running", method={}, sources={})
        db.add(again)
        db.flush()
        fixes.check_facts(db, project, again, answers)
        assert (again.facts_checked, again.facts_unchecked) == (True, 0) and earlier.last_run_id == run_id
    finally:
        project.plan, project.facts = plan, facts
        db.rollback()


# --- where a Google search was asked from -----------------------------------------------------------------------------

UZBEKISTAN, TASHKENT = 2860, 1028523
PLACES = [
    {"location_code": UZBEKISTAN, "location_name": "Uzbekistan", "location_type": "Country"},
    {"location_code": TASHKENT, "location_name": "Tashkent,Uzbekistan", "location_type": "City"},
]


def test_a_city_written_in_russian_or_uzbek_is_found_in_google_s_places(monkeypatch: Any) -> None:
    """A project keeps its city as its website writes it ("Ташкент"); the first check tells Google's searches the city in
    English and finds it, the weekly checks told them the project's own and didn't, so they were asked from the whole
    country while the slot log said Ташкент."""
    monkeypatch.setitem(serp._places, "uz", PLACES)
    assert serp.location_code("UZ", "Tashkent") == TASHKENT
    assert serp.location_code("UZ", "Ташкент") == TASHKENT
    assert serp.location_code("UZ", "Toshkent") == TASHKENT
    assert places.place("UZ", "Ташкент")[1] == "Tashkent"
    assert serp.place_of("UZ", "Chirchiq") == {"code": UZBEKISTAN, "country": "UZ", "city": None}


def test_a_search_asked_from_the_country_is_logged_so(db: Any, project: Any, stand_ins: None, monkeypatch: Any) -> None:  # noqa: F811
    """A city not in DataForSEO's list: the search is made from the country, and the slot log said the city. One of ours
    in another spelling is searched from it, and logged in English."""
    from test_serp import OVERVIEW, reply

    searched: List[Dict[str, Any]] = []

    def call(path: str, body: Optional[List[Dict[str, Any]]] = None, timeout: int = 0) -> Dict[str, Any]:
        searched.extend(body or [])
        return reply([OVERVIEW])

    monkeypatch.setitem(serp._places, "uz", PLACES)
    monkeypatch.setattr(serp, "settings", dataclasses.replace(serp.settings, dataforseo_login="stand-in", dataforseo_password="stand-in"))
    monkeypatch.setattr(serp, "_call", call)
    monkeypatch.setattr(serp, "_landing", lambda url: url)
    # The real route to Google's search, DataForSEO's reply a stand-in
    monkeypatch.setattr(engines, "ask", ASK)
    unlisted, russian = [prompt for prompt in projects.prompts_of(db, project.id) if prompt.archived_at is None][:2]
    locations = unlisted.location, russian.location
    unlisted.location, russian.location = "Chirchiq", "Ташкент"
    run = Run(project_id=project.id, kind="weekly", status="running", method={}, sources={})
    db.add(run)
    db.commit()
    try:
        weekly._collect(db, project, projects.brands_of(db, project.id), run, [(unlisted, "google_aio", 1), (russian, "google_aio", 1)], slots.SlotLog(run_id=run.id, db=db), light=True)
        db.commit()
        found = {slot.prompt_id: slot for slot in db.scalars(select(Slot).where(Slot.run_id == run.id))}
        assert sorted(body["location_code"] for body in searched) == sorted([UZBEKISTAN, TASHKENT])
        assert all(slot.status == "completed" for slot in found.values())
        assert (found[unlisted.id].location["country"], found[unlisted.id].location["city"]) == ("UZ", None), f"searched from Uzbekistan, logged as {found[unlisted.id].location['city']}"
        assert found[russian.id].location["city"] == "Tashkent"
    finally:
        unlisted.location, russian.location = locations
        db.commit()
        _remove_run(db, run.id)


# --- a done action's before and after ---------------------------------------------------------------------------------


def test_a_done_actions_proof_compares_the_same_question_on_the_same_assistant(db: Any, project: Any, run_id: str) -> None:
    """An action on questions A and B: the check before answered A on ChatGPT and not B, the check after B and not A. The
    assistants match, the questions don't, and the proof read "0 of 1 → 1 of 1" over two answers to different questions."""
    client = next(brand for brand in projects.brands_of(db, project.id) if brand.own)
    first = db.get(Run, run_id)
    on_chatgpt = {answer.prompt_id for answer in db.scalars(select(Answer).where(Answer.run_id == run_id, Answer.engine == "chatgpt"))}
    asked = [prompt.id for prompt in projects.prompts_of(db, project.id) if prompt.archived_at is None]
    a = next(prompt_id for prompt_id in asked if prompt_id in on_chatgpt)
    b = next(prompt_id for prompt_id in asked if prompt_id not in on_chatgpt)
    action = Action(project_id=project.id, key="test:proof-questions", kind="content", details={}, impact="medium", prompt_ids=[a, b], status="done", done_at=first.collected_at + datetime.timedelta(days=1))
    later = Run(project_id=project.id, kind="weekly", status="done", collected_at=first.collected_at + datetime.timedelta(days=7), method={}, sources={})
    db.add_all([action, later])
    db.flush()

    def answer(prompt_id: str, names_client: bool) -> None:
        row = Answer(run_id=later.id, prompt_id=prompt_id, engine="chatgpt", sample=1, model="stand-in", text="Stand-in answer.", searches=[])
        db.add(row)
        db.flush()
        if names_client:
            db.add(Mention(answer_id=row.id, brand_id=client.id, name=client.name, position=1, tone="positive", recommended=True))
            db.flush()

    try:
        answer(b, True)
        assert fixes._proof(db, project, action, [first, later], client) is None
        # Asked A on ChatGPT too: A's answers alone are compared, B's left out
        answer(a, False)
        found = fixes._proof(db, project, action, [first, later], client)
        assert found is not None and found["counts"] == {"before": [0, 1], "after": [0, 1]}
        # A asked in other words in the check after: not the same question, nothing to compare
        slots.SlotLog(run_id=later.id, db=db).plan([{"prompt_id": a, "question": "A question reworded after the action", "language": "ru", "prompt_group": "discovery", "engine": "chatgpt", "status": "completed"}])
        assert fixes._proof(db, project, action, [first, later], client) is None
    finally:
        db.rollback()


# --- a question reworded between two checks ---------------------------------------------------------------------------


def _answer(key: str, prompt: str, named: bool) -> Dict[str, Any]:
    mentions = [{"brand_id": "acme", "name": "Acme", "tracked": True, "position": 1, "tone": "neutral", "recommended": False}] if named else []
    return {"id": key, "prompt_id": prompt, "engine": "gemini", "lang": "ru", "text": "x", "mentions": mentions, "citations": []}


def _check(answers: List[Dict[str, Any]], words: Dict[str, str], when: str) -> Dict[str, Any]:
    brand = {"id": "acme", "name": "Acme", "aliases": [], "domains": ["acme.uz"], "own": True}
    return {
        "project": {"brand": brand, "competitors": []},
        "prompts": [{"id": key, "text": text, "lang": "ru", "group": "discovery", "topic": "prices"} for key, text in words.items()],
        "answers": answers,
        "domains": [],
        "branded": [],
        "wave": {"id": f"run-{when}", "collected_at": when, "settings_hash": "same"},
    }


def test_a_question_reworded_between_two_checks_is_not_compared() -> None:
    """Matched on the question's id and the assistant, a question asked in other words was compared as the same one."""
    before = _check([_answer("b1", "p1", False), _answer("b2", "p2", False)], {"p1": "Best course in Tashkent?", "p2": "Cheapest course?"}, "2026-11-28")
    now = _check([_answer("n1", "p1", True), _answer("n2", "p2", False)], {"p1": "Which online course should I take?", "p2": "Cheapest course?"}, "2026-12-05")
    found = metrics.change(now, before)
    assert found is not None and found["shared"]["questions"] == 1 and found["shared"]["answers"] == 1
    assert metrics.shared_pairs(now, before) == {("p2", "gemini")}
