"""The weekly check: every tracked question of a project asked again, and the answers read.

    python -m app.weekly                    the paid projects due today (the server's timer, every day at 01:00
                                            UTC): Standard on Mondays, Pro and Enterprise on Mondays and Thursdays
    python -m app.weekly --all              every paid project, whatever the day
    python -m app.weekly --project <id>     one project, by hand, paid or not
    python -m app.weekly --project <id> --runs 3
                                            the same, each question asked 3 times on each assistant: the paid First
                                            Audit (report spec §6.2; the user's decision, 21 Nov 2026: weekly checks
                                            stay at `RUN_SAMPLES`, 1). The planned answers and their likely cost are
                                            printed first
    python -m app.weekly --reread <run>     a check that failed "unread" (its answers kept, their reading failed):
                                            its answers read again, nobody asked again, and its report sent
    python -m app.weekly --resume <run>     a check that broke off while asking ("internal") or got no answer
                                            ("no_answers"): only the calls that didn't come asked, as they were
                                            planned, then every answer read and its report sent (6 Dec 2026)
                                            Both take a weekly check only (never a rerun), and only one process at a
                                            time: a second one leaves the check to the first

    ask                each tracked question to every assistant with a key, `--runs` or `RUN_SAMPLES` times, a few at a
                       time; a question that fails is asked again twice, then left out. Each answer is saved the
                       moment it comes, with the pages it cited and its slot, in one commit
    read the answers   which businesses each names, in order, in what tone, and which it recommends; a reading that
                       fails is asked again after a pause, and one that still fails ends the check "unread", its
                       answers kept (the audit's second review, 6 Dec 2026)
    one name each      the spellings of one business brought together, the tracked brands' among them
    the cited sites    their kind, and whether the most cited new ones name the client

The report then counts everything from the rows saved here (`projects.report`): a second check gives the
charts a line and every number its change.

With `FIRST_RUN_REPLAY=true` nobody is asked: the project's latest check is saved again as a new one, to try
the pages without a paid request.
"""

from __future__ import annotations

import argparse
import datetime
import json
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import delete, func, select, update

from . import alerts, billing, delivery, engines, firstrun, fixes, places, projects, slots
from .config import settings
from .db import Answer, Brand, Citation, Mention, Project, Prompt, Run, SessionLocal, Slot, create_tables, now
from .engines import web
from .firstrun import NAMES_RULES, READ_RULES, READ_SCHEMA, STR, arr, obj
from .projects import CHECK_DAYS, DEFAULT_COUNTRY, brands_of, prompts_of

ASK_TRIES = 3
def _place(country: str, city: str) -> Tuple[str, str, str]:
    """Where the search tool is told the customer is: the country, the city (the question's or project's, else
    the market's main city: Phase 0 item 0.7), the time zone."""
    return places.place(country, city)


def _ask(engine: str, prompt: Prompt, country: str) -> Tuple[Optional[Dict[str, Any]], int, Optional[str], Optional[str]]:
    """One question to one assistant, tried up to `ASK_TRIES` times. Returns the answer (None when every try
    failed), how many times it was asked, and for a failure its reason (`slots.REASONS`) and the error."""
    reason: Optional[str] = None
    detail: Optional[str] = None
    for attempt in range(ASK_TRIES):
        try:
            answer = engines.ask(engine, prompt.text, *_place(country, prompt.location), language=prompt.language)
            # Google showing no AI Overview is the search's outcome: never asked again
            if answer["text"].strip() or engines.no_overview(answer):
                return answer, attempt + 1, None, None
            reason, detail = "empty_answer", None
        except engines.EngineError as error:
            print(f"weekly: {engine} failed on prompt {prompt.id} (try {attempt + 1}): {error}")
            reason, detail = "error", str(error)
        time.sleep(3 * (attempt + 1))
    return None, ASK_TRIES, reason, detail


