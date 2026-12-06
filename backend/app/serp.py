"""Google's AI Overview, the third assistant (30 Nov 2026; report spec §9.1, Phase 2, brought forward at the user's
"Third assistant"): a buyer question searched on Google from the customer's city, in the question's language, through
DataForSEO's SERP API (live mode, desktop, the AI Overview loaded), and the overview read off the results page.

Measured on 30 Nov 2026 (`backend/pilot/aio.py`, 50 buyer questions from Tashkent): Google showed an overview for 34 of
49 answered searches (Uzbek 19/24, Russian 15/25), about 280 words and ten cited pages each; a search costs about
$0.0034 whether an overview is shown or not. When none is shown the search is an outcome, "no AI Overview" (spec §9.1:
"record it as an outcome, not a failure"), never asked again: `shown` is False and the text empty.

The overview's text comes as Markdown with Google's own marks: a highlight between "[Начало выделения]" and "[Конец
выделения]" (in the search's language), a citation as "[[1]](link)", a link as "[name](link)". The marks and citations
are taken out and a link keeps its words. Cited pages come either as their own address or as a `google.com/goto` link
(132 of the test's), which is followed to the page it leads to.

The login is DataForSEO's API login and API password (`DATAFORSEO_LOGIN`, `DATAFORSEO_PASSWORD`). A call DataForSEO
refuses as unverified (40104: its servers disagreed for a while after the account's verification) or a search failed on
Google's side (40101) costs nothing and is asked again.
"""

from __future__ import annotations

import base64
import html
import json
import re
import threading
import time
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

from . import places
from .config import settings

API = "https://api.dataforseo.com/v3"
ENGINE = "google_aio"
MODEL = "google-ai-overview"
# Google's AI Mode, the fourth assistant (5 Dec 2026, the user's "Add it" after the test of 50 questions, `pilot/aio.py
# --mode ai_mode`: an answer for all 50, each in its question's language, about 9 s a search, $0.004 live)
AI_MODE_ENGINE = "google_ai_mode"
AI_MODE_MODEL = "google-ai-mode"
ENGINES = (ENGINE, AI_MODE_ENGINE)
# Desktop, as measured on 30 Nov 2026; a phone's page may differ
DEVICE = "desktop"
SECONDS = 120
# Asked again: refused as unverified, or failed on Google's side
RETRY_CODES = {40104, 40101, 50000}
TRIES = 4
# Of the results page around an overview: Google's own results kept (a rank past them reads "not in the first 50") and
# the businesses of its Google Maps block
ORGANIC_KEPT = 50
MAPS_KEPT = 10
# Google's marks around a highlighted passage, in the languages the questions are asked in
HIGHLIGHTS = re.compile(r"`?\s*\[(?:Начало выделения|Конец выделения|Ajratish boshi|Ajratish oxiri|Start of highlight|End of highlight|Highlight start|Highlight end)\]\s*`?", re.IGNORECASE)
CITATION = re.compile(r"\[\[\d+\]\]\([^)]*\)")
# An image in the answer's Markdown, "![its words](address)": dropped, as it isn't text (AI Mode's answers have them, 5 Dec 2026)
IMAGE = re.compile(r"!\[[^\[\]]*\]\([^)]*\)")
LINK = re.compile(r"\[([^\[\]]+)\]\((https?://[^)\s]+)\)")


class SerpError(RuntimeError):
    pass


def ready() -> bool:
    return bool(settings.dataforseo_login and settings.dataforseo_password)


def _call(path: str, body: Optional[List[Dict[str, Any]]] = None, timeout: int = SECONDS) -> Dict[str, Any]:
    token = base64.b64encode(f"{settings.dataforseo_login}:{settings.dataforseo_password}".encode()).decode()
    request = urllib.request.Request(f"{API}{path}", data=json.dumps(body).encode() if body is not None else None, method="POST" if body is not None else "GET")
    request.add_header("Authorization", f"Basic {token}")
    request.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.loads(response.read())
    except urllib.error.HTTPError as error:
        text = error.read().decode(errors="replace")
        try:
            return json.loads(text)
        except ValueError:
            return {"status_code": error.code, "status_message": text[:300]}
    except (urllib.error.URLError, TimeoutError, OSError, ValueError) as error:
        raise SerpError(f"DataForSEO unreachable: {error}") from error


def _task(answer: Dict[str, Any]) -> Dict[str, Any]:
    return (answer.get("tasks") or [{}])[0] or {}


