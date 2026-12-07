"""The team's admin page (25 Nov 2026: the user asked for a super-admin login and a dashboard of the users, the brands
registered and the waiting list, approving a waiting check there, and their reports to read).

One login: a name and a password, the password kept only as a hash on the server (`ADMIN_USERNAME`,
`ADMIN_PASSWORD_HASH`, made by `python -m app.admin password`), never in the repository, which is public. Without both
the admin page is off and its routes answer 404. What it shows, read-only: the numbers, the accounts, the projects (the
brands registered) with the links to their reports, the free checks waiting and running. One thing it does: Approve,
which starts a waiting check at once, counted among the day's free checks even past their limit (the user's "Run now,
rest automatic": the queue's timer goes on as before), and emails its account the link when done, as the queue does.

The password chosen is short, so wrong ones are counted as the limits count (`limit_hits`): 5 an hour from one
connection, then 20 an hour from everyone, after which nobody may try until the hour has passed, and the team is emailed.
`python -m app.admin unlock` lifts it. A login is a cookie signed with the password's hash, for 12 hours: a new password
ends every session.
"""

from __future__ import annotations

import datetime
import hashlib
import hmac
import secrets
import smtplib
import threading
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Dict, List, Optional, Tuple

from fastapi import APIRouter, Cookie, Depends, HTTPException, Request, Response
from pydantic import BaseModel
from sqlalchemy import case, func, select

from . import alerts, billing, cache, limits, mail, plan_mail, queue
from .config import settings
from .db import Answer, Brand, FirstRun, LimitHit, Mention, Project, ReadSession, Run, Session, SessionLocal, User, now
from .projects import iso

COOKIE = "geo_admin"
SESSION_HOURS = 12
HOUR = datetime.timedelta(hours=1)
WEEK = datetime.timedelta(days=7)
# Wrong logins in an hour: from one connection, then from everyone (the login is then shut for the hour)
FAILS_PER_CONNECTION = 5
FAILS_FOR_EVERYONE = 20
FAIL = "admin_fail"
# PBKDF2 with SHA-256 at OWASP's count (2023): 0.65 s a try on the server
SCHEME = "pbkdf2_sha256"
ITERATIONS = 600_000
# A first check's stages: being read, waiting for its owner, in the queue, being asked, finished
PREPARING = ("queued", "reading_site", "ready")
RUNNING = ("asking", "reading_answers")
# Long enough for any name or password typed by hand
LONGEST = 200
# How many of the newest projects and accounts the overview lists
LATEST = 5

router = APIRouter(prefix="/admin")


def hash_password(password: str, iterations: int = ITERATIONS) -> str:
    """The line kept as `ADMIN_PASSWORD_HASH`: the scheme, the count, a random salt and the key, joined by colons (no
    "$", which an environment file may read as a variable)."""
    salt = secrets.token_bytes(16)
    key = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    return f"{SCHEME}:{iterations}:{salt.hex()}:{key.hex()}"


def password_ok(password: str, stored: str) -> bool:
    try:
        scheme, iterations, salt, key = stored.split(":")
        rounds = int(iterations)
        salt_bytes = bytes.fromhex(salt)
    except ValueError:
        return False
    if scheme != SCHEME or rounds < 1:
        return False
    tried = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt_bytes, rounds)
    return hmac.compare_digest(tried.hex(), key)


def enabled() -> bool:
    return bool(settings.admin_username) and settings.admin_password_hash.startswith(SCHEME + ":")


def _signature(body: str) -> str:
    # Keyed by the password's hash, which only the server has: a new password ends every session
    key = hashlib.sha256(("seenova-admin:" + settings.admin_password_hash).encode("utf-8")).digest()
    return hmac.new(key, f"{settings.admin_username}.{body}".encode("utf-8"), hashlib.sha256).hexdigest()


def issue(moment: Optional[float] = None) -> str:
    """A login's cookie: when it ends, a random part, and the signature over both."""
    body = f"{int((moment if moment is not None else time.time()) + SESSION_HOURS * 3600)}.{secrets.token_urlsafe(12)}"
    return f"{body}.{_signature(body)}"


def valid(token: Optional[str], moment: Optional[float] = None) -> bool:
    if not token or not enabled():
        return False
    parts = token.split(".")
    if len(parts) != 3 or not parts[0].isdigit():
        return False
    if int(parts[0]) < (moment if moment is not None else time.time()):
        return False
    return hmac.compare_digest(parts[2], _signature(f"{parts[0]}.{parts[1]}"))