def _replay(db: Any, project: Project, run: Run) -> int:
    """Development: the latest check's answers again under this run. Returns how many."""
    last = db.scalar(select(Run).where(Run.project_id == project.id, Run.status == "done").order_by(Run.collected_at.desc()))
    if last is None:
        return 0
    tracked = {prompt.id for prompt in prompts_of(db, project.id) if prompt.archived_at is None}
    saved = 0
    for old in list(db.scalars(select(Answer).where(Answer.run_id == last.id))):
        if old.prompt_id not in tracked:
            continue
        answer = Answer(run_id=run.id, prompt_id=old.prompt_id, sample=old.sample, engine=old.engine, model=old.model, text=old.text, searches=old.searches)
        db.add(answer)
        db.flush()
        saved += 1
        db.add_all(Mention(answer_id=answer.id, brand_id=mention.brand_id, name=mention.name, position=mention.position, tone=mention.tone, recommended=mention.recommended) for mention in db.scalars(select(Mention).where(Mention.answer_id == old.id)))
        db.add_all(Citation(answer_id=answer.id, url=citation.url, domain=citation.domain, title=citation.title) for citation in db.scalars(select(Citation).where(Citation.answer_id == old.id)))
    run.method, run.sources, run.brand_view = last.method, last.sources, last.brand_view
    return saved


# The most runs a check may ask each question (report spec §6.2 asks 3 for the paid First Audit)
RUNS_MAX = 5


def runs_of(asked: Optional[int]) -> int:
    """How many times a check asks each question on each assistant: `--runs` when given, else `RUN_SAMPLES`,
    between 1 and `RUNS_MAX`."""
    return max(1, min(RUNS_MAX, asked if asked else settings.run_samples))


def jobs_of(prompts: List[Prompt], asked: List[str], runs: int) -> List[Tuple[Prompt, str, int]]:
    """Every call a check makes, as (question, assistant, run): each question on each assistant, `runs` times."""
    return [(prompt, engine, run) for prompt in prompts for engine in asked for run in range(1, runs + 1)]


def estimate(project_id: str, runs: int) -> Tuple[int, int, int, Optional[float]]:
    """A check's plan before it is made: its questions, its assistants, the answers it asks for, and what they
    are likely to cost at the project's last check's price an answer (None before any check)."""
    with SessionLocal() as db:
        prompts = [prompt for prompt in prompts_of(db, project_id) if prompt.archived_at is None]
        last = db.scalar(select(Run).where(Run.project_id == project_id, Run.status == "done", Run.answered > 0).order_by(Run.collected_at.desc()).limit(1))
    planned = len(prompts) * len(settings.engines) * runs
    each = (last.cost_usd or 0.0) / last.answered if last and last.answered and last.cost_usd else None
    return len(prompts), len(settings.engines), planned, round(each * planned, 2) if each is not None else None


def check(project_id: str, runs: Optional[int] = None) -> Optional[str]:
    """One project's check, each question asked `runs` times on each assistant (`runs_of`). Returns the run's
    id, or None when the project has nothing to ask."""
    runs = runs_of(runs)
    with SessionLocal() as db:
        project = db.get(Project, project_id)
        prompts = [prompt for prompt in prompts_of(db, project_id) if prompt.archived_at is None] if project else []
        asked = settings.engines
        if not project or not prompts or not (asked or settings.first_run_replay):
            return None
        brands = brands_of(db, project_id)
        jobs = jobs_of(prompts, asked, runs)
        run = Run(project_id=project_id, kind="weekly", status="running", total=len(jobs), method={"engine": " + ".join(engines.ENGINE_NAMES[engine] for engine in asked), "model": "", "webSearch": True, "samples": runs}, sources={}, moved_at=now())
        db.add(run)
        db.commit()
        run_id = run.id

        try:
            if settings.first_run_replay:
                # A replay asks nobody, so it logs no slot: its report rebuilds them from the answers (`wave`)
                run.answered = run.total = _replay(db, project, run)
                cost = 0.0
            else:
                cost = _collect(db, project, brands, run, jobs, slots.SlotLog(run_id=run_id, db=db))
            run.status, run.cost_usd, run.collected_at = ("done" if run.answered else "failed"), round(cost, 4), now()
            run.error = None if run.answered else "no_answers"
        except Exception as error:  # a run must never stay "running" for ever
            db.rollback()
            print(f"weekly: project {project_id} failed: {error!r}")
            _failed(db, run_id)
        db.commit()
        _after(db, project_id, run_id)
        return run_id


