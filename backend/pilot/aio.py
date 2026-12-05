"""How often Google shows an AI Overview for our buyer questions, asked from Tashkent (report spec §9.3, question 3).

    python aio.py --check               the location and language codes only (free calls)
    python aio.py [--limit N] [--device desktop|mobile]
    python aio.py --mode ai_mode [--check] [--limit N]   Google's AI Mode in the place of the AI Overview (5 Dec 2026)

The questions come from `out/aio-questions.json` (the live projects' buyer questions, exported read-only from the
server; it stays on this computer, as everything in `out/`). Each is searched once through DataForSEO's Google
Organic SERP API (live mode, with `load_async_ai_overview`), from Tashkent in the question's language. Written out:
each raw answer in `out/aio-raw/`, and `out/aio-summary.json`: whether an AI Overview was shown, its words, the
pages it cites, which of the project's tracked brands it names, and what else Google showed (the map pack...).

The login is DataForSEO's API login and API password: `DATAFORSEO_LOGIN` and `DATAFORSEO_PASSWORD`, read from the
environment, else from `backend/.env.server` (only those two lines are read). Made on 29 Nov 2026, when the user
chose "Test 50 questions first" before adding Google's AI Overview as an assistant (spec Phase 2).

`--mode ai_mode` (5 Dec 2026, the user's "Test Google AI Mode", after comparing with Peec, which offers it): the same
questions on DataForSEO's Google AI Mode SERP API (`/serp/google/ai_mode/live/advanced`, $0.004 a live search; its
answer is an `ai_overview` item like the overview's), its own language list, and beside each question what the AI
Overview showed for it on 30 Nov (`out/aio-summary.json`): `out/aimode-raw/`, `out/aimode-summary.json`.
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import sys
import time
import urllib.error
import urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
API = "https://api.dataforseo.com/v3"
COUNTRY = "uz"
CITY = "tashkent"


def credentials() -> Tuple[str, str]:
    values = {key: os.environ.get(key, "") for key in ("DATAFORSEO_LOGIN", "DATAFORSEO_PASSWORD")}
    server_env = HERE.parent / ".env.server"
    if not all(values.values()) and server_env.is_file():
        for line in server_env.read_text().splitlines():
            key, _, value = line.partition("=")
            if key.strip() in values and not values[key.strip()]:
                values[key.strip()] = value.strip().strip('"').strip("'")
    if not all(values.values()):
        sys.exit("No DataForSEO login: set DATAFORSEO_LOGIN and DATAFORSEO_PASSWORD in backend/.env.server")
    return values["DATAFORSEO_LOGIN"], values["DATAFORSEO_PASSWORD"]


# "Please verify your account": on 30 Nov 2026, right after a new account was verified, DataForSEO's servers answered
# it on about half the calls for a while. Such a call costs nothing, so it is asked again
UNVERIFIED = "40104"
UNVERIFIED_TRIES = 8


def call(path: str, body: Optional[List[Dict[str, Any]]] = None, timeout: int = 120) -> Dict[str, Any]:
    for attempt in range(UNVERIFIED_TRIES):
        answer = _call_once(path, body, timeout)
        if UNVERIFIED not in f"{answer.get('status_code')} {answer.get('status_message')}":
            return answer
        time.sleep(2 + attempt)
    return answer


def _call_once(path: str, body: Optional[List[Dict[str, Any]]], timeout: int) -> Dict[str, Any]:
    login, password = credentials()
    request = urllib.request.Request(f"{API}{path}", data=json.dumps(body).encode() if body is not None else None, method="POST" if body is not None else "GET")
    request.add_header("Authorization", "Basic " + base64.b64encode(f"{login}:{password}".encode()).decode())
    request.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.loads(response.read())
    except urllib.error.HTTPError as error:
        return {"status_code": error.code, "status_message": error.read().decode(errors="replace")[:300]}


def location() -> Dict[str, Any]:
    """Tashkent's location in DataForSEO's list for Google, else Uzbekistan's."""
    found = call(f"/serp/google/locations/{COUNTRY}")
    rows = [row for task in found.get("tasks") or [] for row in task.get("result") or []]
    if not rows:
        sys.exit(f"No locations for {COUNTRY}: {found.get('status_code')} {found.get('status_message')}")
    city = [row for row in rows if CITY in row["location_name"].casefold() and row.get("location_type") == "City"]
    country = [row for row in rows if row.get("location_type") == "Country"]
    return (city or country or rows)[0]


