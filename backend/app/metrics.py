"""Every number the report shows, computed in code from one check's data object (report spec §6.3, §10). No
model writes a number; the pages and the digest show these, and work out none of their own.

    compute(wave)    the metrics of a check, by part

Phase 0 item 0.1 brings the scope card (spec §4.0), counted from the slot log alone: what was planned, what
came back, what was left out and why. Item 0.2 brings counts in the place of the 0–100 score (spec rules 1, 5,
6, 9; §6.3): the client's count over the buyers' answers, every tracked brand's count with ties grouped, its tone
per mention, its place only where an answer names it in a numbered list, share of voice only from enough
mentions, and how often the client's site is cited. Nothing is defaulted: what can't be measured is None, and
the pages write "N/A". Item 0.3 brings one rounding rule (`share`), shown beside its count, and the counts of
the sections that showed shares: each assistant, each topic and question language, each cited site, and the
brand-question check's verdicts, kept apart from every count of the buyers' answers. The other parts come with
their items.
"""

from __future__ import annotations

import json
import re
import statistics
from collections import Counter, defaultdict
from fractions import Fraction
from typing import Any, Callable, Dict, FrozenSet, Iterable, List, Optional, Set, Tuple

from . import domains

# The assistants the scope card lists, in its order, and the ones not checked yet (spec §2, Phase 2)
ENGINE_ORDER = ["chatgpt", "gemini", "google_aio", "google_ai_mode"]
# Not checked yet; Google's AI Overview leaves the list in a check that asked it (30 Nov 2026)
NOT_TRACKED = ["google_ai_overviews"]  # Yandex left on 2 Dec 2026 (the user: "for now remove the Yandex (soon)")

# Spec §6.3: a count over fewer answers than this carries the "small sample" badge
SMALL_SAMPLE = 20
# Share of voice is shown only when the tracked brands are mentioned at least this often in all
SHARE_OF_VOICE_FROM = 10
# A brand's tone is summed up in a word only from this many mentions; under it, its mentions are counted
TONE_SUMMARY_FROM = 3
TONES = ["positive", "neutral", "negative"]
# A line that is an item of a numbered list in Markdown ("3. **Name** — …", "3) Name"): only there does an
# answer give a brand a place (spec §6.3); a bulleted list, a table or a paragraph names brands in no order
NUMBERED = re.compile(r"^\s*(\d{1,3})[.)]\s+")


def compute(wave: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "scope": scope(wave),
        "visibility": visibility(wave),
        "brands": brands(wave),
        "assistants": assistants(wave),
        "topics": groups(wave, "topic"),
        "languages": groups(wave, "lang"),
        "sources": sources(wave),
        "claims": claims(wave),
        "top_finding": top_finding(wave),
        "shelf": shelf(wave),
        "providers": providers(wave),
        "topic_ranking": topic_ranking(wave),
        "google_aio": google_aio(wave),
    }


def share(k: int, n: int) -> Optional[int]:
    """A count as a whole percent of what it is counted over, rounded half up (12.5 is 13): the one rounding rule
    for every share the report shows (spec 0.3), which shows it beside its count. None when there is nothing to
    count over. In whole numbers, so no floating point can tip a half."""
    return None if n <= 0 else (200 * k + n) // (2 * n)


def _tally(slots: List[Dict[str, Any]]) -> Dict[str, Any]:
    """How a set of slots came out, with why the failed ones failed and the excluded ones were left out."""
    statuses = Counter(slot["status"] for slot in slots)
    return {
        "slots": len(slots),
        # Put to the assistant: every slot but the ones left out
        "asked": len(slots) - statuses["excluded"],
        "completed": statuses["completed"],
        "failed": statuses["failed"],
        "excluded": statuses["excluded"],
        # Planned and never closed: the check stopped before the call came back
        "unfinished": statuses["planned"],
        "failed_reasons": dict(Counter(slot["reason"] or "not_logged" for slot in slots if slot["status"] == "failed")),
        "excluded_reasons": dict(Counter(slot["reason"] or "not_planned" for slot in slots if slot["status"] == "excluded")),
    }


def _engine(engine: str, slots: List[Dict[str, Any]]) -> Dict[str, Any]:
    """One assistant on the scope card: its models, where its answers come from, what it was told of the
    customer's place, how its slots came out, and how many of its answers searched the web."""
    asked = [slot for slot in slots if slot["engine"] == engine and slot["status"] != "excluded"]
    done = [slot for slot in asked if slot["status"] == "completed"]
    places = Counter(json.dumps(slot["location"], sort_keys=True) for slot in asked)
    return {
        "engine": engine,
        "models": sorted({slot["model"] for slot in done if slot["model"]}),
        "surface": next((slot["surface"] for slot in asked if slot["surface"]), None),
        # The location most of its calls were told, and whether all of them were told the same
        "location": json.loads(places.most_common(1)[0][0]) if places else None,
        "location_varies": len(places) > 1,
        **_tally([slot for slot in slots if slot["engine"] == engine]),
        "searched": sum(1 for slot in done if slot["searched"]),
    }


