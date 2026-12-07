"""A project's plan given by the team on the admin page (7 Dec 2026, `superadmin.change_plan`): any plan to any project
until it is changed again, every change emailed to the owner in their language (`plan_mail`), a plan given to a project
never checked by its plan starting its first check, and a project Stripe keeps the plan of left to Stripe. Nothing is
sent or asked: the emails are kept in a list and the first check is recorded, not run."""

from __future__ import annotations

import datetime
from email.message import EmailMessage
from types import SimpleNamespace
from typing import Any, Dict, Iterator, List, Tuple

import pytest
from fastapi import HTTPException
from sqlalchemy import delete

from app import plan_mail, projects, superadmin, weekly
from app.db import Brand, FirstRun, Project, Run, User

TUESDAY = datetime.datetime(2026, 12, 8, 10, 0)


class Recorded:
    """The admin page's threads, run at once: the first check is recorded, not asked."""

    started: List[str] = []

    def __init__(self, target: Any, args: Tuple[Any, ...] = (), daemon: bool = True) -> None:
        self.target, self.args = target, args

    def start(self) -> None:
        self.target(*self.args)


@pytest.fixture()
def owned(db: Any, monkeypatch: Any) -> Iterator[Dict[str, Any]]:
    """A trial project whose owner confirmed their free check in Russian, on a Tuesday, where the timer checks paid
    projects; the emails kept in a list."""
    owner = User(email="plan-owner@example.test")
    db.add(owner)
    db.flush()
    first = FirstRun(user_id=owner.id, domain="plan-owner.example", status="done", draft={"language": "ru"})
    db.add(first)
    db.flush()
    project = Project(user_id=owner.id, category="tests", city="", country="UZ", first_run_id=first.id)
    db.add(project)
    db.flush()
    db.add(Brand(project_id=project.id, own=True, name="Plan Owner", domain="plan-owner.example"))
    db.commit()
    sent: List[Tuple[str, EmailMessage]] = []
    started: List[str] = []
    monkeypatch.setattr(superadmin.mail, "send", lambda to, message: sent.append((to, message)))
    monkeypatch.setattr(superadmin, "threading", SimpleNamespace(Thread=Recorded))
    monkeypatch.setattr(weekly, "first_paid_check", lambda project_id: started.append(project_id))
    monkeypatch.setattr(weekly, "settings", SimpleNamespace(weekly_runs=True, engines=["chatgpt", "gemini"]))
    monkeypatch.setattr(plan_mail, "settings", SimpleNamespace(engines=["chatgpt", "gemini"], frontend_origin="https://www.seenovai.com"))
    for module in (weekly, projects):
        monkeypatch.setattr(module, "now", lambda: TUESDAY)
    yield {"project": project.id, "owner": owner.email, "sent": sent, "started": started}
    db.execute(delete(Run).where(Run.project_id == project.id))
    db.execute(delete(Brand).where(Brand.project_id == project.id))
    db.execute(delete(Project).where(Project.id == project.id))
    db.execute(delete(FirstRun).where(FirstRun.id == first.id))
    db.execute(delete(User).where(User.id == owner.id))
    db.commit()


def text_of(message: EmailMessage) -> str:
    return message.get_body(preferencelist=("plain",)).get_content()