# A project that has just paid gets its first check at once (7 Dec 2026, the user's "First check after paying"): it waited
# for its plan's next check day, up to 6 days after paying for Standard with nothing new. Not when its next check is
# nearer than this: the timer asks it then
FIRST_PAID_GAP = datetime.timedelta(hours=12)


def first_paid_due(db: Any, project: Project) -> bool:
    """Whether a project that has just paid is checked now: where the timer checks paid projects (`WEEKLY_RUNS`), with an
    assistant to ask, never checked by its plan before (no weekly check with answers, none asking or reading: this is
    for the first paid check, not for coming back after a failed payment), and its next check day more than
    `FIRST_PAID_GAP` away."""
    if not (settings.weekly_runs and project.paid and settings.engines):
        return False
    before = db.scalar(select(func.count()).select_from(Run).where(Run.project_id == project.id, Run.kind == WEEKLY, (Run.answered > 0) | Run.status.in_(("running", "analyzing"))))
    return not before and projects.next_check_at(project.plan) - now() > FIRST_PAID_GAP


def first_paid_check(project_id: str) -> Optional[str]:
    """The first check of a project that has just paid, when `first_paid_due`: asked as the timer asks it (`check`), in
    the web process that took Stripe's webhook. Returns the run's id, or None when it isn't due. Never raises: a
    background step."""
    try:
        with SessionLocal() as db:
            project = db.get(Project, project_id)
            if project is None or not first_paid_due(db, project):
                return None
        print(f"weekly: project {project_id} has just paid: its first check starts now")
        return check(project_id)
    except Exception as error:  # a thread of the web process: never let it die silently
        print(f"weekly: project {project_id}: first paid check failed to start: {error!r}")
        return None


def _failed(db: Any, run_id: str) -> None:
    """A check that broke off, after its transaction was rolled back: "unread" when every answer had come and was saved
    and their reading failed (`reread` finishes it without asking anyone again), else "internal" (one that broke off
    while asking stays failed: its questions weren't all asked); what its calls cost, from its slots. The caller
    commits."""
    run = db.get(Run, run_id)
    kept = run.status == "analyzing" and (db.scalar(select(func.count()).select_from(Answer).where(Answer.run_id == run_id)) or 0) > 0
    run.status, run.error = "failed", ("unread" if kept else "internal")
    run.cost_usd = round(float(db.scalar(select(func.sum(Slot.cost_usd)).where(Slot.run_id == run_id)) or 0.0), 4)


def _after(db: Any, project_id: str, run_id: str) -> None:
    """What follows a check, done or failed: the team told of a failure, or the steps after it and its report."""
    run = db.get(Run, run_id)
    if run.status == "failed":
        # The client gets no report this time: the team is told (24 Nov 2026), with how to finish one whose answers were kept
        alerts.weekly_failed(project_id, run.error, run_id)
    if run.status == "done":
        # The sites' types, the cited pages, the research, the website, the actions and five briefs, each step on its
        # own (`fixes.after_check`); the check itself is saved whatever they do
        fixes.after_check(project_id, run_id)
        db.expire_all()
        run = db.get(Run, run_id)
    delivered = delivery.deliver(project_id, run_id) if run.status == "done" else "no_report"
    print(f"weekly: project {project_id}: report {delivered}")