def scope(wave: Dict[str, Any]) -> Dict[str, Any]:
    """The scope card: what this check is, from its slot log only (spec §4.0)."""
    slots = wave["slots"]
    discovery = [slot for slot in slots if slot["group"] == "discovery"]
    branded = [slot for slot in slots if slot["group"] == "branded"]
    engines = [engine for engine in ENGINE_ORDER if any(slot["engine"] == engine for slot in slots)]
    engines += sorted({slot["engine"] for slot in slots} - set(engines))
    prompts = {prompt["id"]: prompt for prompt in wave["prompts"]}
    asked = list(dict.fromkeys(slot["prompt_id"] for slot in discovery))
    group_of = {prompt["id"]: prompt["group"] for prompt in wave["prompts"]}
    # Businesses the buyers' answers name that the project doesn't track, each spelling once
    others = {mention["name"].casefold() for answer in wave["answers"] if group_of.get(answer["prompt_id"]) == "discovery" for mention in answer["mentions"] if not mention["tracked"]}
    return {
        "wave": {key: wave["wave"][key] for key in ("number", "is_baseline", "kind", "collected_at", "settings_hash", "reconstructed")},
        "engines": [_engine(engine, discovery) for engine in engines],
        "not_tracked": [name for name in NOT_TRACKED if not (name == "google_ai_overviews" and "google_aio" in engines)],
        "prompts": {
            "discovery": len(asked),
            "by_language": dict(Counter(prompts[prompt_id]["lang"] for prompt_id in asked if prompt_id in prompts)),
            "branded": len({slot["prompt_id"] for slot in branded}),
            "howto": 0,
        },
        "runs_per_prompt": wave["wave"]["runs_per_prompt"],
        "slots": _tally(discovery),
        "answers_by_language": dict(Counter(slot["lang"] for slot in discovery if slot["status"] == "completed")),
        "branded": {**_tally(branded), "engines": [{"engine": engine, **_tally([slot for slot in branded if slot["engine"] == engine])} for engine in engines]},
        "brands_tracked": 1 + len(wave["project"]["competitors"]),
        "other_names": len(others),
    }


# --- counts in the place of a score (0.2) ---------------------------------------------------------------


def _discovery(wave: Dict[str, Any]) -> List[Dict[str, Any]]:
    """The buyers' answers: every completed answer to a discovery question. The brand questions' answers are
    the brand-facts check's, never counted here (spec rule 4)."""
    group_of = {prompt["id"]: prompt["group"] for prompt in wave["prompts"]}
    return [answer for answer in wave["answers"] if group_of.get(answer["prompt_id"]) == "discovery"]


def _host(domain: str) -> str:
    domain = (domain or "").strip().lower()
    return domain[4:] if domain.startswith("www.") else domain


def _tracked(wave: Dict[str, Any]) -> List[Dict[str, Any]]:
    """The client, then its competitors in the project's order, each with whether it is the client."""
    project = wave["project"]
    return [{**project["brand"], "own": True}] + [{**competitor, "own": False} for competitor in project["competitors"]]


def visibility(wave: Dict[str, Any]) -> Dict[str, Any]:
    """The headline (spec rule 1, §4.1): the buyers' answers that name the client, out of all of them, and the
    questions it was named in at least once, out of the questions with an answer (§6.3, prompt coverage)."""
    client = wave["project"]["brand"]["id"]
    answers = _discovery(wave)
    named = [answer for answer in answers if any(mention["brand_id"] == client for mention in answer["mentions"])]
    rivals = {competitor["id"] for competitor in wave["project"]["competitors"]}
    prompts = list(dict.fromkeys(answer["prompt_id"] for answer in answers))
    with_client = {answer["prompt_id"] for answer in named}
    with_rivals = {answer["prompt_id"] for answer in answers if any(mention["brand_id"] in rivals for mention in answer["mentions"])}
    cited = [answer for answer in answers if answer["citations"]]
    own = {_host(domain) for domain in wave["project"]["brand"]["domains"]}
    return {
        "answers": len(answers),
        "named": len(named),
        "small_sample": len(answers) < SMALL_SAMPLE,
        "small_sample_below": SMALL_SAMPLE,
        "prompts": len(prompts),
        "prompts_named": len(with_client),
        # Questions where a tracked competitor was named and the client never was
        "prompts_only_rivals": len(with_rivals - with_client),
        # Spec §6.3, client citation rate: answers citing a site of the client's over answers citing any site
        # (the user's decision of 21 Nov 2026, not over every answer)
        "cited_answers": len(cited),
        "client_cited": sum(1 for answer in cited if any(_host(citation["domain"]) in own for citation in answer["citations"])),
    }


def _place(answer: Dict[str, Any], names: List[str]) -> Optional[int]:
    """The number of the numbered list's item the answer first names the brand in, or None when the line it is
    first named on isn't one (a bulleted list, a table, a paragraph: no order, so no place)."""
    wanted = [name.casefold() for name in names if name and name.strip()]
    for line in answer["text"].splitlines():
        folded = line.casefold()
        if any(name in folded for name in wanted):
            match = NUMBERED.match(line)
            return int(match.group(1)) if match else None
    return None


def _tone(mentions: List[Dict[str, Any]]) -> Dict[str, Any]:
    """A brand's tone, counted per mention (spec §6.3): each tone's count, and a word for them all only from
    TONE_SUMMARY_FROM mentions (the most frequent tone, "mixed" when two share the top). None at no mention:
    there is nothing to measure, and nothing stands in for it."""
    counts = Counter(mention["tone"] for mention in mentions)
    summary: Optional[str] = None
    if len(mentions) >= TONE_SUMMARY_FROM:
        top = counts.most_common()
        summary = "mixed" if len(top) > 1 and top[0][1] == top[1][1] else top[0][0]
    return {"mentions": len(mentions), "counts": {tone: counts[tone] for tone in TONES if counts[tone]}, "summary": summary}