def languages(mode: str = "overview") -> Dict[str, str]:
    found = call("/serp/google/ai_mode/languages" if mode == "ai_mode" else "/serp/google/languages")
    rows = [row for task in found.get("tasks") or [] for row in task.get("result") or []]
    return {row["language_code"]: row["language_name"] for row in rows}


def ask(question: Dict[str, Any], location_code: int, device: str, mode: str = "overview") -> Dict[str, Any]:
    body = [{"keyword": question["text"], "location_code": location_code, "language_code": question["language"], "device": device, **({} if mode == "ai_mode" else {"load_async_ai_overview": True})}]
    path = "/serp/google/ai_mode/live/advanced" if mode == "ai_mode" else "/serp/google/organic/live/advanced"
    started = time.time()
    # A search that came back with an error of Google's side ("Internal SE Server Error", 40101 on 30 Nov 2026) is not
    # charged: asked again, twice at most
    for attempt in range(3):
        answer = call(path, body)
        task = (answer.get("tasks") or [{}])[0]
        if task.get("status_code") == 20000 or answer.get("status_code") not in (20000, None):
            break
        time.sleep(3 * (attempt + 1))
    answer["_seconds"] = round(time.time() - started, 1)
    return answer


def read(answer: Dict[str, Any]) -> Dict[str, Any]:
    """What one search showed: the AI Overview's words and cited pages, if any, and the kinds of results on the page."""
    task = (answer.get("tasks") or [{}])[0]
    result = (task.get("result") or [{}])[0] or {}
    items = result.get("items") or []
    overview = next((item for item in items if item.get("type") == "ai_overview"), None)
    text, references = "", []
    if overview:
        parts = [overview.get("markdown") or overview.get("text") or ""]
        for element in overview.get("items") or []:
            if not parts[0]:
                parts.append(element.get("markdown") or element.get("text") or "")
            references += element.get("references") or []
        references += overview.get("references") or []
        text = "\n".join(part for part in parts if part)
    seen, cited = set(), []
    for reference in references:
        key = reference.get("url") or reference.get("domain")
        if key and key not in seen:
            seen.add(key)
            cited.append({"domain": reference.get("domain"), "url": reference.get("url"), "title": reference.get("title")})
    return {
        "ok": task.get("status_code") == 20000,
        "status": f"{task.get('status_code') or answer.get('status_code')} {task.get('status_message') or answer.get('status_message')}",
        "cost": task.get("cost") or 0,
        "seconds": answer.get("_seconds"),
        "shown": bool(overview),
        "text": text,
        "cited": cited,
        "item_types": result.get("item_types") or sorted({item.get("type") for item in items if item.get("type")}),
    }


def written_in(text: str) -> str:
    """The language an answer is written in, roughly: Russian when a fifth of its letters are Cyrillic (an answer full of
    brands' Latin names and Google's marks has a third, 5 Dec 2026), Uzbek when it has Uzbek's marks or common words, else
    English."""
    letters = [char for char in text if char.isalpha()]
    if not letters:
        return ""
    if sum(1 for char in letters if "\u0400" <= char <= "\u04ff") / len(letters) > 0.2:
        return "ru"
    lowered = f" {text.casefold()} "
    return "uz" if any(mark in lowered for mark in ("oʻ", "gʻ", "o'", "g'", "o‘", "g‘", " va ", " uchun ", " bilan ", " qaysi ", " eng ", " yoki ")) else "en"