def current_admin(geo_admin: Optional[str] = Cookie(default=None)) -> str:
    if not enabled():
        raise HTTPException(404, "admin_off")
    if not valid(geo_admin):
        raise HTTPException(401, "not_admin")
    return settings.admin_username


def _fails(db: Any, ip: Optional[str] = None) -> int:
    query = select(func.count()).select_from(LimitHit).where(LimitHit.kind == FAIL, LimitHit.created_at > now() - HOUR)
    if ip is not None:
        query = query.where(LimitHit.key == ip)
    return db.scalar(query) or 0


def locked(db: Any, ip: str) -> bool:
    """Whether a login may not even be tried: too many wrong ones from this connection, or from everyone, this hour."""
    return _fails(db, ip) >= FAILS_PER_CONNECTION or _fails(db) >= FAILS_FOR_EVERYONE


class Login(BaseModel):
    username: str
    password: str


@router.post("/login")
def login(body: Login, request: Request, response: Response) -> Dict[str, Any]:
    if not enabled():
        raise HTTPException(404, "admin_off")
    ip = limits.client_ip(request)
    with SessionLocal() as db:
        if locked(db, ip):
            raise HTTPException(429, "admin_locked")
        # Both are worked out every time, so a wrong name takes as long as a wrong password
        name_ok = hmac.compare_digest(body.username.strip()[:LONGEST].encode("utf-8"), settings.admin_username.encode("utf-8"))
        password_right = password_ok(body.password[:LONGEST], settings.admin_password_hash)
        if not (name_ok and password_right):
            limits.record(db, FAIL, ip)
            db.commit()
            if _fails(db) >= FAILS_FOR_EVERYONE:
                alerts.send("admin_locked", f"{FAILS_FOR_EVERYONE} wrong admin logins in an hour: the admin login is shut until the hour has passed (python -m app.admin unlock opens it). The last came from {ip}.")
            raise HTTPException(401, "wrong_login")
    response.set_cookie(COOKIE, issue(), max_age=SESSION_HOURS * 3600, httponly=True, samesite="lax", secure=settings.secure_cookies, path="/")
    return {"username": settings.admin_username}


@router.post("/logout", status_code=204)
def logout(response: Response) -> None:
    response.delete_cookie(COOKIE, path="/")


@router.get("/me")
def me(admin: str = Depends(current_admin)) -> Dict[str, Any]:
    """Who is logged in, and how many checks wait: the menu's mark beside the waiting list."""
    with ReadSession() as db:
        waiting = db.scalar(select(func.count()).select_from(FirstRun).where(FirstRun.status == queue.WAITING)) or 0
    return {"username": admin, "waiting": waiting}


def _is_team(email: Optional[str]) -> bool:
    """One of the team's accounts (`TEAM_EMAILS`): marked on the page, since their checks aren't counted in the day's limit."""
    return (email or "").lower() in settings.team_emails


def project_rows(db: Any, limit: Optional[int] = None) -> List[Dict[str, Any]]:
    """The projects, newest first: whose, what plan, its checks, and in its latest check how many buyer answers named it
    of all of them (the report's headline, counted here from the stored mentions). Four statements whatever the number
    of projects: each is a round trip to the database, which is far from the server (a fifth of a second)."""
    query = select(Project, Brand).outerjoin(Brand, (Brand.project_id == Project.id) & Brand.own.is_(True)).order_by(Project.created_at.desc())
    found = db.execute(query.limit(limit) if limit else query).all()
    if not found:
        return []
    owners = {user.id: user for user in db.scalars(select(User).where(User.id.in_({project.user_id for project, _ in found})))}
    # The checks' ids and dates only: a check's row also holds its sources and research, large and not needed here
    done: Dict[str, List[Tuple[str, datetime.datetime]]] = defaultdict(list)
    for run_id, project_id, collected in db.execute(select(Run.id, Run.project_id, Run.collected_at).where(Run.project_id.in_([project.id for project, _ in found]), Run.status == "done").order_by(Run.collected_at)):
        done[project_id].append((run_id, collected))
    latest = {project_id: runs[-1] for project_id, runs in done.items()}
    counted: Dict[str, Tuple[int, int]] = {}
    if latest:
        # Each latest check's answers, and those naming its client: a brand belongs to one project, so a mention of any
        # project's own brand among a check's answers is a mention of that check's client
        own_ids = [brand.id for _, brand in found if brand is not None]
        naming = func.count(func.distinct(case((Mention.brand_id.in_(own_ids), Answer.id))))
        query = select(Answer.run_id, func.count(func.distinct(Answer.id)), naming).outerjoin(Mention, Mention.answer_id == Answer.id).where(Answer.run_id.in_([run_id for run_id, _ in latest.values()])).group_by(Answer.run_id)
        counted = {run_id: (answers, named) for run_id, answers, named in db.execute(query)}
    drafts = _drafts(db, [project.first_run_id for project, _ in found])
    rows = []
    for project, brand in found:
        owner, last = owners.get(project.user_id), latest.get(project.id)
        answers, named = counted.get(last[0], (0, 0)) if last else (0, 0)
        rows.append({
            "id": project.id,
            "name": brand.name if brand else "",
            "domain": brand.domain if brand else "",
            "owner": owner.email if owner else None,
            "team": _is_team(owner.email if owner else None),
            "createdAt": iso(project.created_at),
            "plan": project.plan,
            "paid": bool(project.paid),
            "billingStatus": project.billing_status,
            "stripe": billing.managed_by_stripe(project),
            "language": plan_mail.language_of(project, drafts.get(project.first_run_id)),
            "country": project.country or "UZ",
            "checks": len(done.get(project.id, [])),
            "latestCheckAt": iso(last[1]) if last else None,
            "answers": answers,
            "named": named,
            "firstRunId": project.first_run_id,
        })
    return rows


