"""What we do by hand until billing exists: see the accounts' projects, and switch a plan on or off.

    python -m app.admin list                                 every project: id, account, brand, plan, paid or trial
    python -m app.admin plan <project id> <plan>             the plan paid from now: start (Standard), business (Pro), agency (Enterprise)
    python -m app.admin plan <project id> <plan> --trial     the plan's limits without payment: no further checks

The cited sites' types (report spec §4.6, §8: the founder classifies what nothing else types):

    python -m app.admin domains                              each project's latest check: its sites still unclassified
    python -m app.admin domain <domain> <type>               a site typed by hand for every project (`founder-reviewed`)
        [--project <id>]                                     ... for one project only
        [--route <listing_page|form|editor_contact> <url>]   ... with the way onto it, which a "get listed" action needs
    python -m app.admin classify <project id>                the AI types the latest check's unknown sites (a paid call, under a cent)

The website's audit and the actions (23 Nov 2026: the SEO audit's checks came after most projects were made):

    python -m app.admin audit <project id>                   the website read and checked again, the actions brought in
                                                             line and the pages to write given briefs (no assistant asked)
    python -m app.admin research <project id>                why AI names others and not the client, on the latest check
                                                             (report spec §4.5; the reading model, a few cents), then the
                                                             actions brought in line and the briefs written
    python -m app.admin website <project id>                 the website read as AI's crawlers read it, what AI looks for in
                                                             the field and what to change, on the latest check (2 Dec 2026;
                                                             the reading model, a few cents)
    python -m app.admin recheck <project id>                 the website read again by rule alone, no model asked (6 Dec
                                                             2026): its pages, their language and problems, what to change,
                                                             and the site checks behind the actions judged again on every
                                                             page read; what AI looks for stays as the check kept it; the
                                                             pages AI cited read again (a page that can't be read is "not
                                                             read"); then the actions brought in line (free)
    python -m app.admin google <project id>                  Google's results page (its ranks and Google Maps block) around
                                                             each question the latest full check searched for its AI
                                                             Overview, searched again and kept on the check (5 Dec 2026;
                                                             DataForSEO, about $0.004 a question), then the actions
    python -m app.admin briefs <project id>                  every page to write given its brief, not five as a check
                                                             does (24 Nov 2026; the writing model, about a cent a page)
    python -m app.admin after <project id>                   the steps after a check run again on the latest one: the
                                                             sites' types, the cited pages, the research, the website,
                                                             the actions and five briefs (5 Dec 2026: a step that broke
                                                             stopped the rest; the reading and writing models, cents)
    python -m app.admin brandview <project id>               the first check's brand answers checked again against the
                                                             website read now (5 Dec 2026: a reading that cut the
                                                             site's footer read its address as missing; the writing
                                                             model, about half a cent an answer), then the wrong facts
    python -m app.admin translate <project id | all>         the questions, brand questions and topics not translated yet
                                                             put into Uzbek, Russian and English, so the report reads in
                                                             its reader's language (6 Dec 2026; the reading model, about
                                                             a cent a project); a check does it by itself after

A check's report as it was issued (6 Dec 2026, `fixes.issue`): a check keeps its tracked competitors, questions, wrong
facts and plan once its plan is made, and every report of it reads them there. Each command above that changes the
latest check (classify, audit, research, google, website, recheck, after, brandview, briefs) reads the project as it
now stands and issues that report again:

    python -m app.admin issue all                            every finished check with nothing kept yet (those made before
                                                             6 Dec 2026) kept as its report now reads (free)
    python -m app.admin issue <project id>                   the latest check's report issued again as the project now
                                                             stands: its competitors, questions and plan (free)

The admin page (25 Nov 2026, `app/superadmin.py`):

    python -m app.admin password                             asks for its password twice (not shown) and prints the
                                                             ADMIN_PASSWORD_HASH line for the server's .env
    python -m app.admin unlock                               opens its login again after too many wrong ones

Types: client_managed, directory, media, ugc, telegram, reference, platform_docs, competitor_site, unclassified.
The pages keep a report two minutes (`app/cache.py`): a site typed here shows within that.

A paid project is checked on its plan's days by the timer (`app/weekly.py`).
"""

from __future__ import annotations

import sys
from typing import Any, Optional

from sqlalchemy import delete, select

from . import cache, domains, firstrun, fixes, overview, projects, research, superadmin, translate, website
from .db import Action, Brand, FirstRun, LimitHit, Project, Run, SessionLocal, User, create_tables
from .projects import PLAN_LIMITS


def _option(arguments: list, name: str, count: int = 1) -> Optional[list]:
    """The values after `--name`, or None when it isn't given."""
    if name not in arguments:
        return None
    at = arguments.index(name)
    values = arguments[at + 1 : at + 1 + count]
    if len(values) != count:
        sys.exit(__doc__)
    return values