def _top(rows: List[Dict[str, Any]], key: str) -> Dict[str, Any]:
    """The brands with the highest count of `key` among the rows, all of them when they tie; none at 0."""
    best = max([row[key] for row in rows], default=0)
    return {"value": best, "ids": [row["id"] for row in rows if best > 0 and row[key] == best]}


def brands(wave: Dict[str, Any]) -> Dict[str, Any]:
    """Every tracked brand over the buyers' answers (spec §4.4, §6.3), the client first: the answers naming it,
    its rank, its tone per mention, its place where an answer gives one, the answers citing its site. Ranks
    group ties: brands named equally often share a place, and a brand named nowhere has none. Share of voice
    only when the tracked brands are mentioned SHARE_OF_VOICE_FROM times in all; under it, the raw counts."""
    answers = _discovery(wave)
    rows: List[Dict[str, Any]] = []
    for brand in _tracked(wave):
        domains = {_host(domain) for domain in brand["domains"]}
        theirs = [(answer, [mention for mention in answer["mentions"] if mention["brand_id"] == brand["id"]]) for answer in answers]
        theirs = [(answer, mentions) for answer, mentions in theirs if mentions]
        places = [place for answer, mentions in theirs for place in [_place(answer, [mentions[0]["name"], brand["name"], *brand["aliases"]])] if place is not None]
        rows.append(
            {
                "id": brand["id"],
                "name": brand["name"],
                "own": brand["own"],
                "named": len(theirs),
                "answers": len(answers),
                "prompts_named": len({answer["prompt_id"] for answer, _ in theirs}),
                "mentions": sum(len(mentions) for _, mentions in theirs),
                "tone": _tone([mention for _, mentions in theirs for mention in mentions]),
                # Spec §6.3: a place only from numbered lists, "numbered list in k of n answers"
                "position": {"numbered": len(places), "named": len(theirs), "median": statistics.median(places) if places else None},
                "cited": sum(1 for answer in answers if domains and any(_host(citation["domain"]) in domains for citation in answer["citations"])),
            }
        )
    for row in rows:
        if row["named"] == 0:
            row["rank"] = None
        else:
            row["rank"] = {"place": 1 + sum(1 for other in rows if other["named"] > row["named"]), "tied": sum(1 for other in rows if other["named"] == row["named"])}
    total = sum(row["mentions"] for row in rows)
    shown = total >= SHARE_OF_VOICE_FROM
    rivals = [row for row in rows if not row["own"]]
    return {
        "rows": rows,
        # Who is named most: a leader only when one brand is named more often than every other
        "leaders": _top(rows, "named")["ids"],
        # The strongest competitor on each count, every one of them when they tie
        "rivals_top": {key: _top(rivals, key) for key in ("named", "prompts_named", "mentions", "cited")},
        "tone_summary_from": TONE_SUMMARY_FROM,
        "share_of_voice": {
            "mentions": total,
            "minimum": SHARE_OF_VOICE_FROM,
            "shown": shown,
            "shares": {row["id"]: {"k": row["mentions"], "n": total} for row in rows} if shown else None,
        },
    }


# --- the sections' counts, each share beside its count (0.3) -------------------------------------------


def _named_in(answers: List[Dict[str, Any]], brand_id: str) -> int:
    return sum(1 for answer in answers if any(mention["brand_id"] == brand_id for mention in answer["mentions"]))


def _counts(answers: List[Dict[str, Any]], wave: Dict[str, Any], rivals_only: bool) -> Dict[str, Any]:
    """Of these answers, the ones naming each tracked brand, and who is named most (every brand that ties)."""
    rows = [{"id": brand["id"], "named": _named_in(answers, brand["id"])} for brand in _tracked(wave) if not (rivals_only and brand["own"])]
    return _top(rows, "named")


# The names a part lists of the businesses named most that aren't tracked, when many tie
OTHERS_LISTED = 5


def _others(answers: List[Dict[str, Any]], wave: Dict[str, Any]) -> Dict[str, Any]:
    """Of these answers, the businesses named most that the project doesn't track, as the answers wrote them (spec rule
    7: unverified): their count, the first OTHERS_LISTED names at it and how many share it; none at 0. Beside `_counts`,
    since a part that counted the tracked brands alone said "names nobody" where AI named others in every answer (6 Dec
    2026, the user's "Make it all true", on the user's own platform: Google AI Mode named other businesses in 10 of 10)."""
    rows = [row for row in _named_rows(wave, answers) if not row["tracked"]]
    best = rows[0]["answers"] if rows else 0
    names = [row["name"] for row in rows if best > 0 and row["answers"] == best]
    return {"value": best, "names": names[:OTHERS_LISTED], "tied": len(names)}