def _drafts(db: Any, first_run_ids: List[Optional[str]]) -> Dict[str, Any]:
    """The free checks' drafts, by id: the language their owner confirmed them in is the language of the plan's email."""
    wanted = [found for found in set(first_run_ids) if found]
    return dict(db.execute(select(FirstRun.id, FirstRun.draft).where(FirstRun.id.in_(wanted))).all()) if wanted else {}


def user_rows(db: Any, limit: Optional[int] = None) -> List[Dict[str, Any]]:
    """The accounts, newest first: their projects, their free check's state, and when they last logged in (a session lasts
    `session_days` from its login; unknown once they logged out). Four statements whatever the number of accounts."""
    query = select(User).order_by(User.created_at.desc())
    found = db.scalars(query.limit(limit) if limit else query).all()
    if not found:
        return []
    ids = [user.id for user in found]
    owned: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    found_projects = db.execute(select(Project, Brand.domain).join(Brand, (Brand.project_id == Project.id) & Brand.own.is_(True)).where(Project.user_id.in_(ids)).order_by(Project.created_at)).all()
    drafts = _drafts(db, [project.first_run_id for project, _ in found_projects])
    for project, domain in found_projects:
        owned[project.user_id].append({
            "id": project.id,
            "domain": domain,
            "plan": project.plan,
            "paid": bool(project.paid),
            "stripe": billing.managed_by_stripe(project),
            "language": plan_mail.language_of(project, drafts.get(project.first_run_id)),
        })
    # The free checks' few columns: a row also holds the raw answers, large and not needed here
    checks: Dict[str, List[Any]] = defaultdict(list)
    for run in db.execute(select(FirstRun.id, FirstRun.user_id, FirstRun.domain, FirstRun.status, FirstRun.created_at).where(FirstRun.user_id.in_(ids)).order_by(FirstRun.created_at)):
        checks[run.user_id].append(run)
    logins = dict(db.execute(select(Session.user_id, func.max(Session.expires_at)).where(Session.user_id.in_(ids)).group_by(Session.user_id)).all())
    rows = []
    for user in found:
        last = checks[user.id][-1] if checks.get(user.id) else None
        expires = logins.get(user.id)
        rows.append({
            "id": user.id,
            "email": user.email,
            "name": user.name,
            "team": _is_team(user.email),
            "createdAt": iso(user.created_at),
            "lastLoginAt": iso(expires - datetime.timedelta(days=settings.session_days)) if expires else None,
            "projects": owned.get(user.id, []),
            "firstChecks": len(checks.get(user.id, [])),
            "freeCheck": {"id": last.id, "domain": last.domain, "status": last.status, "at": iso(last.created_at)} if last else None,
        })
    return rows


def _read(rows: Any, limit: Optional[int] = None) -> List[Dict[str, Any]]:
    with ReadSession() as db:
        return rows(db, limit)