def test_a_plan_given_changed_and_taken_back_each_emails_the_owner(db: Any, owned: Dict[str, Any]) -> None:
    project_id, sent = owned["project"], owned["sent"]
    # Given: Pro on a trial project, in the owner's language; its first check starts at once
    done = superadmin.change_plan(project_id, "business", "test-admin")
    assert (done["plan"], done["paid"], done["change"], done["emailed"], done["language"], done["firstCheck"]) == ("business", True, "given", True, "ru", True)
    assert owned["started"] == [project_id]
    db.expire_all()
    assert (db.get(Project, project_id).plan, db.get(Project, project_id).paid) == ("business", True)
    to, message = sent[-1]
    body = text_of(message)
    assert to == owned["owner"] and message["Subject"] == "Seenova AI: тариф Про подключён"
    assert "plan-owner.example" in body and "50 отслеживаемых вопросов" in body and "понедельник и четверг" in body
    assert "ChatGPT и Gemini" in body and "Первая проверка уже началась" in body and f"/ru/projects/{project_id}" in body
    # Changed: Pro to Standard, its next check said (Monday 14 December, 06:00 in Tashkent); no second first check
    done = superadmin.change_plan(project_id, "start", "test-admin")
    assert (done["change"], done["firstCheck"]) == ("changed", False) and owned["started"] == [project_id]
    body = text_of(sent[-1][1])
    assert sent[-1][1]["Subject"] == "Seenova AI: ваш тариф теперь Стандарт"
    assert "с тарифа Про на тариф Стандарт" in body and "25 отслеживаемых вопросов" in body and "каждый понедельник в 06:00" in body
    assert "Следующая проверка: понедельник, 14 декабря, 06:00 (по Ташкенту)." in body and "сверяется" not in body
    # Taken back: the trial's limits, no checks, the email linking to the plans
    done = superadmin.change_plan(project_id, "trial", "test-admin")
    assert (done["plan"], done["paid"], done["change"]) == ("start", False, "ended")
    body = text_of(sent[-1][1])
    assert sent[-1][1]["Subject"] == "Seenova AI: тариф Стандарт закончился" and f"/ru/projects/{project_id}/settings/plan" in body
    # Nothing the owner would notice: no email
    count = len(sent)
    assert superadmin.change_plan(project_id, "trial", "test-admin")["change"] is None and len(sent) == count


def test_a_project_checked_by_its_plan_before_is_not_checked_again_at_once(db: Any, owned: Dict[str, Any]) -> None:
    db.add(Run(project_id=owned["project"], kind="weekly", status="done", answered=20, total=20))
    db.commit()
    done = superadmin.change_plan(owned["project"], "agency", "test-admin")
    assert (done["change"], done["firstCheck"]) == ("given", False) and owned["started"] == []
    body = text_of(owned["sent"][-1][1])
    assert "300 отслеживаемых вопросов" in body and "до 50" in body and "одна повторная проверка в день" in body
    assert "Следующая проверка: четверг, 10 декабря, 06:00 (по Ташкенту)." in body


def test_stripe_keeps_its_own_plans_and_a_plan_must_exist(db: Any, owned: Dict[str, Any]) -> None:
    project = db.get(Project, owned["project"])
    project.stripe_subscription_id, project.billing_status, project.paid = "sub_test_admin", "active", True
    db.commit()
    with pytest.raises(HTTPException) as refused:
        superadmin.change_plan(owned["project"], "agency", "test-admin")
    assert (refused.value.status_code, refused.value.detail) == (409, "stripe") and owned["sent"] == []
    # A subscription that ended leaves the plan to the team again
    project.billing_status, project.paid = "canceled", False
    db.commit()
    assert superadmin.change_plan(owned["project"], "start", "test-admin")["change"] == "given"
    for wrong, status in (("gold", 422),):
        with pytest.raises(HTTPException) as refused:
            superadmin.change_plan(owned["project"], wrong, "test-admin")
        assert refused.value.status_code == status
    with pytest.raises(HTTPException) as refused:
        superadmin.change_plan("no-such-project", "start", "test-admin")
    assert refused.value.status_code == 404


def test_the_email_speaks_the_owners_language_else_english(db: Any, owned: Dict[str, Any]) -> None:
    first = db.get(FirstRun, db.get(Project, owned["project"]).first_run_id)
    first.draft = {"language": "uz"}
    db.commit()
    superadmin.change_plan(owned["project"], "start", "test-admin")
    message = owned["sent"][-1][1]
    assert message["Subject"] == "Seenova AI: Standart tarifi yoqildi" and "25 ta savol kuzatiladi" in text_of(message)
    first.draft = {}
    db.commit()
    superadmin.change_plan(owned["project"], "business", "test-admin")
    message = owned["sent"][-1][1]
    assert message["Subject"] == "Seenova AI: your plan is now Pro" and "checked every Monday and Thursday" in text_of(message)
    # The admin page's rows say which language the email goes in, and whether Stripe keeps the plan
    db.expire_all()
    row = next(row for row in superadmin.project_rows(db) if row["id"] == owned["project"])
    assert (row["language"], row["stripe"], row["plan"], row["paid"]) == ("en", False, "business", True)
    user = next(row for row in superadmin.user_rows(db) if row["email"] == owned["owner"])
    assert user["projects"][0]["plan"] == "business" and user["projects"][0]["language"] == "en"
