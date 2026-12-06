"""A check resumed by hand stays the check it was, the audit's review of the resume (6 Dec 2026,
`docs/seenova-report-audit.md`, kept on this computer): a rerun's id given to `--resume` was finished as a full check,
its report issued and emailed, and two resumes of one check that overlapped both finished it and sent its report twice.
Each test failed on the code before. Nothing is asked and nothing is paid: the assistants and the reader are stand-ins,
the steps after a check and the email lists. Tests that add rows remove them after."""

from __future__ import annotations

import dataclasses
import datetime
from typing import Any, Dict, List

import pytest
from sqlalchemy import select, update

from app import projects, rerun, weekly
from app.db import Answer, Run, Slot, now
from test_process_integrity import _remove_run
from test_wave import stand_ins  # noqa: F401  (a fixture)


def _broken(db: Any, project: Any, kind: str) -> str:
    """A check that broke off (`failed`, `internal`) with one answer saved, its one call finished an hour ago."""
    prompt = next(prompt for prompt in projects.prompts_of(db, project.id) if prompt.archived_at is None)
    hour_ago = now() - datetime.timedelta(hours=1)
    run = Run(project_id=project.id, kind=kind, status="failed", error="internal", total=1, answered=1, method={"engine": "ChatGPT", "model": "", "webSearch": True, "samples": 1, "promptIds": [prompt.id]}, sources={}, collected_at=hour_ago)
    db.add(run)
    db.flush()
    answer = Answer(run_id=run.id, prompt_id=prompt.id, engine="chatgpt", sample=1, model="stand-in", text="A stand-in answer.", searches=[])
    db.add(answer)
    db.flush()
    db.add(Slot(run_id=run.id, prompt_id=prompt.id, question=prompt.text, language=prompt.language, prompt_group="discovery", engine="chatgpt", run_index=1, status="completed", attempts=1, answer_id=answer.id, created_at=hour_ago, finished_at=hour_ago))
    db.commit()
    return run.id


@pytest.fixture()
def followed(monkeypatch: Any) -> Dict[str, List[Any]]:
    """What a finished check sets off, kept in lists: the steps after it, its email, the team's alert."""
    seen: Dict[str, List[Any]] = {"after": [], "sent": [], "alerts": []}
    monkeypatch.setattr(weekly, "settings", dataclasses.replace(weekly.settings, openai_key="stand-in", answer_engines=["chatgpt"]))
    monkeypatch.setattr(weekly.alerts, "weekly_failed", lambda *args: seen["alerts"].append(args))
    monkeypatch.setattr(weekly.fixes, "after_check", lambda project_id, run_id: seen["after"].append(run_id))
    monkeypatch.setattr(weekly.delivery, "deliver", lambda project_id, run_id: seen["sent"].append(run_id) or "sent")
    monkeypatch.setattr(weekly.web, "read_site", lambda *args, **kwargs: [])
    return seen


def test_a_rerun_is_never_resumed_as_a_full_check(db: Any, project: Any, stand_ins: None, followed: Dict[str, List[Any]]) -> None:  # noqa: F811
    """A rerun that broke off, given to `--resume`: taken for a weekly check, it ended `done`, so its report was issued
    and emailed and its ten questions or fewer became the project's latest full check. Now it is left as it was (a rerun
    that failed doesn't count as the day's: another can be started from the Overview)."""
    run_id = _broken(db, project, rerun.KIND)
    try:
        assert weekly.resume(run_id) == "failed"
        db.expire_all()
        run = db.get(Run, run_id)
        assert (run.kind, run.status, run.error) == (rerun.KIND, "failed", "internal")
        assert followed == {"after": [], "sent": [], "alerts": []}
        assert run_id not in set(db.scalars(select(Run.id).where(Run.project_id == project.id, Run.status == "done")))
        # Nor read again as a check whose reading failed
        run.error = "unread"
        db.commit()
        assert weekly.reread(run_id) == "failed"
        assert followed == {"after": [], "sent": [], "alerts": []}
    finally:
        _remove_run(db, run_id)


def test_two_resumes_of_one_check_finish_it_once(db: Any, project: Any, stand_ins: None, followed: Dict[str, List[Any]], monkeypatch: Any) -> None:  # noqa: F811
    """A check resumed again by hand while a resume of it was reading its answers: claiming it had moved nothing (its
    calls an hour old), so the second took it for stopped, read it again and sent its report a second time. Now the
    resume that holds it keeps it moving, and the second leaves it alone; once that one has stood still for half an hour,
    the check can be taken over."""
    run_id = _broken(db, project, "weekly")
    read = weekly._read
    second: List[Any] = []

    def read_while_resumed_again(*args: Any, **kwargs: Any) -> Any:
        if not second:
            second.append(None)
            second[0] = weekly.resume(run_id)
        return read(*args, **kwargs)

    monkeypatch.setattr(weekly, "_read", read_while_resumed_again)
    try:
        assert weekly.resume(run_id) == "done"
        assert second == ["analyzing"], "the second resume left the check to the first"
        assert followed["after"] == [run_id] and followed["sent"] == [run_id]
    finally:
        _remove_run(db, run_id)

    # A resume whose own process stopped while reading (its mark and its calls more than half an hour old): taken over
    run_id = _broken(db, project, "weekly")
    hour_ago = now() - datetime.timedelta(hours=1)
    try:
        db.execute(update(Run).where(Run.id == run_id).values(status="analyzing", error=None, moved_at=hour_ago))
        db.commit()
        first = followed["sent"][0]
        assert weekly.resume(run_id) == "done"
        assert followed["sent"] == [first, run_id]
    finally:
        _remove_run(db, run_id)
