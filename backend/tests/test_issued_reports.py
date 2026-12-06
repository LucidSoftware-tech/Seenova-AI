"""A check's report as it was issued, the audit's last finding (6 Dec 2026, `docs/seenova-report-audit.md`, kept on this
computer): once a check's plan is made its report is kept as it stands (`fixes.issue`), and what changes after it (a
competitor removed, added or renamed, a question moved to another topic, a wrong fact found again, an action done,
added or dropped) leaves that report as it was, while the app's pages show the project as it is now. Reproduced on the
code before on the baseline: its check's report lost a competitor removed after it (6 brands, then 5, its data object
too), counted one added after it (named in 8 of its 15 answers), showed a topic made after it, and dropped a wrong fact
found again a week later; its plan was always today's. Tests that change rows roll them back, or put them back."""

from __future__ import annotations

import datetime
from typing import Any, Dict, List

from sqlalchemy import select

from app import admin, domains, fixes, projects, research, translate, wave, website
from app.db import Action, Prompt, Run, SessionLocal, WrongFact, now


def _scores(report: Dict[str, Any]) -> List[Any]:
    return sorted((score["brandId"], score["visibility"], score["shareOfVoice"]) for score in report["scores"])


def _names(report: Dict[str, Any]) -> List[str]:
    return [competitor["name"] for competitor in report["project"]["competitors"]]


def test_a_checks_report_keeps_the_competitors_it_was_issued_with(db: Any, project: Any, run_id: str, monkeypatch: Any) -> None:
    """Removed, added (a name its answers hold, which the pages count at once) or renamed after the check: its report and
    its data object count what they counted; the pages count the project as it is now."""
    monkeypatch.setitem(projects.PLAN_LIMITS[project.plan], "competitors", 10)
    run = db.get(Run, run_id)
    try:
        fixes.issue(db, project, run)
        db.flush()
        issued = projects.report(db, project, run_id=run_id)
        counted = wave.payload(db, project, run_id)["metrics"]
        rivals = [brand for brand in projects.brands_of(db, project.id) if not brand.own]
        added = issued["untrackedBrands"][0]["name"]
        projects.remove_competitor(db, project, rivals[0].id)
        projects.add_competitor(db, project, {"name": added})
        projects.update_competitor(db, project, rivals[1].id, {"name": "A name given after the check"})
        db.flush()

        after = projects.report(db, project, run_id=run_id)
        assert _scores(after) == _scores(issued) and _names(after) == _names(issued)
        assert after["untrackedBrands"] == issued["untrackedBrands"]
        now_counted = wave.payload(db, project, run_id)["metrics"]
        assert now_counted["brands"] == counted["brands"] and now_counted["visibility"] == counted["visibility"]

        live = projects.report(db, project)
        assert rivals[0].id not in {score["brandId"] for score in live["scores"]}
        assert added in _names(live) and "A name given after the check" in _names(live)
        new = next(score for score in live["scores"] if score["brandId"] not in {score["brandId"] for score in issued["scores"]})
        assert new["visibility"] > 0
    finally:
        db.rollback()


def test_a_competitor_tracked_again_comes_back_with_its_answers(db: Any, project: Any, run_id: str) -> None:
    """Removing a competitor took its name off its mentions and tracking it again made another brand, so every earlier
    report lost it; now it stops being tracked with its answers kept, and comes back as it was."""
    run = db.get(Run, run_id)
    try:
        fixes.issue(db, project, run)
        db.flush()
        issued = projects.report(db, project, run_id=run_id)
        named = {score["brandId"]: score for score in projects.report(db, project)["scores"] if score["visibility"] > 0}
        rival = next(brand for brand in projects.brands_of(db, project.id) if not brand.own and brand.id in named)
        projects.remove_competitor(db, project, rival.id)
        db.flush()
        assert rival.id not in {score["brandId"] for score in projects.report(db, project)["scores"]}
        assert rival.name.casefold() in {item["name"].casefold() for item in projects.report(db, project)["untrackedBrands"]}

        projects.add_competitor(db, project, {"name": rival.name})
        db.flush()
        back = next(score for score in projects.report(db, project)["scores"] if score["brandId"] == rival.id)
        assert back["visibility"] == named[rival.id]["visibility"]
        assert _scores(projects.report(db, project, run_id=run_id)) == _scores(issued)
    finally:
        db.rollback()


