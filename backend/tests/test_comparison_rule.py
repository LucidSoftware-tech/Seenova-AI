"""One rule for comparing two checks, the audit's backlog of 6 Dec 2026 (`docs/seenova-report-audit.md`, kept on this
computer): "what changed", the digest, a done action's before and after and the daily rerun compare a question only on
the same assistant, asked in the same words from the same place, each question counted once however many answers it got.
Reproduced on the code before: one question always naming the client and one never, answered 1 and 3 times, then 3 and
1, read as 1 of 4 → 3 of 4, a 50-point rise told as material, though neither question's answer changed; two questions
swapping Tashkent and Samarkand were compared as "asked alike"; a rerun answered by another assistant than the check
read "0 of 1 → 1 of 1". Tests that add rows roll them back."""

from __future__ import annotations

import datetime
from typing import Any, Dict, List, Optional

from sqlalchemy import select

from app import digest, fixes, metrics, projects, rerun, wave
from app.db import Action, Answer, Mention, Run, Slot

TASHKENT = {"country": "UZ", "city": "Tashkent", "timezone": "Asia/Tashkent", "set": True, "how": "user_location"}
SAMARKAND = {"country": "UZ", "city": "Samarkand", "timezone": "Asia/Tashkent", "set": True, "how": "user_location"}


def _answer(key: str, prompt: str, named: bool, slot: Optional[str] = None, engine: str = "chatgpt") -> Dict[str, Any]:
    mentions = [{"brand_id": "acme", "name": "Acme", "tracked": True, "position": 1, "tone": "neutral", "recommended": False}] if named else []
    return {"id": key, "prompt_id": prompt, "slot_id": slot, "engine": engine, "lang": "ru", "text": "x", "mentions": mentions, "citations": []}


def _check(answers: List[Dict[str, Any]], when: str, slots: Optional[Dict[str, Dict[str, Any]]] = None, settings: str = "same") -> Dict[str, Any]:
    brand = {"id": "acme", "name": "Acme", "aliases": [], "domains": ["acme.uz"], "own": True}
    return {
        "project": {"brand": brand, "competitors": []},
        "prompts": [{"id": key, "text": f"Question {key}?", "lang": "ru", "group": "discovery", "topic": "prices"} for key in ("A", "B")],
        "answers": answers,
        "slots": [{"id": key, "location": location} for key, location in (slots or {}).items()],
        "domains": [],
        "branded": [],
        "wave": {"id": f"run-{when}", "collected_at": when, "settings_hash": settings},
    }


def _repeat_mix() -> Any:
    """A always names the client and B never: answered once and three times, then three times and once."""
    before = _check([_answer("b1", "A", True), _answer("b2", "B", False), _answer("b3", "B", False), _answer("b4", "B", False)], "2026-11-28")
    now = _check([_answer("n1", "A", True), _answer("n2", "A", True), _answer("n3", "A", True), _answer("n4", "B", False)], "2026-12-05")
    return now, before


def test_repeat_answers_alone_never_move_a_share() -> None:
    now, before = _repeat_mix()
    found = metrics.change(now, before)
    own = next(row for row in found["brands"] if row["own"])
    # What came is shown as it came; the move is each question's, and neither question changed
    assert (own["before"], found["shared"]["answers_before"], own["now"], found["shared"]["answers"]) == (1, 4, 3, 4)
    assert (own["share_before"], own["share"], own["points"], own["material"]) == (50, 50, 0, False)
    assert found["shared"]["even"] is False and found["shared"]["pairs"] == 2


def test_one_answer_a_question_reads_as_before() -> None:
    """Every weekly check asks each question once on each assistant: the counts and the move are what they were."""
    before = _check([_answer("b1", "A", False), _answer("b2", "B", False)], "2026-11-28")
    now = _check([_answer("n1", "A", True), _answer("n2", "B", True)], "2026-12-05")
    own = next(row for row in metrics.change(now, before)["brands"] if row["own"])
    assert (own["before"], own["now"], own["points"], own["material"]) == (0, 2, 100, True)


def test_a_question_asked_from_another_city_is_not_compared() -> None:
    before = _check([_answer("b1", "A", False, "s1"), _answer("b2", "B", False, "s2")], "2026-11-28", {"s1": TASHKENT, "s2": SAMARKAND})
    now = _check([_answer("n1", "A", True, "t1"), _answer("n2", "B", True, "t2")], "2026-12-05", {"t1": SAMARKAND, "t2": TASHKENT})
    found = metrics.change(now, before)
    assert found["shared"]["questions"] == 0 and found["shared"]["left_out"] == 2 and found["brands"][0]["points"] is None
    # The whole country is another place than its city: a Google search DataForSEO made from Uzbekistan
    assert metrics.place_key({**TASHKENT, "city": None}) != metrics.place_key(TASHKENT)
    # And the check's settings, question by question, are not "asked alike"
    slot = {"group": "discovery", "lang": "ru", "engine": "chatgpt", "model": "m", "surface": "s", "run_index": 1, "status": "completed", "reason": None, "attempts": 1, "answer_id": None, "searched": True, "cost_usd": None, "reconstructed": False}
    then_hash = wave._settings_hash([wave.SlotRecord(id="s1", prompt_id="A", location=wave.Location(**TASHKENT), **slot), wave.SlotRecord(id="s2", prompt_id="B", location=wave.Location(**SAMARKAND), **slot)])
    now_hash = wave._settings_hash([wave.SlotRecord(id="t1", prompt_id="A", location=wave.Location(**SAMARKAND), **slot), wave.SlotRecord(id="t2", prompt_id="B", location=wave.Location(**TASHKENT), **slot)])
    assert then_hash != now_hash


