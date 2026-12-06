"""The rerun of 30 Nov 2026 (the user: "make it available for pro users daily one rerun"; they chose one a day of up to 10
questions): who may start one, once a Tashkent day, and that it is counted on its questions' own pages alone. Nobody is
asked: the rerun replays the latest check's answers, and every row it adds is taken out at the end."""

from __future__ import annotations

import dataclasses
import datetime
from typing import Any, Callable, List

import pytest
from sqlalchemy import delete, select

from app import cache, projects, rerun, slots
from app.config import settings
from app.db import Answer, Citation, Mention, Project, Run, Slot, User


class _Later:
    """In the place of `threading.Thread`: the work waits until the test runs it, after the request's commit."""

    waiting: List[Callable[[], None]] = []

    def __init__(self, target: Callable[..., None], args: Any = (), daemon: bool = True) -> None:
        self.work = lambda: target(*args)

    def start(self) -> None:
        _Later.waiting.append(self.work)


def _drop(db: Any, project_id: str) -> None:
    runs = list(db.scalars(select(Run.id).where(Run.project_id == project_id, Run.kind == rerun.KIND)))
    answers = list(db.scalars(select(Answer.id).where(Answer.run_id.in_(runs)))) if runs else []
    if answers:
        db.execute(delete(Mention).where(Mention.answer_id.in_(answers)))
        db.execute(delete(Citation).where(Citation.answer_id.in_(answers)))
        db.execute(delete(Answer).where(Answer.id.in_(answers)))
    if runs:
        db.execute(delete(Slot).where(Slot.run_id.in_(runs)))
        db.execute(delete(Run).where(Run.id.in_(runs)))
    db.commit()
    cache.touch(project_id)


