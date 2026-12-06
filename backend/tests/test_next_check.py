"""The bar's next check (the review of the next check's timer, 6 Dec 2026, `docs/next-checks-and-rerun-limits.md`, kept on
this computer): at 06:00 it jumped to the next check day while that morning's check was still asking, and at zero it said
"Next check is starting" by the browser's clock alone. Now the server says what the check that came due is doing, from its
own row. Nothing is asked: the checks are rows made here, and rolled back after."""

from __future__ import annotations

import dataclasses
import datetime
from typing import Any, Dict

from sqlalchemy import select

from app import projects, slots
from app.db import Project, Run

# Monday 7 Dec 2026, 06:00 in Tashkent: a Pro project's check day, as Thursday is
MONDAY = datetime.datetime(2026, 12, 7, 1, 0)
DUE = "2026-12-07T01:00:00+00:00"
THURSDAY = "2026-12-10T01:00:00+00:00"


def test_the_bar_says_what_the_due_check_is_doing(db: Any, monkeypatch: Any) -> None:
    project = db.scalars(select(Project)).first()
    clock = {"now": MONDAY}
    monkeypatch.setattr(projects, "settings", dataclasses.replace(projects.settings, weekly_runs=True))
    for module in (projects, slots):
        monkeypatch.setattr(module, "now", lambda: clock["now"])
    project.plan, project.paid = "business", True

    def at(minutes: float) -> Dict[str, Any]:
        clock["now"] = MONDAY + datetime.timedelta(minutes=minutes)
        return projects.schedule(db, project)

    try:
        # Before its time: the countdown to it
        assert at(-30) == {"nextAt": DUE, "due": None}
        # Its time has come and the timer isn't at it yet: waiting, not Thursday's countdown
        assert at(5) == {"nextAt": THURSDAY, "due": {"state": "waiting", "dueAt": DUE}}
        # Asking, then reading
        run = Run(project_id=project.id, kind="weekly", status="running", answered=12, total=40, method={}, sources={}, collected_at=MONDAY + datetime.timedelta(minutes=10), moved_at=MONDAY + datetime.timedelta(minutes=10))
        db.add(run)
        db.flush()
        assert at(12)["due"] == {"state": "collecting", "answered": 12, "total": 40, "dueAt": DUE}
        run.status = "analyzing"
        db.flush()
        assert at(14)["due"]["state"] == "reading"
        # Read: the steps after it still preparing its report, then the report published
        run.status, run.answered, run.collected_at = "done", 40, MONDAY + datetime.timedelta(minutes=20)
        db.flush()
        assert at(25)["due"]["state"] == "reading"
        run.issued = {"at": "2026-12-07T01:28:00+00:00"}
        db.flush()
        assert at(30)["due"] == {"state": "ready", "runId": run.id, "dueAt": DUE}
        # Half a day on: the countdown to Thursday
        assert at(13 * 60) == {"nextAt": THURSDAY, "due": None}

        # A check that failed is delayed for a day, as is one whose process stopped (half an hour without a move)
        run.status, run.collected_at = "failed", MONDAY + datetime.timedelta(minutes=10)
        db.flush()
        assert at(120)["due"]["state"] == "delayed"
        run.status = "running"
        db.flush()
        assert at(30)["due"]["state"] == "collecting" and at(120)["due"]["state"] == "delayed"

        # No check started within six hours of its time (a project paid since, the timer off): the countdown goes on
        db.delete(run)
        db.flush()
        assert at(7 * 60) == {"nextAt": THURSDAY, "due": None}
        # A project the timer doesn't check has no schedule
        project.paid = False
        assert projects.schedule(db, project) is None
    finally:
        db.rollback()