def _code(answer: Dict[str, Any]) -> Optional[int]:
    """The task's status when there is one, else the request's."""
    task = _task(answer)
    return task.get("status_code") or answer.get("status_code")


# --- where the customer is: DataForSEO's place for the city, else for the country ------------------------------

_places: Dict[str, List[Dict[str, Any]]] = {}
_places_lock = threading.Lock()


def place_of(country: str, city: str) -> Dict[str, Any]:
    """The place a search is made from: the city in DataForSEO's list for the country (by its English name, whatever
    spelling it was given in: `places.english`), else the country itself. Its `code`, and where that is as the slot log
    keeps it: the `country` and the `city`, None when the search is made from the whole country (the audit's second
    review, 6 Dec 2026: such a search was logged as made from the city). The list is read once a country (a free call)
    and kept."""
    code = (country or "UZ").lower()
    with _places_lock:
        rows = _places.get(code)
    if rows is None:
        answer = _call(f"/serp/google/locations/{code}")
        if _code(answer) != 20000:
            raise SerpError(f"locations for {code}: {_code(answer)} {answer.get('status_message')}")
        rows = _task(answer).get("result") or []
        with _places_lock:
            _places[code] = rows
    wanted = places.english(city).casefold()
    cities = [row for row in rows if row.get("location_type") == "City" and wanted and row.get("location_name", "").split(",")[0].casefold() == wanted]
    countries = [row for row in rows if row.get("location_type") == "Country"]
    found = (cities or countries or rows)[:1]
    if not found:
        raise SerpError(f"no place for {country}/{city}")
    row = found[0]
    in_city = row.get("location_type") == "City"
    return {"code": row["location_code"], "country": code.upper(), "city": row.get("location_name", "").split(",")[0] if in_city else None}


def location_code(country: str, city: str) -> int:
    """The code of the place a search is made from (`place_of`)."""
    return place_of(country, city)["code"]


# --- the search and its overview --------------------------------------------------------------------------------


def clean(markdown: str) -> str:
    """The overview's words: Google's highlight marks, images and citation links out, a link's words kept, HTML's
    entities ("&#39;") read as their characters."""
    text = HIGHLIGHTS.sub(" ", markdown)
    text = IMAGE.sub("", text)
    text = CITATION.sub("", text)
    text = LINK.sub(r"\1", text)
    text = html.unescape(text)
    text = re.sub(r"[ \t]{2,}", " ", text)
    text = re.sub(r" +([.,;:!?])", r"\1", text)
    return text.strip()


def _landing(url: str) -> str:
    """A `google.com/goto` link's page, or the link itself when it can't be followed."""
    if "google.com/goto" not in url:
        return url
    try:
        request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; Seenova)"})
        with urllib.request.urlopen(request, timeout=8) as reply:
            return reply.geturl()
    except (urllib.error.URLError, TimeoutError, ValueError, OSError):
        return url