def reread(run_id: str) -> Optional[str]:
    """Finishes a check whose answers were saved and whose reading failed (`unread`): its answers read again, nobody
    asked again, then what follows a check as `check` does (its brand questions asked, its report sent). Returns the
    check's status, None for no such check. `python -m app.weekly --reread <run>`."""
    with SessionLocal() as db:
        run = db.get(Run, run_id)
        if run is None or run.kind != WEEKLY or (run.status, run.error) != ("failed", "unread"):
            return run.status if run else None
        project = db.get(Project, run.project_id)
        brands = brands_of(db, project.id)
        answers = _saved(db, project, run)
        # Taken in one step: a second `--reread` at the same moment finds it taken and leaves it
        if not answers or not _claim(db, run, "analyzing"):
            return run.status
        # Nothing of a reading that broke off is kept, but a reading again starts from no businesses named all the same
        db.execute(delete(Mention).where(Mention.answer_id.in_([answer["row"].id for answer in answers])))
        db.commit()
        try:
            cost = _read(db, project, brands, run, answers, slots.SlotLog(run_id=run.id, db=db))
            run.status, run.cost_usd = "done", round((run.cost_usd or 0.0) + cost, 4)
        except Exception as error:
            db.rollback()
            print(f"weekly: check {run_id} not read again: {error!r}")
            _failed(db, run_id)
        db.commit()
        _after(db, project.id, run_id)
        db.expire_all()
        return db.get(Run, run_id).status


def _saved(db: Any, project: Project, run: Run) -> List[Dict[str, Any]]:
    """A check's saved answers as `_read` takes them: each with its row, its question in the words it was asked in
    (should it have been reworded since) and the pages it cited."""
    prompts = {prompt.id: prompt for prompt in prompts_of(db, project.id)}
    words = projects.asked_words(db, project, run)
    rows = [row for row in db.scalars(select(Answer).where(Answer.run_id == run.id)) if row.prompt_id in prompts]
    cited: Dict[str, List[Citation]] = {}
    for citation in db.scalars(select(Citation).where(Citation.answer_id.in_([row.id for row in rows])).order_by(Citation.id)):
        cited.setdefault(citation.answer_id, []).append(citation)
    return [
        {"row": row, "prompt": prompts[row.prompt_id], "question": words.get(row.prompt_id, (prompts[row.prompt_id].text, ""))[0], "sample": row.sample, "engine": row.engine, "model": row.model, "text": row.text, "searches": row.searches, "citations": [{"url": citation.url, "title": citation.title} for citation in cited.get(row.id, [])]}
        for row in rows
    ]


# The checks `reread` and `resume` finish: a weekly check's, never a rerun's (the audit's review of the resume, 6 Dec 2026:
# a rerun that broke off, given to `--resume`, ended "done" as a full check, its report issued and emailed). A rerun that
# failed isn't counted against the project's reruns, so another is started from the Overview
WEEKLY = "weekly"
# How long a check left "running" must stand still before `resume` takes it for stopped (`slots.stopped`)
STALE = slots.STALE
# How often a check being read marks itself alive (`_mark`)
MARK_EVERY = 60.0


def _claim(db: Any, run: Run, status: str) -> bool:
    """Takes the check for this process in one statement, as it was read (its status, its error, its process's mark),
    setting `status` and a fresh mark: a second resume of it at the same moment, or while this one reads its answers, finds
    it taken and leaves it (the audit's review of the resume, 6 Dec 2026: taking it moved nothing, so a second resume took
    a check being read for stopped, read it again and sent its report twice). Returns whether this process has it."""
    seen = Run.moved_at.is_(None) if run.moved_at is None else Run.moved_at == run.moved_at
    error = Run.error.is_(None) if run.error is None else Run.error == run.error
    taken = db.execute(update(Run).where(Run.id == run.id, Run.status == run.status, error, seen).values(status=status, error=None, moved_at=now()).execution_options(synchronize_session=False)).rowcount == 1
    db.commit()
    db.refresh(run)
    return taken


def _mark(db: Any, run_id: str) -> None:
    """The check's process says it is alive (`runs.moved_at`). Only where the session has nothing else to commit."""
    db.execute(update(Run).where(Run.id == run_id).values(moved_at=now()).execution_options(synchronize_session=False))
    db.commit()


