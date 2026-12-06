"""A rerun: up to ten of a project's questions asked again now, on every assistant (the user, 30 Nov 2026: "make
it available for pro users daily one rerun"; asked, they chose one rerun a day of up to 10 questions, about $1.30
each, since a full Pro check is about $6-7).

Who: a project on Pro or Enterprise that is paid, and the team's own accounts (`TEAM_EMAILS`), whatever the plan.
How often: once a day a project, the day as in Tashkent; a rerun that got no answer doesn't count.

A rerun is a check of its own (`runs.kind` "rerun") that ends as `rerun_done`, never `done`: the report, the
data object, the digest, the actions and the emails go on counting the full checks alone, so ten questions never
stand for the whole project. A question's own page (`projects.report` with one question) counts it, so its newest
answers are the rerun's; the Overview shows the rerun beside the same questions in the last full check
(`latest`). Only the answers are asked and read: no brand questions, wrong facts, research or briefs.

With `FIRST_RUN_REPLAY=true` nobody is asked: the chosen questions' answers of the latest check are saved again.
"""

from __future__ import annotations

import datetime
import threading
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import select

from . import cache, engines, metrics, projects, slots
from .config import settings
from .db import Answer, Citation, Mention, Project, Run, SessionLocal, Slot, User, now
from .projects import ProjectError, brands_of, iso, prompts_of

# The questions one rerun may ask, and the plans that have it (the user's choice, 30 Nov 2026)
RERUN_MAX = 10
RERUN_PLANS = ("business", "agency")
KIND = "rerun"
# Its own end, so every query for the full checks (`status == "done"`) leaves it out
DONE = "rerun_done"
# The day a rerun is counted in: Tashkent's (UTC+5, no summer time)
DAY_OFFSET = datetime.timedelta(hours=5)


def _is_team(user: Optional[User]) -> bool:
    return bool(user and (user.email or "").lower() in settings.team_emails)


def _day_start(moment: datetime.datetime) -> datetime.datetime:
    """The start (UTC) of the Tashkent day `moment` (UTC) falls in."""
    local = moment + DAY_OFFSET
    return local.replace(hour=0, minute=0, second=0, microsecond=0) - DAY_OFFSET


def _today(db: Any, project: Project) -> Optional[Run]:
    """This Tashkent day's rerun that counts: one running, or one that got answers."""
    since = _day_start(now())
    runs = db.scalars(select(Run).where(Run.project_id == project.id, Run.kind == KIND, Run.collected_at >= since).order_by(Run.collected_at.desc()))
    return next((run for run in runs if run.status in ("running", "analyzing", DONE) and (run.status != DONE or run.answered > 0)), None)


def allowed(project: Project, user: Optional[User]) -> Optional[str]:
    """None when the project may rerun, else why not: `plan` (not Pro or Enterprise, paid), `no_assistant`."""
    if not (_is_team(user) or (project.paid and project.plan in RERUN_PLANS)):
        return "plan"
    if not (settings.engines or settings.first_run_replay):
        return "no_assistant"
    return None


def _asked_in(db: Any, project: Project, run: Run, prompt_ids: List[str], client_id: str, texts: Dict[str, str]) -> Tuple[List[Dict[str, Any]], Dict[str, str]]:
    """A check's answers to these questions, each naming the client or not, with its run and where it was asked from,
    and each question's words as the check asked it (else as it reads now)."""
    rows = list(db.scalars(select(Answer).where(Answer.run_id == run.id, Answer.prompt_id.in_(prompt_ids))))
    ids = [row.id for row in rows]
    named = {mention.answer_id for mention in db.scalars(select(Mention).where(Mention.answer_id.in_(ids), Mention.brand_id == client_id))} if ids else set()
    places = {slot.answer_id: slot.location for slot in db.scalars(select(Slot).where(Slot.run_id == run.id, Slot.answer_id.in_(ids)))} if ids else {}
    words = {**texts, **{prompt: text for prompt, (text, _) in projects.asked_words(db, project, run).items() if text}}
    return [{"id": row.id, "prompt_id": row.prompt_id, "engine": row.engine, "sample": row.sample, "named": row.id in named, "place": places.get(row.id)} for row in rows], words