def overview_of(answer: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """The AI Overview item of a results page, or None when Google showed none."""
    result = (_task(answer).get("result") or [{}])[0] or {}
    return next((item for item in result.get("items") or [] if item.get("type") == "ai_overview"), None)


def citations_of(overview: Dict[str, Any]) -> List[Dict[str, Any]]:
    """The pages the overview cites, once each, in their order, each at the address it leads to."""
    references = list(overview.get("references") or [])
    for element in overview.get("items") or []:
        references += element.get("references") or []
    seen, cited = set(), []
    for reference in references:
        url = reference.get("url") or ""
        if not url or url in seen:
            continue
        seen.add(url)
        cited.append({"url": url, "title": reference.get("title")})
    # Google's own links followed a few at a time
    if any("google.com/goto" in citation["url"] for citation in cited):
        from concurrent.futures import ThreadPoolExecutor

        with ThreadPoolExecutor(max_workers=6) as pool:
            landed = list(pool.map(lambda citation: _landing(citation["url"]), cited))
        cited = [{**citation, "url": url} for citation, url in zip(cited, landed)]
    kept, addresses = [], set()
    for citation in cited:
        if citation["url"] not in addresses:
            addresses.add(citation["url"])
            kept.append(citation)
    return kept


def page_of(answer: Dict[str, Any]) -> Dict[str, Any]:
    """The rest of the results page the same search returns (5 Dec 2026, the user's "Keep" for the AI Overview advice):
    Google's own results in their order, the first `ORGANIC_KEPT`, and the businesses of its Google Maps block. An
    overview mostly cites pages that rank, so a client's rank says what an overview can draw on."""
    result = (_task(answer).get("result") or [{}])[0] or {}
    organic: List[Dict[str, Any]] = []
    maps: List[Dict[str, Any]] = []
    for item in result.get("items") or []:
        kind = item.get("type")
        if kind == "organic" and len(organic) < ORGANIC_KEPT and item.get("url"):
            organic.append({"rank": item.get("rank_group"), "domain": site_of(item), "url": item["url"], "title": (item.get("title") or "")[:160]})
        elif kind == "local_pack" and len(maps) < MAPS_KEPT and item.get("title"):
            rating = item.get("rating") or {}
            maps.append({"name": item["title"][:120], "domain": site_of(item), "url": item.get("url") or "", "rating": rating.get("value"), "votes": rating.get("votes_count")})
    return {"organic": organic, "maps": maps}


def site_of(item: Dict[str, Any]) -> str:
    """A result's own site. On these searches DataForSEO gives Google's redirect (`google.com/goto`) as a result's
    address and google.com as its domain (every one of the 128 kept on 5 Dec 2026), and the address Google shows under
    its title as its `breadcrumb` ("https://clinic.example › Главная"): the site is read from that, else the domain;
    google.com, Google's own redirect, is never a business's site."""
    crumb = (item.get("breadcrumb") or "").strip().split(" ")[0]
    if crumb:
        host = urlparse(crumb if "//" in crumb else f"https://{crumb}").hostname or ""
        if "." in host and host.removeprefix("www.") != "google.com":
            return host.removeprefix("www.")
    domain = (item.get("domain") or "").lower().removeprefix("www.")
    return "" if domain == "google.com" else domain


def _search(path: str, body: List[Dict[str, Any]]) -> Dict[str, Any]:
    """One search, asked again when DataForSEO refused it as unverified or Google failed on its side (both uncharged)."""
    answer: Dict[str, Any] = {}
    for attempt in range(TRIES):
        answer = _call(path, body)
        if _code(answer) not in RETRY_CODES:
            break
        time.sleep(2 * (attempt + 1))
    if _code(answer) != 20000:
        raise SerpError(f"{_code(answer)} {_task(answer).get('status_message') or answer.get('status_message')}")
    return answer


def _words(overview: Dict[str, Any]) -> str:
    parts = [overview.get("markdown") or overview.get("text") or ""]
    if not parts[0]:
        parts += [element.get("markdown") or element.get("text") or "" for element in overview.get("items") or []]
    return clean("\n".join(part for part in parts if part))


def ask_ai_mode(question: str, language: str, country: str, city: str) -> Dict[str, Any]:
    """One question asked in Google's AI Mode from the customer's place: its answer's words and cited pages, read as an
    overview's are (DataForSEO gives it as an `ai_overview` item), `shown` False when it gave none, the cost."""
    if not ready():
        raise SerpError("No DataForSEO login")
    where = place_of(country, city)
    body = [{"keyword": question, "location_code": where["code"], "language_code": language or "ru", "device": DEVICE}]
    answer = _search("/serp/google/ai_mode/live/advanced", body)
    usd = float(_task(answer).get("cost") or answer.get("cost") or 0.0)
    overview = overview_of(answer)
    text = _words(overview) if overview else ""
    return {"engine": AI_MODE_ENGINE, "model": AI_MODE_MODEL, "text": text, "citations": citations_of(overview) if overview else [], "searches": [question], "usd": usd, "shown": bool(text), "place": where}


def ask(question: str, language: str, country: str, city: str) -> Dict[str, Any]:
    """One question searched on Google from the customer's place: the overview's words and cited pages, `shown` False
    with no words when Google showed none, the results page around it (`page`), the cost, and the place it was searched
    from (`place`, `place_of`)."""
    if not ready():
        raise SerpError("No DataForSEO login")
    where = place_of(country, city)
    body = [{"keyword": question, "location_code": where["code"], "language_code": language or "ru", "device": DEVICE, "load_async_ai_overview": True}]
    answer = _search("/serp/google/organic/live/advanced", body)
    usd = float(_task(answer).get("cost") or answer.get("cost") or 0.0)
    page = page_of(answer)
    overview = overview_of(answer)
    if overview is None:
        return {"engine": ENGINE, "model": MODEL, "text": "", "citations": [], "searches": [question], "usd": usd, "shown": False, "page": page, "place": where}
    text = _words(overview)
    return {"engine": ENGINE, "model": MODEL, "text": text, "citations": citations_of(overview), "searches": [question], "usd": usd, "shown": bool(text), "page": page, "place": where}