def test_a_checks_report_keeps_its_questions_and_wrong_facts(db: Any, project: Any, run_id: str) -> None:
    """A question moved to a topic made after the check, and a wrong fact the check found that a check a week later
    found again: the report shows the topic and the fact as they were. A check made before reports were issued reads the
    wrong facts it found too, which a later finding took out of it."""
    run = db.get(Run, run_id)
    later = Run(project_id=project.id, kind="weekly", status="done", collected_at=run.collected_at + datetime.timedelta(days=7))
    try:
        db.add(later)
        fact = WrongFact(project_id=project.id, claim="A wrong opening hour", correct="The opening hour on the website", prompt_id="", first_run_id=run_id, last_run_id=run_id)
        db.add(fact)
        db.flush()
        before = projects.report(db, project, run_id=run_id)
        assert [item["claim"] for item in before["wrongFacts"]] == ["A wrong opening hour"]

        fact.last_run_id = later.id
        db.flush()
        assert [item["claim"] for item in projects.report(db, project, run_id=run_id)["wrongFacts"]] == ["A wrong opening hour"]

        fixes.issue(db, project, run)
        db.flush()
        issued = projects.report(db, project, run_id=run_id)
        prompt = db.get(Prompt, issued["prompts"][0]["prompt"]["id"])
        prompt.topic = "A topic made after the check"
        db.flush()
        after = projects.report(db, project, run_id=run_id)
        assert [result["prompt"]["topic"] for result in after["prompts"]] == [result["prompt"]["topic"] for result in issued["prompts"]]
        assert after["wrongFacts"] == issued["wrongFacts"] and after["issuedAt"] == run.issued["at"]
        assert "A topic made after the check" in {result["prompt"]["topic"] for result in projects.report(db, project)["prompts"]}
    finally:
        db.rollback()


def test_a_checks_report_keeps_its_plan(db: Any, project: Any, run_id: str) -> None:
    """Done, dropped or added after the check: the plan its report shows is the one it was issued with; the Actions
    page's is the plan as it stands."""
    run = db.get(Run, run_id)
    try:
        fixes.issue(db, project, run)
        db.flush()
        issued = fixes.listed(db, project, run_id)
        assert issued and issued == fixes.listed(db, project)
        shown = db.get(Action, issued[0]["id"])

        shown.status, shown.done_at = "done", now()
        db.add(Action(project_id=project.id, key="technical:added_after", kind="technical", details={"check": "no_faq"}, impact="low"))
        db.flush()
        live = fixes.listed(db, project)
        assert next(action for action in live if action["id"] == shown.id)["status"] == "done" and len(live) == len(issued) + 1
        db.delete(shown)
        db.flush()
        assert fixes.listed(db, project, run_id) == issued
        assert shown.id not in {action["id"] for action in fixes.listed(db, project)}
    finally:
        db.rollback()


def test_the_steps_after_a_check_end_by_issuing_its_report(db: Any, project: Any, run_id: str, monkeypatch: Any) -> None:
    """The last step after a check (`after_check`), once its plan is made; and `app.admin issue all` keeps every check made
    before as its report now reads. Each step that reads or asks is a stand-in here."""
    for module, name in ((translate, "translate"), (domains, "classify")):
        monkeypatch.setattr(module, name, lambda *args, **kwargs: 0.0)
    for module, name in ((fixes, "read_pages"), (research, "research"), (website, "analyse"), (fixes, "sync"), (fixes, "write_briefs")):
        monkeypatch.setattr(module, name, lambda *args, **kwargs: None)

    def issued() -> Any:
        with SessionLocal() as session:
            return session.get(Run, run_id).issued

    try:
        assert not isinstance(issued(), dict)
        fixes.after_check(project.id, run_id)
        kept = issued()
        assert isinstance(kept, dict) and len(kept["brands"]) == 6 and len(kept["prompts"]) == 10 and kept["actions"] == fixes.listed(db, project)

        with SessionLocal() as session:
            session.get(Run, run_id).issued = None
            session.commit()
        admin.main(["issue", "all"])
        assert isinstance(issued(), dict)
    finally:
        with SessionLocal() as session:
            session.get(Run, run_id).issued = None
            session.commit()
        db.expire_all()