def resume(run_id: str) -> Optional[str]:
    """Finishes a check that broke off while asking (`internal`), got no answer at all (`no_answers`) or was stopped with
    its process (left "running", `slots.stopped`), the audit's backlog of 6 Dec 2026: only its calls that didn't come are asked (its slots still planned, or failed after their
    tries), each in the words and from the place it was planned with; a call whose answer is saved is never asked again.
    Then every answer it saved is read, and what follows a check follows (its report sent). Returns the check's status,
    None for no such check. `python -m app.weekly --resume <run>`."""
    with SessionLocal() as db:
        run = db.get(Run, run_id)
        if run is None:
            return None
        broken = run.status == "failed" and run.error in ("internal", "no_answers")
        # A check whose process was stopped (the server restarted, the memory ran out) stays "running": resumed once none
        # of its calls and nothing of its process has moved for `STALE`, so a check still asking or reading (a resume's
        # too) is never asked or read twice; and taken in one step, so two resumes at once never both go on
        if run.kind != WEEKLY or not (broken or (run.status in ("running", "analyzing") and slots.stopped(db, run))) or not _claim(db, run, "running"):
            return run.status
        project = db.get(Project, run.project_id)
        brands = brands_of(db, project.id)
        prompts = {prompt.id: prompt for prompt in prompts_of(db, project.id)}
        saved = {(row.prompt_id, row.engine, row.sample) for row in db.scalars(select(Answer).where(Answer.run_id == run.id))}
        waiting = [
            slot
            for slot in db.scalars(select(Slot).where(Slot.run_id == run.id, Slot.prompt_group == "discovery", Slot.status.in_(("planned", "failed"))).order_by(Slot.created_at, Slot.id))
            if slot.prompt_id in prompts and (slot.prompt_id, slot.engine, slot.run_index) not in saved
        ]
        # As planned: its words, its language, its city (rows never added to the session)
        jobs = [
            (Prompt(id=slot.prompt_id, project_id=project.id, text=slot.question or prompts[slot.prompt_id].text, language=slot.language or prompts[slot.prompt_id].language, location=(slot.location or {}).get("city") or prompts[slot.prompt_id].location), slot.engine, slot.run_index)
            for slot in waiting
        ]
        try:
            log = slots.SlotLog(run_id=run.id, db=db)
            cost = _collect(db, project, brands, run, jobs, log, slot_ids=[slot.id for slot in waiting], read=False) if jobs else 0.0
            answers = _saved(db, project, run)
            run.answered = len(answers)
            if answers:
                db.execute(delete(Mention).where(Mention.answer_id.in_([answer["row"].id for answer in answers])))
                run.status = "analyzing"
                db.commit()
                cost += _read(db, project, brands, run, answers, log)
                run.status, run.error, run.collected_at = "done", None, now()
            else:
                run.status, run.error = "failed", "no_answers"
            run.cost_usd = round((run.cost_usd or 0.0) + cost, 4)
        except Exception as error:
            db.rollback()
            print(f"weekly: check {run_id} not resumed: {error!r}")
            _failed(db, run_id)
        db.commit()
        _after(db, project.id, run_id)
        db.expire_all()
        return db.get(Run, run_id).status


def _brand_view(project: Project, client: Brand, run: Run, log: Optional[slots.SlotLog] = None) -> float:
    """The project's brand questions, each asked to every assistant, as statements checked against the website
    as it is today. A part that fails is left out: the check itself stands. Returns the cost in US dollars."""
    questions = project.brand_questions or []
    if not questions:
        run.brand_view = []
        return 0.0
    country = project.country or DEFAULT_COUNTRY
    place = _place(country, project.city)
    asks = [(question, engine) for question in questions for engine in settings.engines]
    planned = log.plan([{"question": question["text"], "language": question["language"], "prompt_group": "branded", "engine": engine, "location": slots.location(engine, *place, live=True)} for question, engine in asks]) if log else [None] * len(asks)
    about_it: List[Dict[str, Any]] = []
    cost = 0.0
    with ThreadPoolExecutor(max_workers=5) as pool:
        futures = [(pool.submit(engines.ask, engine, question["text"], *place, language=question["language"]), engine, question, slot) for (question, engine), slot in zip(asks, planned)]
        for future, engine, question, slot in futures:
            try:
                answer = future.result()
            except engines.EngineError as error:
                print(f"weekly: {engine} failed on a brand question of project {project.id}: {error}")
                if log:
                    log.close(slot, "failed", reason="error", detail=str(error))
                continue
            if engines.no_overview(answer):
                cost += answer["usd"] or 0.0
                if log:
                    log.close(slot, "excluded", reason=engines.nothing_shown(engine), answer=answer)
            elif answer["text"].strip():
                about_it.append({"language": question["language"], "asked": question["text"], **answer})
                cost += answer["usd"] or 0.0
                if log:
                    log.close(slot, "completed", answer=answer)
            elif log:
                log.close(slot, "failed", reason="empty_answer", answer=answer)
    if log:
        log.flush()
    pages = web.read_site(client.domain, "ru") if about_it else []
    who = {"name": client.name, "category": project.category, "city": project.city, "country": country}
    views, usd = firstrun.brand_views_of(who, "\n\n".join(f"[{page['url']}]\n{page['text']}" for page in pages), about_it)
    run.brand_view = views
    return cost + usd