def _first_each(answers: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """A check's first answer to each question on each assistant: a rerun asks each once, so it is compared with one."""
    first: Dict[Tuple[str, str], Dict[str, Any]] = {}
    for answer in sorted(answers, key=lambda answer: answer["sample"]):
        first.setdefault((answer["prompt_id"], answer["engine"]), answer)
    return list(first.values())


def _counts(answers: List[Dict[str, Any]]) -> Dict[str, int]:
    return {"answers": len(answers), "named": sum(1 for answer in answers if answer["named"])}


def latest(db: Any, project: Project, user: Optional[User]) -> Dict[str, Any]:
    """The newest rerun with each question beside the last full check, and whether one can be started now."""
    reason = allowed(project, user)
    today = _today(db, project)
    run = db.scalar(select(Run).where(Run.project_id == project.id, Run.kind == KIND).order_by(Run.collected_at.desc()).limit(1))
    body: Dict[str, Any] = {
        "max": RERUN_MAX,
        "canStart": reason is None and today is None,
        "reason": reason or ("used_today" if today is not None else None),
        # When the next one may start: tomorrow in Tashkent, once today's is used
        "nextAt": iso(_day_start(now()) + datetime.timedelta(days=1)) if today is not None else None,
        "rerun": None,
    }
    if run is None:
        return body
    asked: List[str] = list((run.method or {}).get("promptIds") or [])
    texts = {prompt.id: prompt.text for prompt in prompts_of(db, project.id)}
    languages = {prompt.id: prompt.language for prompt in prompts_of(db, project.id)}
    client_id = next(brand.id for brand in brands_of(db, project.id) if brand.own)
    full = db.scalar(select(Run).where(Run.project_id == project.id, Run.status == "done", Run.collected_at <= run.collected_at).order_by(Run.collected_at.desc()).limit(1))
    # Each question compared on the assistants both asked it on, in the same words, from the same place (the report's rule,
    # `metrics.match`): the rerun's answer beside the full check's first. The audit's backlog, 6 Dec 2026: a question
    # answered by ChatGPT in the check and by Gemini in the rerun read "0/1 → 1/1" side by side
    now_answers, now_words = _asked_in(db, project, run, asked, client_id, texts) if run.status == DONE else ([], {})
    then_answers, then_words = _asked_in(db, project, full, asked, client_id, texts) if full is not None else ([], {})
    then_answers = _first_each(then_answers)
    pairs, left, _ = metrics.match(
        metrics.asked_pairs(now_words, now_answers, {answer["id"]: answer["place"] for answer in now_answers}),
        metrics.asked_pairs(then_words, then_answers, {answer["id"]: answer["place"] for answer in then_answers}),
    )

    def row(prompt_id: str) -> Dict[str, Any]:
        mine = [answer for answer in now_answers if answer["prompt_id"] == prompt_id]
        shared = {pair for pair in pairs if pair[0] == prompt_id}
        words, words_then = now_words.get(prompt_id) or texts.get(prompt_id, ""), then_words.get(prompt_id)
        # Why it isn't compared: other words, another place, or no assistant answered it in both
        why = None if shared or not mine or full is None else "words" if words_then is not None and words_then != words else "place" if any(pair[0] == prompt_id for pair in left) else "engines"
        return {
            "promptId": prompt_id,
            "text": words,
            # The words the full check asked it in, when they were others
            "textBefore": words_then if words_then is not None and words_then != words else None,
            "language": languages.get(prompt_id, ""),
            "now": (_counts([answer for answer in mine if (prompt_id, answer["engine"]) in shared]) if shared else _counts(mine)) if run.status == DONE else None,
            "before": _counts([answer for answer in then_answers if (answer["prompt_id"], answer["engine"]) in shared]) if shared else None,
            "compared": bool(shared),
            "why": why,
        }

    body["rerun"] = {
        "id": run.id,
        "status": {DONE: "done"}.get(run.status, run.status),
        "answered": run.answered,
        "total": run.total,
        "collectedAt": iso(run.collected_at),
        "engines": (run.method or {}).get("engines") or [],
        "before": iso(full.collected_at) if full is not None else None,
        "questions": [row(prompt_id) for prompt_id in asked],
    }
    return body


def start(db: Any, project: Project, user: User, prompt_ids: Any) -> str:
    """Starts a rerun of these questions (tracked ones of the project, at most `RERUN_MAX`) and returns its id."""
    reason = allowed(project, user)
    if reason:
        raise ProjectError(403, f"rerun_{reason}")
    if _today(db, project) is not None:
        raise ProjectError(409, "rerun_used_today")
    tracked = {prompt.id: prompt for prompt in prompts_of(db, project.id) if prompt.archived_at is None}
    chosen = list(dict.fromkeys(str(value) for value in prompt_ids)) if isinstance(prompt_ids, list) else []
    if not chosen or len(chosen) > RERUN_MAX or any(prompt_id not in tracked for prompt_id in chosen):
        raise ProjectError(422, "rerun_questions")
    asked = list(settings.engines)
    jobs = [(prompt_id, engine) for prompt_id in chosen for engine in asked] if asked else []
    run = Run(
        project_id=project.id,
        kind=KIND,
        status="running",
        total=len(jobs) or len(chosen),
        method={"engine": " + ".join(engines.ENGINE_NAMES[engine] for engine in asked), "engines": asked, "model": "", "webSearch": True, "samples": 1, "promptIds": chosen},
        sources={},
    )
    db.add(run)
    db.flush()
    run_id = run.id
    threading.Thread(target=_work, args=(project.id, run_id, chosen), daemon=True).start()
    return run_id


def _work(project_id: str, run_id: str, chosen: List[str]) -> None:
    # Imported here: the weekly check imports the report's module, which this one is imported by
    from . import weekly

    with SessionLocal() as db:
        # The thread may start before the request's transaction is committed
        for _ in range(50):
            run = db.get(Run, run_id)
            if run is not None:
                break
            db.rollback()
            threading.Event().wait(0.1)
        if run is None:
            return
        project = db.get(Project, project_id)
        prompts = [prompt for prompt in prompts_of(db, project_id) if prompt.id in chosen]
        try:
            if settings.first_run_replay:
                run.answered = run.total = _replay(db, project, run, chosen)
                cost = 0.0
            else:
                jobs = weekly.jobs_of(prompts, list(settings.engines), 1)
                cost = weekly._collect(db, project, brands_of(db, project_id), run, jobs, slots.SlotLog(run_id=run_id, db=db), light=True)
            run.status = DONE if run.answered else "failed"
            run.error = None if run.answered else "no_answers"
            run.cost_usd, run.collected_at = round(cost, 4), now()
        except Exception as error:  # a rerun must never stay "running" for ever
            db.rollback()
            print(f"rerun: project {project_id} failed: {error!r}")
            run = db.get(Run, run_id)
            run.status, run.error = "failed", "internal"
        db.commit()
        cache.touch(project_id)
        print(f"rerun: project {project_id}: {run.status}, {run.answered}/{run.total} answers, ${run.cost_usd or 0:.2f}")


def _replay(db: Any, project: Project, run: Run, chosen: List[str]) -> int:
    """Development: the chosen questions' answers of the latest full check, saved again under this rerun."""
    last = db.scalar(select(Run).where(Run.project_id == project.id, Run.status == "done").order_by(Run.collected_at.desc()))
    if last is None:
        return 0
    saved = 0
    for old in list(db.scalars(select(Answer).where(Answer.run_id == last.id, Answer.prompt_id.in_(chosen)))):
        answer = Answer(run_id=run.id, prompt_id=old.prompt_id, sample=old.sample, engine=old.engine, model=old.model, text=old.text, searches=old.searches)
        db.add(answer)
        db.flush()
        saved += 1
        db.add_all(Mention(answer_id=answer.id, brand_id=mention.brand_id, name=mention.name, position=mention.position, tone=mention.tone, recommended=mention.recommended) for mention in db.scalars(select(Mention).where(Mention.answer_id == old.id)))
        db.add_all(Citation(answer_id=answer.id, url=citation.url, domain=citation.domain, title=citation.title) for citation in db.scalars(select(Citation).where(Citation.answer_id == old.id)))
    run.method = {**(run.method or {}), "model": (last.method or {}).get("model", "")}
    run.sources = last.sources
    return saved