def test_the_digest_tells_the_change_the_report_tells() -> None:
    now, before = _repeat_mix()

    def computed(built: Dict[str, Any]) -> Dict[str, Any]:
        named = sum(1 for answer in built["answers"] if answer["mentions"])
        return {"scope": {"engines": [{"engine": "chatgpt"}]}, "visibility": {"named": named, "answers": len(built["answers"])}, "brands": {"rows": [{"id": "acme", "name": "Acme", "named": named}], "rivals_top": {"named": {"value": 0, "ids": []}}}}

    lines = digest.render(now, computed(now), "en", "https://example.test/r", {"wave": before, "metrics": computed(before)}, None).splitlines()
    assert lines[3] == "Biggest change: no material change on the same questions"


def test_a_done_actions_proof_counts_each_question_once(db: Any, project: Any, run_id: str) -> None:
    """The action's two questions answered as before, only more often one way: its proof reads no change."""
    client = next(brand for brand in projects.brands_of(db, project.id) if brand.own)
    first = db.get(Run, run_id)
    asked = [prompt.id for prompt in projects.prompts_of(db, project.id) if prompt.archived_at is None]
    a, b = asked[0], asked[1]
    before = Run(project_id=project.id, kind="weekly", status="done", collected_at=first.collected_at + datetime.timedelta(days=1), method={}, sources={})
    after = Run(project_id=project.id, kind="weekly", status="done", collected_at=first.collected_at + datetime.timedelta(days=8), method={}, sources={})
    action = Action(project_id=project.id, key="test:proof-repeats", kind="content", details={}, impact="medium", prompt_ids=[a, b], status="done", done_at=first.collected_at + datetime.timedelta(days=2))
    db.add_all([before, after, action])
    db.flush()

    def answers(run: Run, prompt_id: str, count: int, names_client: bool) -> None:
        for sample in range(1, count + 1):
            row = Answer(run_id=run.id, prompt_id=prompt_id, engine="chatgpt", sample=sample, model="stand-in", text="Stand-in answer.", searches=[])
            db.add(row)
            db.flush()
            if names_client:
                db.add(Mention(answer_id=row.id, brand_id=client.id, name=client.name, position=1, tone="neutral", recommended=False))

    try:
        answers(before, a, 1, True)
        answers(before, b, 3, False)
        answers(after, a, 3, True)
        answers(after, b, 1, False)
        db.flush()
        found = fixes._proof(db, project, action, [before, after], client)
        assert found is not None and found["counts"] == {"before": [1, 4], "after": [3, 4]}
        assert found["before"] == found["after"] == 0.5 and found["even"] is False
    finally:
        db.rollback()


def test_a_rerun_is_compared_on_the_assistants_both_asked(db: Any, project: Any, run_id: str) -> None:
    """The check answered a question on Gemini alone; the rerun answered it on ChatGPT: nothing to compare it on."""
    client = next(brand for brand in projects.brands_of(db, project.id) if brand.own)
    full = db.get(Run, run_id)
    on_chatgpt = {answer.prompt_id for answer in db.scalars(select(Answer).where(Answer.run_id == run_id, Answer.engine == "chatgpt"))}
    on_gemini = {answer.prompt_id for answer in db.scalars(select(Answer).where(Answer.run_id == run_id, Answer.engine == "gemini"))}
    only_gemini = next(prompt.id for prompt in projects.prompts_of(db, project.id) if prompt.id in on_gemini and prompt.id not in on_chatgpt)
    again = Run(project_id=project.id, kind=rerun.KIND, status=rerun.DONE, collected_at=full.collected_at + datetime.timedelta(days=1), method={"promptIds": [only_gemini]}, sources={}, answered=1, total=1)
    db.add(again)
    db.flush()
    row = Answer(run_id=again.id, prompt_id=only_gemini, engine="chatgpt", sample=1, model="stand-in", text="Stand-in answer.", searches=[])
    db.add(row)
    db.flush()
    db.add(Mention(answer_id=row.id, brand_id=client.id, name=client.name, position=1, tone="neutral", recommended=False))
    db.flush()
    try:
        question = rerun.latest(db, project, None)["rerun"]["questions"][0]
        assert (question["compared"], question["why"], question["before"]) == (False, "engines", None)
        assert question["now"] == {"answers": 1, "named": 1}
        # Asked on Gemini too: compared there alone, the rerun's answer beside the check's
        db.add(Answer(run_id=again.id, prompt_id=only_gemini, engine="gemini", sample=1, model="stand-in", text="Stand-in answer.", searches=[]))
        db.flush()
        question = rerun.latest(db, project, None)["rerun"]["questions"][0]
        assert question["compared"] is True and question["now"] == {"answers": 1, "named": 0} and question["before"]["answers"] == 1
        assert db.scalar(select(Slot.id).where(Slot.run_id == again.id)) is None
    finally:
        db.rollback()
