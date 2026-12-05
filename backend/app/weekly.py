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

    ask                each tracked question to every assistant with a key, `--runs` or `RUN_SAMPLES` times, a few at a
                       time; a question that fails is asked again twice, then left out
    read the answers   which businesses each names, in order, in what tone, and which it recommends
    one name each      the spellings of one business brought together, the tracked brands' among them
    the cited sites    their kind, and whether the most cited new ones name the client

The report then counts everything from the rows saved here (`projects.report`): a second check gives the
charts a line and every number its change.

With `FIRST_RUN_REPLAY=true` nobody is asked: the project's latest check is saved again as a new one, to try
the pages without a paid request.
"""

from __future__ import annotations

import argparse
import json
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import select

from . import alerts, billing, delivery, domains, engines, firstrun, fixes, places, projects, research, slots, website
from .config import settings
from .db import Answer, Brand, Citation, Mention, Project, Prompt, Run, SessionLocal, create_tables, now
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
        run = Run(project_id=project_id, kind="weekly", status="running", total=len(jobs), method={"engine": " + ".join(engines.ENGINE_NAMES[engine] for engine in asked), "model": "", "webSearch": True, "samples": runs}, sources={})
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
            run = db.get(Run, run_id)
            run.status, run.error = "failed", "internal"
        db.commit()
        if run.status == "failed":
            # The client gets no report this time: the team is told (24 Nov 2026)
            alerts.weekly_failed(project_id, run.error)
        if run.status == "done":
            # The sites nothing else types typed by the AI (a live check only), the cited pages read, the actions
            # brought in line, and in a live check the briefs written
            try:
                run.cost_usd = round((run.cost_usd or 0.0) + domains.classify(db, project, run), 4)
                db.commit()
                fixes.read_pages(project_id, run_id)
                # Why AI names others and not the client, before the actions, which take their missing facts from it
                if not settings.first_run_replay:
                    research.research(project_id, run_id)
                # The website read again and checked against what AI looks for (2 Dec 2026)
                website.analyse(project_id, run_id)
                db.expire_all()
                project = db.get(Project, project_id)
                fixes.sync(db, project)
                if not settings.first_run_replay:
                    fixes.write_briefs(db, project)
                db.commit()
            except Exception as error:  # the check itself is saved; its fixes can be made again
                db.rollback()
                print(f"weekly: project {project_id}: fixes failed: {error!r}")
            run = db.get(Run, run_id)
        delivered = delivery.deliver(project_id, run_id) if run.status == "done" else "no_report"
        print(f"weekly: project {project_id}: report {delivered}")
        return run_id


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


def _collect(db: Any, project: Project, brands: List[Brand], run: Run, jobs: List[Tuple[Prompt, str, int]], log: Optional[slots.SlotLog] = None, light: bool = False) -> float:
    """Asks the jobs, reads the answers and saves them under `run`, with what is known of the cited sites. `light` (a
    rerun, `app/rerun.py`): the answers alone, without the wrong facts and the brand questions. Returns the cost."""
    cost = 0.0
    client = next(brand for brand in brands if brand.own)
    answers: List[Dict[str, Any]] = []
    country = project.country or DEFAULT_COUNTRY
    # The slot log: every call written before anything is asked, and kept whatever happens to the check after
    planned = log.plan([{"prompt_id": prompt.id, "question": prompt.text, "language": prompt.language, "prompt_group": "discovery", "engine": engine, "run_index": sample, "location": slots.location(engine, *_place(country, prompt.location), live=True)} for prompt, engine, sample in jobs]) if log else [None] * len(jobs)
    slot_of = {(prompt.id, engine, sample): slot for (prompt, engine, sample), slot in zip(jobs, planned)}
    # Google's results page around each question searched for its AI Overview, overview or not, its first run's
    # (5 Dec 2026, the AI Overview advice): kept on the check
    google_pages: Dict[str, Dict[str, Any]] = {}
    db.commit()
    with ThreadPoolExecutor(max_workers=5) as pool:
        futures = {pool.submit(_ask, engine, prompt, country): (prompt, engine, sample) for prompt, engine, sample in jobs}
        for done, future in enumerate(as_completed(futures), start=1):
            prompt, engine, sample = futures[future]
            answer, attempts, reason, detail = future.result()
            slot = slot_of[(prompt.id, engine, sample)]
            if answer and answer.get("page") is not None and (prompt.id not in google_pages or sample == 1):
                google_pages[prompt.id] = {"overview": not engines.no_overview(answer) and bool(answer["text"].strip()), **answer["page"]}
            if answer and engines.no_overview(answer):
                # Google showed no AI Overview for this search: an outcome, paid for, not a failure
                cost += answer["usd"] or 0.0
                if log:
                    log.close(slot, "excluded", attempts=attempts, reason=engines.nothing_shown(engine), answer=answer)
            elif answer:
                answers.append({"prompt": prompt, "sample": sample, "slot": slot, **answer})
                cost += answer["usd"] or 0.0
                if log:
                    log.close(slot, "completed", attempts=attempts, answer=answer)
            elif log:
                log.close(slot, "failed", attempts=attempts, reason=reason, detail=detail)
            run.answered = len(answers)
            if done % 5 == 0:
                if log:
                    log.flush()
                db.commit()
    if log:
        log.flush()
    if google_pages:
        run.google = {"collected_at": projects.iso(run.collected_at or now()), "reasked": False, "questions": google_pages}
    if not answers:
        return cost

    run.status = "analyzing"
    db.commit()
    with ThreadPoolExecutor(max_workers=6) as pool:
        for answer, (read, usd) in zip(answers, pool.map(lambda answer: engines.read(READ_RULES, f"Question: {answer['prompt'].text}\n\nAnswer:\n{answer['text']}", "answer_reading", READ_SCHEMA), answers)):
            answer["businesses"] = read["businesses"]
            cost += usd

    # One name for each business; the tracked brands' names go in, so their spellings gather under them
    seen = sorted({business["name"].strip() for answer in answers for business in answer["businesses"] if business["name"].strip()} | {brand.name for brand in brands})
    groups, usd = engines.read(NAMES_RULES, json.dumps({"category": project.category, "city": project.city, "names": seen}, ensure_ascii=False), "name_groups", obj(groups=arr(obj(name=STR, spellings=arr(STR)))))
    cost += usd
    mapping: Dict[str, str] = {}
    for group in groups["groups"]:
        tracked = next((brand.name for brand in brands if brand.name in group["spellings"]), group["name"])
        mapping.update({spelling: tracked for spelling in group["spellings"]})

    def brand_of(name: str) -> Optional[Brand]:
        return next((brand for brand in brands if name.casefold() == brand.name.casefold() or web.names(name, [brand.name, *(brand.aliases or [])])), None)

    cited: Dict[str, Counter] = {}
    attached: Dict[str, str] = {}
    for answer in answers:
        row = Answer(run_id=run.id, prompt_id=answer["prompt"].id, sample=answer["sample"], engine=answer["engine"], model=answer["model"], text=answer["text"], searches=answer["searches"])
        db.add(row)
        db.flush()
        if answer["slot"]:
            attached[answer["slot"]] = row.id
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
        for citation in answer["citations"]:
            domain = web.domain_of(citation["url"])
            db.add(Citation(answer_id=row.id, url=citation["url"], domain=domain, title=citation.get("title")))
            cited.setdefault(domain, Counter())[citation["url"]] += 1

    # What is known about each cited site: from the checks before, and for the most cited new ones a look at the page
    known: Dict[str, Any] = {}
    for earlier in db.scalars(select(Run).where(Run.project_id == project.id, Run.status == "done").order_by(Run.collected_at)):
        known.update(earlier.sources or {})
    # A site's type is read from `domains` whenever the report is made (Phase 0 item 0.4): only what was found is kept
    sources = {domain: known.get(domain) or {"brandListed": False} for domain in cited}
    run.sources = sources
    if log:
        log.attach(attached)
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
    chosen = parser.parse_args()
    if chosen.runs is not None and (not chosen.project or not 1 <= chosen.runs <= RUNS_MAX):
        parser.error(f"--runs goes with --project, from 1 to {RUNS_MAX}")
    create_tables()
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