def _numbers() -> Dict[str, Any]:
    """The overview's counts and sums, in three statements."""
    with ReadSession() as db:
        week_ago = now() - WEEK
        count = lambda model, *where: select(func.count()).select_from(model).where(*where).scalar_subquery()  # noqa: E731
        spent = lambda model, *where: select(func.coalesce(func.sum(model.cost_usd), 0.0)).where(*where).scalar_subquery()  # noqa: E731
        users, users_week, projects, projects_week, free, free_week, plans = db.execute(
            select(
                count(User),
                count(User, User.created_at > week_ago),
                count(Project),
                count(Project, Project.created_at > week_ago),
                spent(FirstRun),
                spent(FirstRun, FirstRun.created_at > week_ago),
                spent(Run, Run.kind == "weekly"),
            )
        ).one()
        statuses = dict(db.execute(select(FirstRun.status, func.count()).group_by(FirstRun.status)).all())
        today = limits.checks_today(db)
    return {
        "users": {"total": users or 0, "week": users_week or 0},
        "projects": {"total": projects or 0, "week": projects_week or 0},
        "checksToday": today,
        "checksADay": settings.free_checks_a_day,
        "firstChecks": {
            "done": statuses.get("done", 0),
            "failed": statuses.get("failed", 0),
            "waiting": statuses.get(queue.WAITING, 0),
            "running": sum(statuses.get(status, 0) for status in RUNNING),
            "preparing": sum(statuses.get(status, 0) for status in PREPARING),
        },
        "cost": {"freeChecks": round(float(free or 0.0), 2), "freeChecksWeek": round(float(free_week or 0.0), 2), "planChecks": round(float(plans or 0.0), 2)},
    }


@router.get("/overview")
def overview(admin: str = Depends(current_admin)) -> Dict[str, Any]:
    # Three groups of statements at once, each on a connection of its own: the database is far from the server, and
    # one after another they took 3.8 s (25 Nov 2026)
    with ThreadPoolExecutor(max_workers=3) as pool:
        numbers = pool.submit(_numbers)
        latest_projects = pool.submit(_read, project_rows, LATEST)
        latest_users = pool.submit(_read, user_rows, LATEST)
        return {**numbers.result(), "latestProjects": latest_projects.result(), "latestUsers": latest_users.result()}


@router.get("/projects")
def all_projects(admin: str = Depends(current_admin)) -> List[Dict[str, Any]]:
    with ReadSession() as db:
        return project_rows(db)


@router.get("/users")
def all_users(admin: str = Depends(current_admin)) -> List[Dict[str, Any]]:
    with ReadSession() as db:
        return user_rows(db)


@router.get("/waiting")
def waiting_list(admin: str = Depends(current_admin)) -> Dict[str, Any]:
    """The queue in order, the checks being asked now, what a check costs and the day's count."""
    with ReadSession() as db:
        waiting = queue.waiting(db)
        running = db.execute(select(FirstRun.id, FirstRun.user_id, FirstRun.domain, FirstRun.status, FirstRun.answered, FirstRun.total, FirstRun.created_at).where(FirstRun.status.in_(RUNNING)).order_by(FirstRun.created_at)).all()
        accounts = {user.id: user.email for user in db.scalars(select(User).where(User.id.in_({run.user_id for run in [*waiting, *running]})))} if waiting or running else {}
        return {
            "waiting": [
                {
                    "id": run.id,
                    "place": place,
                    "domain": run.domain,
                    "email": accounts.get(run.user_id),
                    "team": _is_team(accounts.get(run.user_id)),
                    "since": iso(datetime.datetime.fromisoformat(queue.since(run))),
                    "language": (run.draft or {}).get("language") or "uz",
                    "name": ((run.draft or {}).get("confirmed") or {}).get("name") or "",
                    "questions": len(((run.draft or {}).get("confirmed") or {}).get("prompts") or []),
                }
                for place, run in enumerate(waiting, start=1)
            ],
            "running": [
                {"id": run.id, "domain": run.domain, "email": accounts.get(run.user_id), "status": run.status, "answered": run.answered, "total": run.total, "since": iso(run.created_at)}
                for run in running
            ],
            "checkUsd": queue.check_usd(db),
            "checksToday": limits.checks_today(db),
            "checksADay": settings.free_checks_a_day,
        }


def _ask(run_id: str, claimed: Tuple[Dict[str, Any], Dict[str, Any], float]) -> None:
    """The approved check, asked as the queue asks one, and emailed to its account when done."""
    from .main import work_check  # the check as the site asks it; imported here, since main imports this module

    started = time.time()
    work_check(run_id, *claimed)
    outcome = queue.status_of(run_id)
    emailed = outcome == "done" and queue.tell(run_id)
    print(f"admin: approved {run_id}: {outcome} in {time.time() - started:.0f}s{', emailed' if emailed else ''}")