def _latest(db: Any, project: Project) -> Optional[Run]:
    return db.scalar(select(Run).where(Run.project_id == project.id, Run.status == "done").order_by(Run.collected_at.desc()).limit(1))


# The commands that revise the latest check: its report is read as the project now stands while they work, then issued
# again (`fixes.issue`), so what they change reaches it
REVISING = ("classify", "audit", "research", "google", "website", "recheck", "after", "brandview", "briefs")


def _thaw(project_id: str) -> Optional[str]:
    """The project's latest check read as the project stands (its issued report put aside); its id, None for none."""
    with SessionLocal() as db:
        project = db.get(Project, project_id)
        run = _latest(db, project) if project else None
        if run is None:
            return None
        run.issued = None
        db.commit()
        return run.id


def _reissue(project_id: str, run_id: str) -> None:
    with SessionLocal() as db:
        project, run = db.get(Project, project_id), db.get(Run, run_id)
        if project and run and run.status == "done":
            fixes.issue(db, project, run)
            db.commit()
    cache.touch(project_id)


def _password_line() -> str:
    """The admin page's password, typed twice and never shown, as the line the server's `.env` keeps: its hash only."""
    import getpass

    first = getpass.getpass("The admin page's password: ")
    if len(first) < 8:
        sys.exit("At least 8 characters")
    if getpass.getpass("Again: ") != first:
        sys.exit("The two differ")
    return f"ADMIN_PASSWORD_HASH={superadmin.hash_password(first)}"


def main(arguments: list) -> None:
    if arguments == ["password"]:
        print(_password_line())
        return
    create_tables()
    thawed = _thaw(arguments[1]) if len(arguments) == 2 and arguments[0] in REVISING else None
    try:
        _commands(arguments)
    finally:
        # Issued again even when the command stopped: the report reads what the check now holds
        if thawed:
            _reissue(arguments[1], thawed)