def test_a_rerun_once_a_day_on_its_questions_alone(db: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    project = db.scalars(select(Project)).first()
    owner = db.get(User, project.user_id)
    tracked = [prompt.id for prompt in projects.prompts_of(db, project.id) if prompt.archived_at is None]
    full_history = len(projects.report(db, project)["history"])

    # A trial project isn't allowed one
    monkeypatch.setattr(rerun, "settings", dataclasses.replace(settings, team_emails=[]))
    assert rerun.allowed(project, owner) == "plan"
    with pytest.raises(projects.ProjectError) as refused:
        rerun.start(db, project, owner, tracked[:3])
    assert refused.value.status == 403

    # The team's account is, and a replay asks nobody
    monkeypatch.setattr(rerun, "settings", dataclasses.replace(settings, team_emails=[(owner.email or "").lower()], first_run_replay=True))
    monkeypatch.setattr(rerun.threading, "Thread", _Later)
    try:
        with pytest.raises(projects.ProjectError) as too_many:
            rerun.start(db, project, owner, tracked + ["not-a-question"])
        assert too_many.value.status == 422

        before = rerun.latest(db, project, owner)
        assert before["canStart"] and before["rerun"] is None and before["max"] == rerun.RERUN_MAX

        chosen = tracked[:3]
        rerun.start(db, project, owner, chosen)
        db.commit()
        while _Later.waiting:
            _Later.waiting.pop()()
        db.expire_all()

        after = rerun.latest(db, project, owner)
        assert after["rerun"]["status"] == "done" and not after["canStart"] and after["reason"] == "used_up"
        # A team account on a plan without reruns: one a Tashkent day, as before Pro's three a week
        assert (after["allowance"]["period"], after["allowance"]["left"]) == ("day", 0) and after["nextAt"] == after["allowance"]["resetsAt"]
        assert [question["promptId"] for question in after["rerun"]["questions"]] == chosen
        # A replay gives each question what the last check gave it: the same counts on both sides
        for question in after["rerun"]["questions"]:
            assert question["now"] == question["before"]

        # Once a day
        with pytest.raises(projects.ProjectError) as again:
            rerun.start(db, project, owner, chosen[:1])
        assert again.value.status == 409

        # The project's report still stands on its full checks; the question's own page counts the rerun
        assert len(projects.report(db, project)["history"]) == full_history
        question = projects.report(db, project, prompt_id=chosen[0])
        assert len(question["history"]) == len(projects.report(db, project, prompt_id=tracked[-1])["history"]) + 1
    finally:
        db.rollback()
        _drop(db, project.id)


# Wednesday 9 Dec 2026, 12:00 in Tashkent; the week from Monday 7 Dec, 00:00 in Tashkent
WEDNESDAY = datetime.datetime(2026, 12, 9, 7, 0)
MONDAY = datetime.datetime(2026, 12, 6, 19, 0)


def _rerun(db: Any, project: Any, started: datetime.datetime, status: str = rerun.DONE, answered: int = 1, moved: Any = None) -> Run:
    run = Run(project_id=project.id, kind=rerun.KIND, status=status, answered=answered, total=max(1, answered), method={"promptIds": []}, sources={}, collected_at=started, moved_at=moved or started)
    db.add(run)
    db.commit()
    return run


def _as_pro(db: Any, monkeypatch: pytest.MonkeyPatch, clock: Any) -> Any:
    """The baseline project paid on Pro, with the clock at `clock["now"]` and a replay in the place of the assistants."""
    project = db.scalars(select(Project)).first()
    monkeypatch.setattr(rerun, "settings", dataclasses.replace(settings, team_emails=[], first_run_replay=True))
    monkeypatch.setattr(rerun.threading, "Thread", _Later)
    for module in (rerun, slots):
        monkeypatch.setattr(module, "now", lambda: clock["now"])
    project.plan, project.paid = "business", True
    db.commit()
    return project


def _back(db: Any, project: Any) -> None:
    db.rollback()
    _drop(db, project.id)
    project.plan, project.paid = "start", None
    db.commit()


def test_pro_has_three_reruns_a_week(db: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    """The user's choice of 6 Dec 2026 (the review of the next check's timer, `docs/`): Pro three reruns a week from Monday
    00:00 in Tashkent, all three on one day if the owner likes, one at a time; one that got no answer or failed is given
    back; one started on Sunday night is counted in that week, whenever it ends. Enterprise keeps one a Tashkent day."""
    clock = {"now": WEDNESDAY}
    project = _as_pro(db, monkeypatch, clock)
    owner = db.get(User, project.user_id)
    tracked = [prompt.id for prompt in projects.prompts_of(db, project.id) if prompt.archived_at is None]
    try:
        assert rerun.usage(db, project) == {"limit": 3, "used": 0, "left": 3, "period": "week", "resetsAt": "2026-12-13T19:00:00+00:00"}
        # Last week's, one that got no answer and one that failed don't count
        _rerun(db, project, MONDAY - datetime.timedelta(minutes=1))
        _rerun(db, project, MONDAY + datetime.timedelta(hours=2), answered=0)
        _rerun(db, project, MONDAY + datetime.timedelta(hours=3), status="failed", answered=0)
        assert rerun.usage(db, project)["left"] == 3
        # Two on Monday, a third now
        _rerun(db, project, MONDAY + datetime.timedelta(hours=5))
        _rerun(db, project, MONDAY + datetime.timedelta(hours=6))
        state = rerun.latest(db, project, owner)
        assert state["canStart"] and state["allowance"]["left"] == 1 and state["serverTime"] == "2026-12-09T07:00:00+00:00"
        rerun.start(db, project, owner, tracked[:2])
        db.commit()
        # While it runs nothing else starts, and it already counts
        state = rerun.latest(db, project, owner)
        assert (state["canStart"], state["reason"], state["allowance"]["left"]) == (False, "running", 0)
        with pytest.raises(projects.ProjectError) as running:
            rerun.start(db, project, owner, tracked[:1])
        assert (running.value.status, running.value.code) == (409, "rerun_running")
        while _Later.waiting:
            _Later.waiting.pop()()
        db.expire_all()
        state = rerun.latest(db, project, owner)
        assert (state["rerun"]["status"], state["reason"], state["nextAt"]) == ("done", "used_up", "2026-12-13T19:00:00+00:00")
        with pytest.raises(projects.ProjectError) as used:
            rerun.start(db, project, owner, tracked[:1])
        assert (used.value.status, used.value.code) == (409, "rerun_used_up")

        # Sunday 13 Dec, 23:59 in Tashkent: one started then is still asking at 00:01 on Monday. It counts in the week it
        # was started in: the new week has its three, and one at a time
        clock["now"] = datetime.datetime(2026, 12, 13, 18, 59)
        late = _rerun(db, project, clock["now"], status="running", answered=0)
        clock["now"] = datetime.datetime(2026, 12, 13, 19, 1)
        state = rerun.latest(db, project, owner)
        assert state["allowance"] == {"limit": 3, "used": 0, "left": 3, "period": "week", "resetsAt": "2026-12-20T19:00:00+00:00"} and state["reason"] == "running"
        late.status, late.answered = rerun.DONE, 5
        db.commit()
        assert rerun.latest(db, project, owner)["canStart"]

        # Enterprise: once a Tashkent day
        project.plan = "agency"
        db.commit()
        assert rerun.usage(db, project) == {"limit": 1, "used": 0, "left": 1, "period": "day", "resetsAt": "2026-12-14T19:00:00+00:00"}
    finally:
        _back(db, project)


def test_a_rerun_left_by_a_stopped_process_is_given_back(db: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    """A rerun runs in the web process: a restart while it asked left it "running" for ever, so the project couldn't rerun
    until the next day and the Overview asked for it every five seconds. Once it hasn't moved for half an hour it doesn't
    count, reads as failed, and the next start ends it as stopped."""
    clock = {"now": WEDNESDAY}
    project = _as_pro(db, monkeypatch, clock)
    owner = db.get(User, project.user_id)
    tracked = [prompt.id for prompt in projects.prompts_of(db, project.id) if prompt.archived_at is None]
    try:
        stuck = _rerun(db, project, WEDNESDAY - datetime.timedelta(minutes=20), status="running", answered=0)
        state = rerun.latest(db, project, owner)
        assert (state["reason"], state["rerun"]["status"], state["allowance"]["left"]) == ("running", "running", 2)
        # Half an hour without a move
        clock["now"] = WEDNESDAY + datetime.timedelta(minutes=11)
        state = rerun.latest(db, project, owner)
        assert (state["canStart"], state["rerun"]["status"], state["allowance"]["left"]) == (True, "failed", 3)
        rerun.start(db, project, owner, tracked[:1])
        db.commit()
        db.refresh(stuck)
        assert (stuck.status, stuck.error) == ("failed", rerun.STOPPED)
        while _Later.waiting:
            _Later.waiting.pop()()
    finally:
        _back(db, project)