@router.post("/waiting/{run_id}/approve", status_code=202)
def approve(run_id: str, admin: str = Depends(current_admin)) -> Dict[str, Any]:
    """Starts a waiting check now, whatever the day's count; 409 when it isn't waiting any more (the timer took it, or
    it was approved already), 404 when there is no such check."""
    claimed = queue.claim(run_id)
    if claimed is None:
        status = queue.status_of(run_id)
        raise HTTPException(404 if status == "missing" else 409, "not_found" if status == "missing" else "not_waiting")
    # Counted among the day's free checks, as one the timer asks is
    with SessionLocal() as db:
        db.add(LimitHit(kind="check", key="admin"))
        db.commit()
    threading.Thread(target=_ask, args=(run_id, claimed), daemon=True).start()
    return {"id": run_id, "status": "asking"}


# --- a project's plan, given by the team (7 Dec 2026) ------------------------------------------------------------------
# The user: "I need each user plan control, so I can give any plan for any user and if I give it must send an email to
# each user about their plan". Asked, they chose: a plan lasts until it is changed again (no end date), the project's first
# check starts at once as after a payment (`weekly.first_paid_check`), and every change is emailed to the owner (a plan
# given, changed or taken back: `plan_mail`). A project Stripe keeps the plan of is changed on Stripe's side (409 `stripe`).
TRIAL = "trial"


class PlanChange(BaseModel):
    plan: str


def change_plan(project_id: str, plan: str, admin: str) -> Dict[str, Any]:
    """Gives the project `plan` (start, business, agency: paid until changed again) or takes its plan back (`trial`: the
    trial's limits, no checks), then emails the owner what changed and, for a plan given to a project never checked by
    its plan, starts its first check. 422 `bad_plan`, 404 `not_found`, 409 `stripe`."""
    from . import weekly
    from .projects import DEFAULT_PLAN, PLAN_LIMITS, next_check_at

    if plan != TRIAL and plan not in PLAN_LIMITS:
        raise HTTPException(422, "bad_plan")
    with SessionLocal() as db:
        # The project's row held until the commit: two changes at once (two tabs) are made one after the other
        db.execute(select(Project.id).where(Project.id == project_id).with_for_update())
        project = db.get(Project, project_id)
        if project is None:
            raise HTTPException(404, "not_found")
        if billing.managed_by_stripe(project):
            raise HTTPException(409, "stripe")
        before, was_paid = project.plan, bool(project.paid)
        after, paid = (DEFAULT_PLAN, False) if plan == TRIAL else (plan, True)
        kind = plan_mail.kind_of(before, was_paid, after, paid)
        project.plan, project.paid = after, paid
        owner = db.get(User, project.user_id)
        email = owner.email if owner is not None else None
        language = plan_mail.language_of(project, _drafts(db, [project.first_run_id]).get(project.first_run_id))
        site = db.scalar(select(Brand.domain).where(Brand.project_id == project.id, Brand.own.is_(True))) or ""
        db.commit()
        first_now = kind == "given" and weekly.first_paid_due(db, project)
    cache.touch(project_id)
    print(f"admin {admin}: project {project_id}: {before} {'paid' if was_paid else 'trial'} -> {after} {'paid' if paid else 'trial'}{' (first check started)' if first_now else ''}")
    if first_now:
        threading.Thread(target=weekly.first_paid_check, args=(project_id,), daemon=True).start()
    emailed = False
    if kind is not None and email:
        made = plan_mail.message(kind, language, site, project_id, before, after, None if first_now or kind == "ended" else next_check_at(after), first_now)
        try:
            mail.send(email, made)
            emailed = True
        except (OSError, smtplib.SMTPException) as error:
            print(f"admin: the plan email to the owner of {project_id} failed: {error!r}")
    return {"id": project_id, "plan": after, "paid": paid, "change": kind, "emailed": emailed, "language": language, "firstCheck": first_now}


@router.post("/projects/{project_id}/plan")
def set_plan(project_id: str, body: PlanChange, admin: str = Depends(current_admin)) -> Dict[str, Any]:
    """The admin page's plan control: `{plan}` one of start, business, agency, or trial to take the plan back."""
    return change_plan(project_id, body.plan, admin)