def _save_answer(db: Any, run: Run, prompt: Prompt, sample: int, answer: Dict[str, Any]) -> Answer:
    """One answer saved the moment it comes, with the pages it cited: what was paid for is kept whatever happens to its
    reading (the audit's second review, 6 Dec 2026: one reading that failed rolled the whole check back, its answers
    lost while the slot log said they had come)."""
    row = Answer(run_id=run.id, prompt_id=prompt.id, sample=sample, engine=answer["engine"], model=answer["model"], text=answer["text"], searches=answer["searches"])
    db.add(row)
    db.flush()
    db.add_all(Citation(answer_id=row.id, url=citation["url"], domain=web.domain_of(citation["url"]), title=citation.get("title")) for citation in answer["citations"])
    return row


def _collect(db: Any, project: Project, brands: List[Brand], run: Run, jobs: List[Tuple[Prompt, str, int]], log: Optional[slots.SlotLog] = None, light: bool = False, slot_ids: Optional[List[str]] = None, read: bool = True) -> float:
    """Asks the jobs, saves each answer under `run` as it comes, then reads them (`_read`). `light` (a rerun,
    `app/rerun.py`): the answers alone, without the wrong facts and the brand questions. `slot_ids` (`resume`): the
    check's own slots for these jobs, planned before; `read` False: the answers saved and not read. Returns the cost."""
    cost = 0.0
    answers: List[Dict[str, Any]] = []
    country = project.country or DEFAULT_COUNTRY
    # The slot log: every call written before anything is asked, and kept whatever happens to the check after
    planned = slot_ids if slot_ids is not None else log.plan([{"prompt_id": prompt.id, "question": prompt.text, "language": prompt.language, "prompt_group": "discovery", "engine": engine, "run_index": sample, "location": slots.location(engine, *_place(country, prompt.location), live=True)} for prompt, engine, sample in jobs]) if log else [None] * len(jobs)
    slot_of = {(prompt.id, engine, sample): slot for (prompt, engine, sample), slot in zip(jobs, planned)}
    # Google's results page around each question searched for its AI Overview, overview or not, its first run's
    # (5 Dec 2026, the AI Overview advice): kept on the check as each comes, so a check resumed keeps those it had
    google_pages: Dict[str, Dict[str, Any]] = dict((run.google or {}).get("questions") or {})
    db.commit()
    with ThreadPoolExecutor(max_workers=5) as pool:
        futures = {pool.submit(_ask, engine, prompt, country): (prompt, engine, sample) for prompt, engine, sample in jobs}
        for future in as_completed(futures):
            prompt, engine, sample = futures[future]
            answer, attempts, reason, detail = future.result()
            slot = slot_of[(prompt.id, engine, sample)]
            if answer and answer.get("page") is not None and (prompt.id not in google_pages or sample == 1):
                google_pages[prompt.id] = {"overview": not engines.no_overview(answer) and bool(answer["text"].strip()), **answer["page"]}
                run.google = {"collected_at": projects.iso(run.collected_at or now()), "reasked": False, "questions": dict(google_pages)}
            if answer and engines.no_overview(answer):
                # Google showed no AI Overview for this search: an outcome, paid for, not a failure
                cost += answer["usd"] or 0.0
                if log:
                    log.close(slot, "excluded", attempts=attempts, reason=engines.nothing_shown(engine), answer=answer)
            elif answer:
                row = _save_answer(db, run, prompt, sample, answer)
                answers.append({"prompt": prompt, "question": prompt.text, "sample": sample, "row": row, **answer})
                cost += answer["usd"] or 0.0
                if log:
                    log.close(slot, "completed", attempts=attempts, answer=answer, answer_id=row.id)
            elif log:
                log.close(slot, "failed", attempts=attempts, reason=reason, detail=detail)
            run.answered = len(answers)
            # Each call's outcome kept the moment it comes, an answer with its cited pages and its slot in one commit (the
            # audit's backlog, 6 Dec 2026: committed five at a time, a save that failed took the answer before it with it,
            # paid for and gone)
            if log:
                log.flush()
            db.commit()
    if log:
        log.flush()
    if not read or not answers:
        return cost

    run.status = "analyzing"
    db.commit()
    return cost + _read(db, project, brands, run, answers, log, light)