def assistants(wave: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Each assistant over its own buyers' answers: how many, how many name the client, who it names most of the
    tracked brands (the client among them; every brand that ties) and of the businesses not tracked (`others`)."""
    answers = _discovery(wave)
    client = wave["project"]["brand"]["id"]
    engines = [engine for engine in ENGINE_ORDER if any(answer["engine"] == engine for answer in answers)]
    engines += sorted({answer["engine"] for answer in answers} - set(engines))
    found = []
    for engine in engines:
        theirs = [answer for answer in answers if answer["engine"] == engine]
        found.append({"engine": engine, "answers": len(theirs), "named": _named_in(theirs, client), "top": _counts(theirs, wave, rivals_only=False), "others": _others(theirs, wave)})
    return found


def groups(wave: Dict[str, Any], by: str) -> List[Dict[str, Any]]:
    """The buyers' answers by topic (`by` "topic") or by question language ("lang"), in the questions' order:
    each group's questions, answers, those naming the client, the competitors named most (every one that ties) and
    the businesses not tracked named most (`others`). The groups are not ranked here (spec §6.3's topic ranking,
    item 0.9)."""
    answers = _discovery(wave)
    client = wave["project"]["brand"]["id"]
    prompts = {prompt["id"]: prompt for prompt in wave["prompts"]}
    key_of = (lambda answer: prompts[answer["prompt_id"]]["topic"]) if by == "topic" else (lambda answer: answer["lang"])
    keys = list(dict.fromkeys(key_of(answer) for answer in answers if answer["prompt_id"] in prompts))
    found = []
    for key in keys:
        theirs = [answer for answer in answers if answer["prompt_id"] in prompts and key_of(answer) == key]
        found.append(
            {
                "key": key,
                "prompts": len({answer["prompt_id"] for answer in theirs}),
                "answers": len(theirs),
                "named": _named_in(theirs, client),
                "rivals": _counts(theirs, wave, rivals_only=True),
                "others": _others(theirs, wave),
            }
        )
    return found


def sources(wave: Dict[str, Any]) -> Dict[str, Any]:
    """The sites the buyers' answers cite (spec §4.6, §6.3): each counted once per answer, over the answers that
    cite any site, the most cited first, with its type, who controls it, who typed it, whether it lists the client
    (and whether its cited pages were read at all: `checked`) and how many tracked competitors are beside it; the sites by type, counted in sites; and the placement target
    list, the only sites a "get listed" action may name (§7: `domains.placeable`)."""
    answers = [answer for answer in _discovery(wave) if answer["citations"]]
    typed = {domain["domain"]: domain for domain in wave["domains"]}
    cited: Counter = Counter(domain for answer in answers for domain in {citation["domain"] for citation in answer["citations"]})
    rows = []
    for domain, count in sorted(cited.items(), key=lambda item: (-item[1], item[0])):
        site = typed.get(domain) or {"type": "unclassified", "control": "not_addressable", "route": None, "review": "seed", "listed": False, "checked": False, "rivals": []}
        rows.append(
            {
                "domain": domain,
                "type": site["type"],
                "control": site["control"],
                "review": site["review"],
                "route": site["route"],
                "listed": bool(site["listed"]),
                # Whether its cited pages were read: "not read" where it would say "not listed" (6 Dec 2026)
                "checked": bool(site.get("checked", True)),
                "rivals": len(site["rivals"]),
                "cited": count,
                "target": domains.placeable(site["type"], site["route"], bool(site["listed"]), site["rivals"]),
            }
        )
    by_type = Counter(row["type"] for row in rows)
    return {
        "cited_answers": len(answers),
        "sites": len(rows),
        "rows": rows,
        "types": {kind: by_type[kind] for kind in domains.TYPES if by_type[kind]},
        "targets": [row["domain"] for row in rows if row["target"]],
    }


# What a top finding shows, the strongest first: competitors named where the client isn't, competitors beside
# the client, the client alone, and the open shelf when no tracked business is named at all
FINDING_KINDS = ["competitor", "shared", "client", "open"]


def top_finding(wave: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """The report's top finding (spec §4.1, §4.14): one buyer question with every answer to it, the evidence a
    reader opens. The question where tracked competitors are named in the most answers and the client in none;
    else the one where they are named beside the client; else the one naming the client most; else, when no
    tracked business is named at all, the open shelf (no question). Ties go to more answers, then the questions'
    order. None when there is no buyer answer."""
    answers = _discovery(wave)
    if not answers:
        return None
    client = wave["project"]["brand"]["id"]
    rivals = [brand["id"] for brand in wave["project"]["competitors"]]
    order = {prompt["id"]: index for index, prompt in enumerate(wave["prompts"])}
    candidates = []
    for prompt_id in dict.fromkeys(answer["prompt_id"] for answer in answers):
        theirs = [answer for answer in answers if answer["prompt_id"] == prompt_id]
        with_rivals = sum(1 for answer in theirs if any(mention["brand_id"] in rivals for mention in answer["mentions"]))
        named = _named_in(theirs, client)
        kind = "competitor" if with_rivals and not named else "shared" if with_rivals else "client" if named else "open"
        candidates.append((FINDING_KINDS.index(kind), -with_rivals, -named, -len(theirs), order.get(prompt_id, 0), prompt_id, kind, theirs))
    best = min(candidates)
    kind, theirs = best[6], best[7]
    if kind == "open":
        return {"kind": "open", "prompt_id": None, "answers": [], "named": [], "client_named": 0, "of": 0}
    engines = {engine: index for index, engine in enumerate(ENGINE_ORDER)}
    theirs = sorted(theirs, key=lambda answer: (engines.get(answer["engine"], len(engines)), answer.get("run_index", 1), answer["id"]))
    counts = [(rival, _named_in(theirs, rival)) for rival in rivals]
    return {
        "kind": kind,
        "prompt_id": best[5],
        "answers": [answer["id"] for answer in theirs],
        # The competitors named in its answers, the most named first (ties in the project's order)
        "named": [rival for rival, count in sorted(counts, key=lambda item: -item[1]) if count > 0],
        "client_named": _named_in(theirs, client),
        "of": len(theirs),
    }


# Spec §6.3's topic ranking: topics are ranked only when at least this many have at least this many answers each;
# a topic with fewer answers is listed with its counts but not judged (Phase 0 item 0.9)
TOPIC_RANK_TOPICS = 3
TOPIC_RANK_ANSWERS = 3


def topic_ranking(wave: Dict[str, Any]) -> Dict[str, Any]:
    """Whether the report may rank the topics and which it may judge (spec §6.3, defect 11): `eligible` are the
    topics with at least `TOPIC_RANK_ANSWERS` buyer answers, `ranked` is true when there are at least
    `TOPIC_RANK_TOPICS` of them. The same 3 answers decide whether a page about a topic is suggested (`fixes`)."""
    rows = groups(wave, "topic")
    eligible = [row["key"] for row in rows if row["answers"] >= TOPIC_RANK_ANSWERS]
    return {
        "ranked": len(eligible) >= TOPIC_RANK_TOPICS,
        "eligible": eligible,
        "topics": len(rows),
        "largest": max((row["answers"] for row in rows), default=0),
        "minimum_topics": TOPIC_RANK_TOPICS,
        "minimum_answers": TOPIC_RANK_ANSWERS,
    }


# Who holds a buyer question's answers (spec §4.1's shelf, the Free Snapshot §4.14)
SHELF = ["competitor", "client", "shared", "open"]
# The businesses a question's row lists, the most named first
QUESTION_NAMES = 6


def shelf(wave: Dict[str, Any]) -> Dict[str, Any]:
    """Each buyer question with an answer, by who holds its answers (0.8): `competitor` when tracked competitors
    are named and the client never, `client` the other way round, `shared` when both are, `open` when no tracked
    business is; with its answers, how many name the client and a competitor, and every business its answers name but
    the client, tracked or not, the most named first (`named`, at most QUESTION_NAMES: what a question's card lists).
    And the questions of each kind."""
    answers = _discovery(wave)
    client = wave["project"]["brand"]["id"]
    rivals = {brand["id"] for brand in wave["project"]["competitors"]}
    rows = []
    for prompt in wave["prompts"]:
        theirs = [answer for answer in answers if answer["prompt_id"] == prompt["id"]]
        if prompt["group"] != "discovery" or not theirs:
            continue
        named = _named_in(theirs, client)
        with_rivals = sum(1 for answer in theirs if any(mention["brand_id"] in rivals for mention in answer["mentions"]))
        status = "shared" if named and with_rivals else "client" if named else "competitor" if with_rivals else "open"
        names = [{"name": row["name"], "tracked": row["tracked"], "answers": row["answers"]} for row in _named_rows(wave, theirs) if not row["own"]][:QUESTION_NAMES]
        rows.append({"prompt_id": prompt["id"], "status": status, "answers": len(theirs), "named": named, "rivals": with_rivals, "names": names})
    kinds = Counter(row["status"] for row in rows)
    return {"questions": rows, "counts": {kind: kinds[kind] for kind in SHELF}}


def providers(wave: Dict[str, Any]) -> Dict[str, Any]:
    """Every business the buyers' answers name (0.8, the Free Snapshot's "who appeared"), each once an answer:
    the tracked ones by their brand, the others by their spelling (the one written most), marked untracked
    (spec §8: shown `unverified` until reviewed). The most named first; equal counts in the project's order,
    then by name. No rank: a count each."""
    answers = _discovery(wave)
    return {"answers": len(answers), "rows": _named_rows(wave, answers)}


def _named_rows(wave: Dict[str, Any], answers: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Every business these answers name, once an answer, the most named first (`providers`' rule)."""
    tracked = {brand["id"]: brand for brand in _tracked(wave)}
    order = {brand_id: index for index, brand_id in enumerate(tracked)}
    seen: Dict[str, set] = {}
    spellings: Dict[str, Counter] = {}
    for answer in answers:
        for mention in answer["mentions"]:
            key = mention["brand_id"] if mention["brand_id"] in tracked else f"name:{mention['name'].strip().casefold()}"
            if key == "name:":
                continue
            seen.setdefault(key, set()).add(answer["id"])
            spellings.setdefault(key, Counter())[mention["name"].strip()] += 1
    rows = [
        {
            "key": key,
            "name": tracked[key]["name"] if key in tracked else spellings[key].most_common(1)[0][0],
            "tracked": key in tracked,
            "own": bool(key in tracked and tracked[key]["own"]),
            "answers": len(ids),
        }
        for key, ids in seen.items()
    ]
    rows.sort(key=lambda row: (-row["answers"], order.get(row["key"], len(order)), row["name"].casefold()))
    return rows


# Google's first page of results (5 Dec 2026, the AI Overview advice), and how many businesses and sites it lists
GOOGLE_PAGE_ONE = 10
GOOGLE_ROWS = 8


def google_aio(wave: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Google's AI Overview read as advice (5 Dec 2026, the user's "SEO recommendations for AI Overview"): the searches
    and the overviews Google showed, whom they name and what they cite, once an overview; and from the results page
    around each search (`wave.google`), where the client ranks among Google's results and whether Google's Maps block
    shows it. None when the check didn't search Google. Every count beside its denominator (spec rule 3)."""
    from . import overview

    searched = [slot for slot in wave["slots"] if slot["engine"] == "google_aio" and slot["group"] == "discovery" and (slot["status"] == "completed" or (slot["status"] == "excluded" and slot["reason"] == "no_ai_overview"))]
    if not searched:
        return None
    client = wave["project"]["brand"]
    rivals = wave["project"]["competitors"]
    own = list(client["domains"]) + [site["domain"] for site in wave["domains"] if site["type"] == "client_owned"]
    answers = [answer for answer in _discovery(wave) if answer["engine"] == "google_aio"]
    names_you = [answer["id"] for answer in answers if any(mention["brand_id"] == client["id"] for mention in answer["mentions"])]
    cites_you = [answer["id"] for answer in answers if any(overview.is_site(citation["domain"], own) for citation in answer["citations"])]
    your_pages = Counter(url for answer in answers for url in dict.fromkeys(citation["url"] for citation in answer["citations"] if overview.is_site(citation["domain"], own)))
    known = {_host(site["domain"]): site for site in wave["domains"]}
    cited = Counter(domain for answer in answers for domain in {_host(citation["domain"]) for citation in answer["citations"]} if domain)
    sites = [
        {"domain": domain, "answers": count, "type": known.get(domain, {}).get("type", "unclassified"), "control": known.get(domain, {}).get("control"), "route": bool(known.get(domain, {}).get("route")), "own": overview.is_site(domain, own)}
        for domain, count in sorted(cited.items(), key=lambda item: (-item[1], item[0]))
    ]

    google = wave.get("google")
    pages = {page["prompt_id"]: page for page in (google or {}).get("pages") or []}
    asked = set(slot["prompt_id"] for slot in searched)
    questions: List[Dict[str, Any]] = []
    for prompt in wave["prompts"]:
        if prompt["group"] != "discovery" or prompt["id"] not in asked:
            continue
        mine = [answer for answer in answers if answer["prompt_id"] == prompt["id"]]
        page = pages.get(prompt["id"])
        here = list(dict.fromkeys(_host(citation["domain"]) for answer in mine for citation in answer["citations"] if citation["domain"]))
        questions.append(
            {
                "prompt_id": prompt["id"],
                "overview": bool(mine),
                "answers": [answer["id"] for answer in mine],
                "names_you": any(answer["id"] in names_you for answer in mine),
                "named": list(dict.fromkeys(mention["name"].strip() for answer in mine for mention in answer["mentions"] if mention["name"].strip()))[:4],
                # The sites it cites, each with its place among Google's results on the same page (None: not in the first
                # results kept)
                "cited": [{"domain": domain, "rank": overview.best_rank(page, [domain]) if page else None} for domain in here[:5]],
                "rank": overview.best_rank(page, own) if page else None,
                "rivals": [{"id": rival["id"], "rank": overview.best_rank(page, rival["domains"])} for rival in rivals if page and rival["domains"]],
                "maps": [item["name"] for item in page["maps"]] if page else None,
                "maps_you": bool(page and any(overview.on_maps(item, client["name"], client["aliases"], own) for item in page["maps"])),
                "maps_rivals": [rival["id"] for rival in rivals if page and any(overview.on_maps(item, rival["name"], rival["aliases"], rival["domains"]) for item in page["maps"])],
            }
        )
    with_page = [row for row in questions if row["maps"] is not None]
    return {
        "searches": len(searched),
        "overviews": len(answers),
        "names_you": {"k": len(names_you), "n": len(answers), "answers": names_you},
        "cites_you": {"k": len(cites_you), "n": len(answers), "answers": cites_you, "pages": [{"url": url, "answers": count} for url, count in your_pages.most_common(5)]},
        "named": _named_rows(wave, answers)[:GOOGLE_ROWS],
        "sites": sites[: GOOGLE_ROWS + 4],
        "results": (
            {
                "collected_at": google["collected_at"],
                "reasked": google["reasked"],
                # How many of Google's results a page holds: the search reads Google's first page (about ten), so a
                # site not among them reads "not in the first {depth}" (5 Dec 2026)
                "depth": max((len(page["organic"]) for page in pages.values()), default=0),
                "page_one_from": GOOGLE_PAGE_ONE,
                "questions": len(with_page),
                "page_one": sum(1 for row in with_page if row["rank"] is not None and row["rank"] <= GOOGLE_PAGE_ONE),
                "maps_shown": sum(1 for row in with_page if row["maps"]),
                "maps_you": sum(1 for row in with_page if row["maps"] and row["maps_you"]),
            }
            if with_page
            else None
        ),
        "questions": questions,
    }


# The brand-question check's verdicts as the spec names them (§4.7), from what the check calls them
VERDICTS = {"confirmed": "verified", "unverified": "unverified", "contradicted": "contradicted"}


def claims(wave: Dict[str, Any]) -> Dict[str, Any]:
    """The brand-question check (spec §4.7), apart from every count of the buyers' answers: its answers and each
    of their statements' verdict against the website. "Outdated" isn't checked: it needs the date of the page
    compared with."""
    statements = [statement for view in wave["branded"] for statement in view["statements"]]
    verdicts = Counter(VERDICTS.get(str(statement.get("check")), "unverified") for statement in statements)
    return {"answers": len(wave["branded"]), "statements": len(statements), **{verdict: verdicts[verdict] for verdict in ("verified", "unverified", "contradicted")}}


# --- the check against the one before (6 Dec 2026) ------------------------------------------------------

# A change the report tells: a count that moved by this many answers or more, and its share by this many points or more
# (the digest's rule, the user's choice of 22 Nov 2026, after "1/30, was 1/10" was called a change: one answer either way)
MATERIAL_ANSWERS = 2
MATERIAL_POINTS = 10
# The sites a change lists, the largest move first
CHANGED_SITES = 8


def move(now: int, of_now: int, before: int, of_before: int) -> Tuple[Optional[int], bool]:
    """A count's move from the check before: its share's, in whole points by the one rounding rule, signed (up is
    more), and whether it is one to tell: MATERIAL_POINTS or more, and MATERIAL_ANSWERS or more on the smaller of the
    two checks, so one answer either way is never a change. Checks of the same size keep the rule of 22 Nov 2026 (2
    answers and 10 points). None and nothing to tell when a check has nothing to count over. 6 Dec 2026 (the audit): a
    check of three runs a question against one of one gave 9 of 30 and 5 of 10, a count down and a share up 20
    points, and the report showed a competitor falling, in green."""
    if of_now <= 0 or of_before <= 0:
        return None, False
    points = (share(now, of_now) or 0) - (share(before, of_before) or 0)
    # The move in answers on the smaller check, (now/of_now - before/of_before) * min, in whole numbers
    answers = abs(now * of_before - before * of_now) * min(of_now, of_before)
    return points, abs(points) >= MATERIAL_POINTS and answers >= MATERIAL_ANSWERS * of_now * of_before


def _by_engine(answers: List[Dict[str, Any]]) -> Dict[str, int]:
    counted = Counter(answer["engine"] for answer in answers)
    return {engine: counted[engine] for engine in [*ENGINE_ORDER, *sorted(set(counted) - set(ENGINE_ORDER))] if counted[engine]}


# --- one rule for comparing two checks ---------------------------------------------------------------------------------
# The audit's backlog of 6 Dec 2026: "what changed", the digest, a done action's before and after and the daily rerun
# compare two checks the same way. A (question, assistant) is compared when both checks answered it, in the same words and
# from the same place (`match`); each counts once, its answers sharing its weight (`weigh`), so a check with more repeat
# answers of one question than of another doesn't move the share by that alone. Found: one question always naming the
# client and one never, answered 1 and 3 times, then 3 and 1, read as 25% → 75%, a 50-point rise, though neither changed;
# two questions swapping Tashkent and Samarkand were compared as asked alike.

Pair = Tuple[str, str]
Asked = Dict[Pair, Tuple[Optional[str], FrozenSet[Any]]]


def place_key(location: Any) -> Optional[Tuple[bool, str, str]]:
    """Where an answer was asked from, as two checks are compared on it: whether the assistant was told a place, the
    country and the city (a Google search made from the whole country is not one made from its city). None: not known,
    an answer without its slot."""
    if not isinstance(location, dict):
        return None
    return (bool(location.get("set")), str(location.get("country") or "").upper(), str(location.get("city") or "").strip().casefold())


def asked_pairs(words: Dict[str, Optional[str]], answers: Iterable[Dict[str, Any]], places: Dict[str, Any]) -> Asked:
    """Each (question, assistant) a check answered: the words its question was asked in (`words`, by question) and the
    places its answers were asked from (`places`: an answer's id to its slot's location)."""
    found: Dict[Pair, Set[Any]] = defaultdict(set)
    for answer in answers:
        found[(answer["prompt_id"], answer["engine"])].add(place_key(places.get(answer["id"])))
    return {pair: (words.get(pair[0]), frozenset(keys)) for pair, keys in found.items()}


def match(now: Asked, before: Asked) -> Tuple[Set[Pair], Set[Pair], Set[Pair]]:
    """The pairs two checks are compared on: answered on the same assistant in both, in the same words, from the same
    place; then the pairs both answered but in other words or from another place (left out), and the compared ones whose
    place one check doesn't know (compared, and said so)."""
    pairs: Set[Pair] = set()
    left: Set[Pair] = set()
    unknown: Set[Pair] = set()
    for pair in set(now) & set(before):
        (words_now, places_now), (words_then, places_then) = now[pair], before[pair]
        blind = None in places_now or None in places_then
        if words_now != words_then or not (blind or places_now == places_then):
            left.add(pair)
            continue
        pairs.add(pair)
        if blind:
            unknown.add(pair)
    return pairs, left, unknown


def weigh(answers: Iterable[Dict[str, Any]], pairs: Set[Pair], hit: Callable[[Dict[str, Any]], bool], counted: Callable[[Dict[str, Any]], bool] = lambda answer: True) -> Dict[str, Any]:
    """Over `pairs`, each (question, assistant) counted once, its answers sharing its weight. `counted`: the answers a
    share is counted over (all, or those citing a site); `hit`: those among them it counts. Returns the weighted `hits`
    of the weighted `of` (exact fractions: the one rounding rule takes them, `share`), the raw `k` of `n`, and `even`:
    every pair has as many answers, so the raw counts read as the weighted ones (one answer a question, as every weekly
    check asks)."""
    groups: Dict[Pair, List[Dict[str, Any]]] = defaultdict(list)
    for answer in answers:
        pair = (answer["prompt_id"], answer["engine"])
        if pair in pairs:
            groups[pair].append(answer)
    hits, of, k, n = Fraction(0), Fraction(0), 0, 0
    for group in groups.values():
        kept = [answer for answer in group if counted(answer)]
        told = sum(1 for answer in kept if hit(answer))
        hits += Fraction(told, len(group))
        of += Fraction(len(kept), len(group))
        k, n = k + told, n + len(kept)
    return {"hits": hits, "of": of, "k": k, "n": n, "even": len({len(group) for group in groups.values()}) <= 1}


def _wave_asked(wave: Dict[str, Any]) -> Asked:
    words = {prompt["id"]: prompt.get("text") for prompt in wave["prompts"]}
    where = {slot["id"]: slot.get("location") for slot in wave.get("slots") or []}
    answers = _discovery(wave)
    return asked_pairs(words, answers, {answer["id"]: where.get(answer.get("slot_id")) for answer in answers})


def shared_pairs(wave: Dict[str, Any], before: Dict[str, Any]) -> Set[Pair]:
    """What two checks are compared on (`match`): each (question, assistant) whose buyer question both answered on that
    assistant, asked in the same words (a check's data object holds each question in the words it was asked: `wave.build`)
    and from the same place (its slots). The audit's second review, 6 Dec 2026: a question reworded between the two checks
    was compared as the same one; its backlog, the same day: so was one asked from another city."""
    return match(_wave_asked(wave), _wave_asked(before))[0]


def change(wave: Dict[str, Any], before: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """This check against the check before it, counted only over the answers both share: the questions asked on the same
    assistant in both, in the same words, from the same place (`match`; spec §4.15's matched questions, §9.2), each
    counted once (`weigh`). What each check asked (`now`, `before`), whether the two were asked alike (`same_way`: the
    slot log's settings, question by question), and on the shared answers the client's and every tracked brand's count
    with its move in points (signed: `points`, the arrow's way; from the shares each question counted once, `share` and
    `share_before`) and whether it is one to tell (`material`, `move`), and the sites whose citations moved that much,
    each over the shared answers that cite a site (`compared` False when one check's cite none). `shared.even`: every
    question has as many answers, so the counts read as the shares; `left_out`: this check's answers to questions asked
    in other words or from another place; `unknown_place`: those compared whose place one check doesn't record. None for
    a first check. 6 Dec 2026 (the user's "Make it all true"): the report compared the whole of a check on two assistants
    (15 answers) with the whole of one on four (40), and told "You rose to 4th place" and "visibility down 8 points" from
    it; the audit's backlog, the same day: repeat answers weighed a question more, and a city swapped was compared."""
    if before is None:
        return None
    now_all, then_all = _discovery(wave), _discovery(before)
    pairs, left, unknown = match(_wave_asked(wave), _wave_asked(before))

    def on(answers: List[Dict[str, Any]], kept: Set[Pair]) -> List[Dict[str, Any]]:
        return [answer for answer in answers if (answer["prompt_id"], answer["engine"]) in kept]

    now, then = on(now_all, pairs), on(then_all, pairs)
    everyone = weigh(now, pairs, lambda answer: True), weigh(then, pairs, lambda answer: True)
    known_before = {brand["id"] for brand in _tracked(before)}
    brands = []
    for brand in _tracked(wave):
        if brand["id"] not in known_before:
            continue

        def named(answer: Dict[str, Any], key: str = brand["id"]) -> bool:
            return any(mention["brand_id"] == key for mention in answer["mentions"])

        a, b = weigh(now, pairs, named), weigh(then, pairs, named)
        points, material = move(a["hits"], a["of"], b["hits"], b["of"])
        brands.append({"id": brand["id"], "name": brand["name"], "own": brand["own"], "now": a["k"], "before": b["k"], "points": points, "material": material, "share": share(a["hits"], a["of"]), "share_before": share(b["hits"], b["of"])})

    def cites(answer: Dict[str, Any]) -> bool:
        return bool(answer["citations"])

    cited_now, cited_then = [answer for answer in now if cites(answer)], [answer for answer in then if cites(answer)]
    counted_now = Counter(domain for answer in cited_now for domain in {citation["domain"] for citation in answer["citations"]})
    counted_then = Counter(domain for answer in cited_then for domain in {citation["domain"] for citation in answer["citations"]})
    # A site's move needs answers citing sites in both checks: none before is no share to move from, and every site
    # cited now would read as new (6 Dec 2026, the audit)
    sites = []
    for domain in sorted(set(counted_now) | set(counted_then)):

        def there(answer: Dict[str, Any], site: str = domain) -> bool:
            return any(citation["domain"] == site for citation in answer["citations"])

        a, b = weigh(now, pairs, there, cites), weigh(then, pairs, there, cites)
        points, material = move(a["hits"], a["of"], b["hits"], b["of"])
        if material:
            sites.append({"domain": domain, "now": a["k"], "before": b["k"], "points": points, "share": share(a["hits"], a["of"]), "share_before": share(b["hits"], b["of"])})
    sites.sort(key=lambda site: -abs(site["points"]))
    shared_engines = Counter(engine for _, engine in pairs)
    return {
        "before": {"id": before["wave"].get("id"), "collected_at": before["wave"].get("collected_at"), "answers": len(then_all), "engines": _by_engine(then_all)},
        "now": {"answers": len(now_all), "engines": _by_engine(now_all)},
        "same_way": before["wave"].get("settings_hash") == wave["wave"].get("settings_hash"),
        # The questions asked on the same assistant in both checks, by assistant, and the answers each check has on them
        "shared": {
            "questions": len({prompt for prompt, _ in pairs}),
            "engines": {engine: shared_engines[engine] for engine in [*ENGINE_ORDER, *sorted(set(shared_engines) - set(ENGINE_ORDER))] if shared_engines[engine]},
            "answers": len(now),
            "answers_before": len(then),
            # This check's answers among them: the evidence a change stands on
            "ids": [answer["id"] for answer in now],
            # The (question, assistant) pairs compared, each counted once; whether each has as many answers in each check
            "pairs": len(pairs),
            "even": everyone[0]["even"] and everyone[1]["even"],
            # This check's answers both checks asked but in other words or from another place: not compared
            "left_out": len(on(now_all, left)),
            # The compared answers whose place one check doesn't record (a check before the slot log)
            "unknown_place": len(on(now, unknown)),
        },
        "brands": brands,
        "sites": {"cited": len(cited_now), "cited_before": len(cited_then), "compared": bool(cited_now and cited_then), "rows": sites[:CHANGED_SITES]},
        "material": {"answers": MATERIAL_ANSWERS, "points": MATERIAL_POINTS},
    }