def named(text: str, brands: List[Dict[str, Any]]) -> List[str]:
    words = text.casefold()
    return [brand["name"] for brand in brands if any(spelling and spelling.casefold() in words for spelling in [brand["name"], *brand.get("aliases", [])])]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="the location and language codes only (free)")
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--device", choices=["desktop", "mobile"], default="desktop")
    parser.add_argument("--mode", choices=["overview", "ai_mode"], default="overview")
    args = parser.parse_args()
    prefix = "aimode" if args.mode == "ai_mode" else "aio"

    place = location()
    known = languages(args.mode)
    print(f"Location: {place['location_name']} ({place['location_type']}, code {place['location_code']})")
    for code in ("uz", "ru"):
        print(f"Language {code}: {known.get(code, 'NOT in the list')}")
    if args.check:
        return

    projects = json.loads((OUT / "aio-questions.json").read_text())
    questions = [{**prompt, "project": project["project"], "brands": project["brands"]} for project in projects for prompt in project["prompts"]]
    if args.limit:
        questions = questions[: args.limit]
    questions = [question for question in questions if question["language"] in known]
    print(f"Asking {len(questions)} questions ({args.mode}, {args.device}), about ${0.004 * len(questions):.2f} at most…")
    raw = OUT / f"{prefix}-raw"
    raw.mkdir(exist_ok=True)
    with ThreadPoolExecutor(max_workers=5) as pool:
        answers = list(pool.map(lambda question: ask(question, place["location_code"], args.device, args.mode), questions))
    # What the AI Overview showed for the same question on 30 Nov, by its words
    before = {} if args.mode != "ai_mode" or not (OUT / "aio-summary.json").exists() else {row["question"]: row for row in json.loads((OUT / "aio-summary.json").read_text())["rows"]}

    rows = []
    for index, (question, answer) in enumerate(zip(questions, answers), 1):
        (raw / f"{index:02d}.json").write_text(json.dumps(answer, ensure_ascii=False))
        found = read(answer)
        row = {"n": index, "project": question["project"], "language": question["language"], "question": question["text"], **found, "named": named(found["text"], question["brands"]) if found["shown"] else [], "written_in": written_in(found["text"]), "words": len(found["text"].split())}
        if before:
            then = before.get(question["text"]) or {}
            row["overview_then"] = {"shown": bool(then.get("shown")), "named": then.get("named") or [], "written_in": written_in(then.get("text") or ""), "words": len((then.get("text") or "").split())}
        rows.append(row)

    done = [row for row in rows if row["ok"]]
    shown = [row for row in done if row["shown"]]
    summary = {
        "location": place,
        "device": args.device,
        "asked": len(rows),
        "completed": len(done),
        "failed": [{"n": row["n"], "status": row["status"]} for row in rows if not row["ok"]],
        "shown": len(shown),
        "by_language": {lang: f"{sum(1 for row in shown if row['language'] == lang)}/{sum(1 for row in done if row['language'] == lang)}" for lang in ("uz", "ru")},
        "by_project": {project: f"{sum(1 for row in shown if row['project'] == project)}/{sum(1 for row in done if row['project'] == project)}" for project in sorted({row["project"] for row in done})},
        "tracked_named": sum(1 for row in shown if row["named"]),
        "cited_domains": Counter(cite["domain"] for row in shown for cite in row["cited"]).most_common(15),
        "page_features": Counter(kind for row in done for kind in row["item_types"]).most_common(),
        "cost": round(sum(row["cost"] for row in rows), 4),
        "written_in": {lang: dict(Counter(row["written_in"] for row in shown if row["language"] == lang)) for lang in ("uz", "ru")},
        "median_words": sorted(row["words"] for row in shown)[len(shown) // 2] if shown else 0,
        "rows": rows,
    }
    if before:
        both = [row for row in done if row.get("overview_then")]
        summary["against_overview"] = {
            "both": sum(1 for row in both if row["shown"] and row["overview_then"]["shown"]),
            "ai_mode_only": sum(1 for row in both if row["shown"] and not row["overview_then"]["shown"]),
            "overview_only": sum(1 for row in both if not row["shown"] and row["overview_then"]["shown"]),
            "neither": sum(1 for row in both if not row["shown"] and not row["overview_then"]["shown"]),
            "named_ai_mode": sum(1 for row in both if row["named"]),
            "named_overview": sum(1 for row in both if row["overview_then"]["named"]),
            "overview_written_in": {lang: dict(Counter(row["overview_then"]["written_in"] for row in both if row["overview_then"]["shown"] and row["language"] == lang)) for lang in ("uz", "ru")},
        }
    (OUT / f"{prefix}-summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1))
    print(json.dumps({key: value for key, value in summary.items() if key != "rows"}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
