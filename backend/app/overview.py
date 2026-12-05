"""Google's AI Overview, read as advice (5 Dec 2026, the user's 30 Nov point 5: "SEO recommendations for AI Overview,
AI Overview shown, why the AI is choosing for competitors"; chosen on 5 Dec: "Numbers, then actions", "Keep, and re-ask
the test", "Report + Actions").

The search a check makes for each buyer question's AI Overview returns Google's whole results page; since 5 Dec its
results in their order and its Google Maps block are kept with the check (`runs.google`, `serp.page_of`). An overview
mostly cites pages that rank, so a client's rank on those questions says what it can draw on; and a business missing
from the Maps block of a local search is missing from Google's own list of places.

Here: the same pages asked again for a check made before (`reask`, `python -m app.admin google <project>`), and how a
business is found on them (`on_page`, `maps_gap`). The counts are made in `metrics.google_aio` from the data object;
the actions in `fixes.suggested`.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from sqlalchemy import select

from . import serp
from .db import Project, Run, SessionLocal, Slot
from .engines import web

# `metrics` reads the helpers below and is loaded by `projects`: the modules that load `projects` are imported where
# they are used (`reask`), never at the top, so nothing loads in a circle

# Of Google's results on a page, the data object holds the first `TOP`, and further down to `KEPT` (what the search
# keeps, `serp.ORGANIC_KEPT`) only a tracked brand's site: a site we don't track past 20 reads "not in the first 20"
TOP = 20
KEPT = serp.ORGANIC_KEPT


def host(domain: str) -> str:
    return (domain or "").casefold().removeprefix("www.").strip()


def is_site(domain: str, sites: List[str]) -> bool:
    """Whether a page's site is one of these sites or under one of them (a subdomain)."""
    found = host(domain)
    return bool(found) and any(found == site or found.endswith(f".{site}") for site in map(host, sites) if site)


def on_maps(item: Dict[str, Any], name: str, aliases: List[str], sites: List[str]) -> bool:
    """Whether a business of the Maps block is this one: its website, else its name by any spelling."""
    return is_site(item.get("domain") or "", sites) or web.names(str(item.get("name") or ""), [name, *aliases]) or (item.get("name") or "").casefold().strip() == name.casefold().strip()


def best_rank(page: Dict[str, Any], sites: List[str]) -> Optional[int]:
    """The best place of these sites among Google's results on the page, or None when none is in the results kept."""
    ranks = [item.get("rank") for item in page.get("organic") or [] if isinstance(item.get("rank"), int) and is_site(item.get("domain") or "", sites)]
    return min(ranks) if ranks else None


def maps_gap(pages: Dict[str, Dict[str, Any]], client: Dict[str, Any], rivals: List[Dict[str, Any]]) -> Dict[str, Any]:
    """The searches whose Google Maps block shows businesses and not the client, with the tracked rivals it shows.
    `client` and each rival: {id, name, aliases, sites}."""
    shown = [prompt_id for prompt_id, page in pages.items() if page.get("maps")]
    missing = [prompt_id for prompt_id in shown if not any(on_maps(item, client["name"], client["aliases"], client["sites"]) for item in pages[prompt_id]["maps"])]
    beside: Dict[str, int] = {}
    for prompt_id in missing:
        for rival in rivals:
            if any(on_maps(item, rival["name"], rival["aliases"], rival["sites"]) for item in pages[prompt_id]["maps"]):
                beside[rival["id"]] = beside.get(rival["id"], 0) + 1
    return {"shown": shown, "missing": missing, "rivals": sorted(beside, key=lambda rival_id: -beside[rival_id])}


def reask(project_id: str, run_id: str) -> Optional[Dict[str, Any]]:
    """The results page around each buyer question the check searched for its AI Overview, searched again now and kept
    on the check (`reasked`): for a check made before the pages were kept. The check's answers stay as they were.
    Returns {searched, overviews, cost}; None when the check, the project or DataForSEO's login is missing."""
    from . import engines, places, projects
    from .projects import DEFAULT_COUNTRY

    if not serp.ready():
        print("google: no DataForSEO login")
        return None
    with SessionLocal() as db:
        project, run = db.get(Project, project_id), db.get(Run, run_id)
        if project is None or run is None:
            return None
        searched = set(db.scalars(select(Slot.prompt_id).where(Slot.run_id == run_id, Slot.engine == serp.ENGINE, Slot.prompt_group == "discovery")))
        prompts = [prompt for prompt in projects.prompts_of(db, project_id) if prompt.id in searched]
        country = project.country or DEFAULT_COUNTRY
        jobs = [(prompt.id, prompt.text, prompt.language, places.place(country, prompt.location or project.city)) for prompt in prompts]
    def search(job: Any) -> Any:
        prompt_id, text, language, place = job
        try:
            return prompt_id, engines.ask(serp.ENGINE, text, *place, language=language)
        except engines.EngineError as error:
            print(f"google: {prompt_id} not searched: {error}")
            return prompt_id, None

    # Five at a time, as a check asks them: a search with its overview takes 40 to 60 seconds
    from concurrent.futures import ThreadPoolExecutor

    with ThreadPoolExecutor(max_workers=5) as pool:
        searched = list(pool.map(search, jobs))
    pages: Dict[str, Dict[str, Any]] = {}
    cost = 0.0
    for prompt_id, answer in searched:
        if answer is None:
            continue
        cost += answer.get("usd") or 0.0
        if answer.get("page") is not None:
            pages[prompt_id] = {"overview": not engines.no_overview(answer) and bool((answer.get("text") or "").strip()), **answer["page"]}
    with SessionLocal() as db:
        run = db.get(Run, run_id)
        if run is None:
            return None
        if pages:
            run.google = {"collected_at": projects.iso(projects.now()), "reasked": True, "questions": pages}
        run.cost_usd = round((run.cost_usd or 0.0) + cost, 4)
        db.commit()
    return {"searched": len(pages), "overviews": sum(1 for page in pages.values() if page["overview"]), "cost": round(cost, 4)}