def _read(db: Any, project: Project, brands: List[Brand], run: Run, answers: List[Dict[str, Any]], log: Optional[slots.SlotLog] = None, light: bool = False) -> float:
    """Reads a check's saved answers (each with its `row`, `prompt`, the `question` as asked, its text and citations):
    which businesses each names, in order and tone, one name for each business, the client where only the text holds
    its name, what is known of the cited sites; for a full check (not `light`) the wrong facts and the brand questions.
    A reading that fails is asked again after a pause (`engines.read_again`); one that still fails raises, the answers
    staying saved for `reread`. Returns the cost."""
    cost = 0.0
    client = next(brand for brand in brands if brand.own)
    # Its process marks it alive as it reads (every caller has just committed, so the mark commits nothing else): a resume
    # never takes a check being read for stopped
    _mark(db, run.id)
    marked = time.monotonic()
    with ThreadPoolExecutor(max_workers=6) as pool:
        for answer, (read, usd) in zip(answers, pool.map(lambda answer: engines.read_again(READ_RULES, f"Question: {answer['question']}\n\nAnswer:\n{answer['text']}", "answer_reading", READ_SCHEMA), answers)):
            answer["businesses"] = read["businesses"]
            cost += usd
            if time.monotonic() - marked > MARK_EVERY:
                _mark(db, run.id)
                marked = time.monotonic()

    # One name for each business; the tracked brands' names go in, so their spellings gather under them
    seen = sorted({business["name"].strip() for answer in answers for business in answer["businesses"] if business["name"].strip()} | {brand.name for brand in brands})
    groups, usd = engines.read_again(NAMES_RULES, json.dumps({"category": project.category, "city": project.city, "names": seen}, ensure_ascii=False), "name_groups", obj(groups=arr(obj(name=STR, spellings=arr(STR)))))
    cost += usd
    mapping: Dict[str, str] = {}
    for group in groups["groups"]:
        tracked = next((brand.name for brand in brands if brand.name in group["spellings"]), group["name"])
        mapping.update({spelling: tracked for spelling in group["spellings"]})

    def brand_of(name: str) -> Optional[Brand]:
        return next((brand for brand in brands if name.casefold() == brand.name.casefold() or web.names(name, [brand.name, *(brand.aliases or [])])), None)

    cited: Dict[str, Counter] = {}
    for answer in answers:
        row = answer["row"]
        mentions: List[Mention] = []
        for business in answer["businesses"]:
            written = mapping.get(business["name"].strip(), business["name"].strip())
            brand = brand_of(written)
            name = brand.name if brand else written
            if name and all(name.casefold() != mention.name.casefold() for mention in mentions):
                mentions.append(Mention(answer_id=row.id, brand_id=brand.id if brand else None, name=name, position=len(mentions) + 1, tone=business["tone"], recommended=business["recommended"]))
        # The client added when only the text holds its name
        if all(mention.brand_id != client.id for mention in mentions) and web.names(answer["text"], [client.name, *(client.aliases or [])]):
            mentions.append(Mention(answer_id=row.id, brand_id=client.id, name=client.name, position=len(mentions) + 1, tone="neutral", recommended=False))
        db.add_all(mentions)
        answer["names_client"] = any(mention.brand_id == client.id for mention in mentions)
        # The pages it cited were saved with it (`_save_answer`)
        for citation in answer["citations"]:
            cited.setdefault(web.domain_of(citation["url"]), Counter())[citation["url"]] += 1

    # What is known about each cited site: from the checks before, and for the most cited new ones a look at the page
    known: Dict[str, Any] = {}
    for earlier in db.scalars(select(Run).where(Run.project_id == project.id, Run.status == "done").order_by(Run.collected_at)):
        known.update(earlier.sources or {})
    # A site's type is read from `domains` whenever the report is made (Phase 0 item 0.4): only what was found is kept
    sources = {domain: known.get(domain) or {"brandListed": False} for domain in cited}
    run.sources = sources
    if not light:
        cost += fixes.check_facts(db, project, run, answers)
        cost += _brand_view(project, client, run, log)
    run.method = {**run.method, "model": ", ".join(sorted({answer["model"] for answer in answers}))}
    return cost