def _commands(arguments: list) -> None:
    with SessionLocal() as db:
        if arguments[:1] == ["list"]:
            for project in db.scalars(select(Project).order_by(Project.created_at)):
                owner = db.get(User, project.user_id)
                brand = db.scalar(select(Brand).where(Brand.project_id == project.id, Brand.own.is_(True)))
                print(f"{project.id}  {owner.email if owner else '?':32}  {brand.name if brand else '?':32}  {project.plan:9} {'paid' if project.paid else 'trial'}")
        elif arguments[:1] == ["plan"] and len(arguments) >= 3 and arguments[2] in PLAN_LIMITS:
            project = db.get(Project, arguments[1])
            if project is None:
                sys.exit("No such project")
            project.plan, project.paid = arguments[2], "--trial" not in arguments
            db.commit()
            print(f"{project.id}: {project.plan}, {'paid' if project.paid else 'trial'}")
        elif arguments[:1] == ["domains"]:
            for project in db.scalars(select(Project).order_by(Project.created_at)):
                run = _latest(db, project)
                if run is None:
                    continue
                sites = projects.report(db, project, run_id=run.id)["topSources"]
                left = [site for site in sites if site["domainType"] == "unclassified"]
                print(f"{project.id}: {len(left)} of {len(sites)} sites unclassified")
                for site in left:
                    print(f"    {site['domain']:40} cited by {site['count']}")
        elif arguments[:1] == ["domain"] and len(arguments) >= 3 and arguments[2] in domains.TYPES and arguments[2] != "client_owned":
            only = _option(arguments, "--project")
            route = _option(arguments, "--route", 2)
            if route and route[0] not in domains.ROUTES:
                sys.exit(__doc__)
            if only and db.get(Project, only[0]) is None:
                sys.exit("No such project")
            row = domains.set_by_hand(db, arguments[1], arguments[2], only[0] if only else None, {"how": route[0], "url": route[1]} if route else None)
            db.commit()
            print(f"{row.domain}: {row.type}{' with ' + route[0] + ' ' + route[1] if route else ''}, for {only[0] if only else 'every project'}")
        elif arguments[:1] == ["classify"] and len(arguments) == 2:
            project = db.get(Project, arguments[1])
            run = _latest(db, project) if project else None
            if run is None:
                sys.exit("No such project, or no check yet")
            usd = domains.classify(db, project, run)
            run.cost_usd = round((run.cost_usd or 0.0) + usd, 4)
            db.commit()
            print(f"{project.id}: the latest check's unknown sites typed, ${usd:.4f}")
        elif arguments[:1] == ["audit"] and len(arguments) == 2:
            project = db.get(Project, arguments[1])
            if project is None:
                sys.exit("No such project")
            own = db.scalar(select(Brand).where(Brand.project_id == project.id, Brand.own.is_(True)))
            languages = firstrun.languages_for(project.country or "UZ")
            pages = firstrun.web.read_site(own.domain, "en" if languages == ["en"] else "ru")
            if not pages:
                sys.exit(f"{own.domain} could not be read")
            project.site_checks = firstrun.audit(pages, languages)
            fixes.sync(db, project)
            db.commit()
            fixes.write_briefs(db, project)
            db.commit()
            cache.touch(project.id)
            failed = [check["check"] for check in project.site_checks if not check["passed"]]
            print(f"{project.id}: {len(project.site_checks)} checks, failed: {', '.join(failed) or 'none'}; {len(fixes.listed(db, project))} actions")
        elif arguments[:1] == ["research"] and len(arguments) == 2:
            project = db.get(Project, arguments[1])
            run = _latest(db, project) if project else None
            if run is None:
                sys.exit("No such project, or no check yet")
            project_id, run_id = project.id, run.id
            db.commit()
            kept = research.research(project_id, run_id)
            if kept is None:
                sys.exit("The research failed: see the lines above")
            db.expire_all()
            project = db.get(Project, project_id)
            fixes.sync(db, project)
            db.commit()
            fixes.write_briefs(db, project)
            db.commit()
            cache.touch(project_id)
            statuses = ", ".join(f"{status} {sum(item['status'] == status for item in kept['items'])}" for status in ("compared", "no_page", "unreadable", "failed"))
            print(f"{project_id}: {len(kept['items'])} questions researched ({statuses}), ${kept['cost']:.4f}")
        elif arguments[:1] == ["google"] and len(arguments) == 2:
            project = db.get(Project, arguments[1])
            # The latest full check: a rerun asks a few questions again and isn't the project's check
            run = db.scalar(select(Run).where(Run.project_id == project.id, Run.status == "done", Run.kind != "rerun").order_by(Run.collected_at.desc()).limit(1)) if project else None
            if run is None:
                sys.exit("No such project, or no check yet")
            project_id, run_id = project.id, run.id
            db.commit()
            kept = overview.reask(project_id, run_id)
            if kept is None:
                sys.exit("Google wasn't searched: see the lines above")
            db.expire_all()
            project = db.get(Project, project_id)
            fixes.sync(db, project)
            db.commit()
            print(f"{project_id}: {kept['searched']} searches, {kept['overviews']} with an AI Overview, ${kept['cost']:.4f}")
        elif arguments[:1] == ["website"] and len(arguments) == 2:
            project = db.get(Project, arguments[1])
            run = _latest(db, project) if project else None
            if run is None:
                sys.exit("No such project, or no check yet")
            project_id, run_id = project.id, run.id
            db.commit()
            kept = website.analyse(project_id, run_id)
            if kept is None:
                sys.exit("The website wasn't read: see the lines above")
            print(f"{project_id}: {len(kept['pages'])} pages, {len(kept['criteria'])} criteria ({kept['criteriaStatus']}), {len(kept['changes'])} changes, ${kept['cost']:.4f}")
        elif arguments[:1] == ["recheck"] and len(arguments) == 2:
            project = db.get(Project, arguments[1])
            run = _latest(db, project) if project else None
            if run is None:
                sys.exit("No such project, or no check yet")
            project_id, run_id = project.id, run.id
            before = {action["id"] for action in fixes.listed(db, project)}
            db.commit()
            kept = website.recheck(project_id, run_id)
            if kept is None:
                sys.exit("Nothing to read again: the latest check has no website reading (python -m app.admin website)")
            # The pages AI cited, read again by the rule of 6 Dec 2026 (one per site first; a login screen is not read)
            fixes.read_pages(project_id, run_id, again=True)
            db.expire_all()
            project = db.get(Project, project_id)
            fixes.sync(db, project)
            db.commit()
            cache.touch(project_id)
            after = fixes.listed(db, project)
            failed = [check["check"] for check in project.site_checks or [] if not check["passed"]]
            cited = projects.report(db, project, run_id=run_id)["topSources"]
            placeable = [source for source in cited if source["domainType"] in domains.PLACEABLE]
            unread = [source["domain"] for source in placeable if not source["checked"]]
            print(f"{project_id}: {len(kept['pages'])} pages, {len(kept['changes'])} changes; site checks failed: {', '.join(failed) or 'none'}; cited sites read {len(placeable) - len(unread)} of {len(placeable)} (not read: {', '.join(unread) or 'none'}); actions {len(before)} -> {len(after)}, $0")
        elif arguments[:1] == ["after"] and len(arguments) == 2:
            project = db.get(Project, arguments[1])
            run = _latest(db, project) if project else None
            if run is None:
                sys.exit("No such project, or no check yet")
            project_id, run_id = project.id, run.id
            db.commit()
            fixes.after_check(project_id, run_id)
            db.expire_all()
            run = db.get(Run, run_id)
            print(f"{project_id}: research {'kept' if run.research else 'none'}, website {'kept' if run.website else 'none'}, {len(fixes.listed(db, db.get(Project, project_id)))} actions, ${run.cost_usd or 0:.4f} the check in all")
        elif arguments[:1] == ["brandview"] and len(arguments) == 2:
            project = db.get(Project, arguments[1])
            run = _latest(db, project) if project else None
            first = db.get(FirstRun, project.first_run_id) if project and project.first_run_id else None
            # Only a first check keeps its brand answers' words (`first_runs.raw`); a weekly one keeps what was read
            if run is None or run.kind != "first" or first is None:
                sys.exit("No such project, or its latest check isn't its first: only a first check keeps its brand answers")
            client = next(brand for brand in projects.brands_of(db, project.id) if brand.own)
            asked = [answer for answer in (first.raw or {}).get("brandAnswers") or [] if any(projects._same(answer["asked"], question["text"]) for question in project.brand_questions or [])]
            country = project.country or projects.DEFAULT_COUNTRY
            pages = firstrun.web.read_site(client.domain, "en" if firstrun.languages_for(country) == ["en"] else "ru") if client.domain else []
            site = "\n\n".join(f"[{page['url']}]\n{page['text']}" for page in pages)[:40_000]
            if not asked or not site:
                sys.exit("No brand answer kept, or the website gave nothing now")
            who = {"name": client.name, "category": project.category, "city": project.city, "country": country}
            views, usd = firstrun.brand_views_of(who, site, asked)
            if not views:
                sys.exit("No brand answer was read: see the lines above")
            run.brand_view = views
            run.cost_usd = round((run.cost_usd or 0.0) + usd, 4)
            # The wrong facts follow (`fixes.brand_facts`, inside `sync`)
            fixes.sync(db, project)
            db.commit()
            cache.touch(project.id)
            checks = [statement["check"] for view in views for statement in view.get("statements") or []]
            print(f"{project.id}: {len(views)} brand answers read again; " + ", ".join(f"{check} {checks.count(check)}" for check in dict.fromkeys(checks)) + f"; ${usd:.4f}")
        elif arguments[:1] == ["briefs"] and len(arguments) == 2:
            project = db.get(Project, arguments[1])
            if project is None:
                sys.exit("No such project")
            fixes.write_briefs(db, project, limit=None)
            db.commit()
            cache.touch(project.id)
            pages = [action for action in db.scalars(select(Action).where(Action.project_id == project.id, Action.kind == "content")) if action.status in ("new", "in_progress")]
            print(f"{project.id}: {sum(bool((action.details or {}).get('brief')) for action in pages)} of {len(pages)} pages to write have a brief")
        elif arguments[:1] == ["translate"] and len(arguments) == 2:
            chosen = list(db.scalars(select(Project).order_by(Project.created_at))) if arguments[1] == "all" else [db.get(Project, arguments[1])]
            if not chosen or chosen[0] is None:
                sys.exit("No such project")
            total = 0.0
            for project in chosen:
                usd = translate.translate(db, project)
                db.commit()
                if usd:
                    cache.touch(project.id)
                total += usd
                left = translate.missing(project, translate.texts_of(db, project))
                print(f"{project.id}: {len(project.translations or {})} texts in three languages, {len(left)} not; ${usd:.4f}")
            print(f"${total:.4f} in all")
        elif arguments[:1] == ["issue"] and len(arguments) == 2:
            if arguments[1] == "all":
                kept = 0
                for project in db.scalars(select(Project).order_by(Project.created_at)):
                    for run in db.scalars(select(Run).where(Run.project_id == project.id, Run.status == "done").order_by(Run.collected_at)):
                        if not isinstance(run.issued, dict):
                            fixes.issue(db, project, run)
                            kept += 1
                    db.commit()
                    cache.touch(project.id)
                print(f"{kept} checks' reports kept as they now read")
            else:
                project = db.get(Project, arguments[1])
                run = _latest(db, project) if project else None
                if run is None:
                    sys.exit("No such project, or no check yet")
                fixes.issue(db, project, run)
                db.commit()
                cache.touch(project.id)
                kept = run.issued
                print(f"{project.id}: the report of {run.collected_at:%d %b %Y} issued again: {len(kept['brands']) - 1} competitors, {len(kept['prompts'])} questions, {len(kept['wrongFacts'])} wrong facts, {len(kept['actions'])} actions")
        elif arguments == ["unlock"]:
            gone = db.execute(delete(LimitHit).where(LimitHit.kind == superadmin.FAIL)).rowcount
            db.commit()
            print(f"The admin login is open again ({gone} wrong logins forgotten)")
        else:
            sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