def main() -> None:
    parser = argparse.ArgumentParser(description="The weekly check")
    parser.add_argument("--project", help="one project's id, paid or not")
    parser.add_argument("--all", action="store_true", help="every paid project, whatever the day")
    parser.add_argument("--runs", type=int, help=f"with --project: each question asked this many times on each assistant (1 to {RUNS_MAX})")
    parser.add_argument("--reread", metavar="RUN", help="a check whose answers were kept when reading them failed: read them again and finish it, nobody asked again")
    parser.add_argument("--resume", metavar="RUN", help="a check that broke off while asking, or got no answer: ask only the calls that didn't come, then read every answer and finish it")
    chosen = parser.parse_args()
    if chosen.runs is not None and (not chosen.project or not 1 <= chosen.runs <= RUNS_MAX):
        parser.error(f"--runs goes with --project, from 1 to {RUNS_MAX}")
    create_tables()
    for given, finish in ((chosen.reread, reread), (chosen.resume, resume)):
        if given:
            status = finish(given)
            with SessionLocal() as db:
                run = db.get(Run, given)
            rerun_note = " (a rerun, not a weekly check: nothing done; one that failed isn't counted, so the owner starts another from the Overview)" if run is not None and run.kind != WEEKLY else ""
            print(f"check {given}: {status or 'no such check'}{rerun_note}")
            return
    today = now().weekday()
    with SessionLocal() as db:
        # A project paying through Stripe is read again from Stripe first (`billing.refresh`): a missed webhook must
        # neither keep checking one that stopped paying nor skip one that paid
        for project in db.scalars(select(Project).where(Project.stripe_subscription_id.is_not(None))):
            billing.refresh(db, project)
        db.commit()
        paid = list(db.scalars(select(Project).where(Project.paid.is_(True)).order_by(Project.created_at)))
        ids = [chosen.project] if chosen.project else [project.id for project in paid if chosen.all or today in CHECK_DAYS.get(project.plan, [0])]
    for project_id in ids:
        started = time.time()
        if chosen.runs:
            questions, assistants, planned, usd = estimate(project_id, runs_of(chosen.runs))
            cost = f", about ${usd:.2f} at the last check's price an answer" if usd is not None else ""
            print(f"project {project_id}: {questions} questions × {assistants} assistants × {runs_of(chosen.runs)} runs = {planned} answers planned{cost}")
        run_id = check(project_id, chosen.runs)
        with SessionLocal() as db:
            run = db.get(Run, run_id) if run_id else None
            print(f"project {project_id}: " + (f"{run.status}, {run.answered}/{run.total} answers, ${run.cost_usd or 0:.2f}, {time.time() - started:.0f}s" if run else "nothing to ask"))


if __name__ == "__main__":
    main()
