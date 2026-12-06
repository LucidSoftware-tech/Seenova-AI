"""Spec §11.1, the Phase 0 acceptance tests, on the baseline client's first check.

Each is expected to fail until the Phase 0 item named in its mark is built. `xfail_strict` (pytest.ini) makes
one that starts passing fail the run until its mark is taken off, so a mark never outlives its item.

What the page tests read, the report marks as each part is built:
- `data-metric="<key>"` on the element that shows a value: `headline`, `scope.<name>`, `brand.<id>.<name>`,
  `claims.<verdict>`, `share_of_voice`; a brand's `mentions` sits on its name with `data-k`, `data-n` and `data-tie`
  (its row: brands named equally often share one);
- `data-block="<name>"` on a block: `branded`, `top-finding`, `single-run-note`;
- `data-domain` and `data-type` on a cited site's row;
- `data-answer` (the answer's id), `data-engine` and `data-date` on an answer inside an evidence block;
- `data-k` and `data-n` on the element whose percentage stands on that count;
- `data-example` on a glossary example.
These keys are a first proposal: the item that builds a part may rename them here with it.

Names, counts and texts come from the local fixture (`baseline.expected.json`), never from this file: the
repository is public. The page tests start their own servers: `pytest -m page`.
"""

from __future__ import annotations

import json
import math
import re
from typing import Any, Dict, Set

import pytest

from pagetools import HIDDEN, Node, Page

page = pytest.mark.page
# The composite as the report writes it today: "N/100", "N out of 100"
COMPOSITE = re.compile(r"\b\d{1,3}\s*(?:/|out of)\s*100\b")


def todo(item: str, what: str) -> Any:
    return pytest.mark.xfail(reason=f"Phase 0 {item}: {what}")


def read_aloud(report_page: Page) -> str:
    """Everything a reader meets: the text, and what a screen reader says for a picture."""
    return " ".join([report_page.text, *(node.attrs["aria-label"] for node in report_page.root.find_all("aria-label"))])


def plain_words(text: str) -> Set[str]:
    """An answer's words, without the addresses of its Markdown links."""
    return set(re.findall(r"\w+", re.sub(r"\(https?://[^)\s]*\)", " ", text).lower()))


def text_outside(node: Node, attr: str) -> str:
    """A block's text, leaving out every element that carries `attr`."""
    parts = []

    def visit(current: Node) -> None:
        for child in current.children:
            if isinstance(child, str):
                parts.append(child)
            elif child.tag not in HIDDEN and attr not in child.attrs:
                visit(child)

    visit(node)
    return " ".join(" ".join(parts).split())


def numbers_in(value: Any) -> Set[str]:
    """Every number written anywhere in a value, as text."""
    if isinstance(value, dict):
        return set().union(*(numbers_in(item) for item in value.values())) if value else set()
    if isinstance(value, (list, tuple)):
        return set().union(*(numbers_in(item) for item in value)) if value else set()
    if isinstance(value, bool) or value is None:
        return set()
    if isinstance(value, (int, float)):
        return {str(int(value)), str(value)}
    return set(re.findall(r"\d+", str(value)))


# --- the scope card (0.1) -------------------------------------------------------------------------------


@page
def test_the_scope_card_counts(report_page: Page, expected: Dict[str, Any]) -> None:
    scope = expected["scope"]
    shown = {key: report_page.number(f"scope.{key}") for key in ("discovery_prompts", "slots", "completed", "excluded", "failed")}
    assert shown == {key: scope[key] for key in shown}
    assert {engine: report_page.number(f"scope.engine.{engine}") for engine in scope["completed_by_engine"]} == scope["completed_by_engine"]
    assert {language: report_page.number(f"scope.language.{language}") for language in scope["answers_by_language"]} == scope["answers_by_language"]
    # The excluded slots say why, and Gemini's answers without a search are said (the user's decisions, 21 Nov 2026)
    assert report_page.metric("scope.excluded_reason")
    assert report_page.fraction("scope.searched.gemini") == tuple(scope["gemini_searched"])


@page
def test_the_scope_card_lists_the_slot_logs_assistants(report_page: Page, site: Any, baseline: Dict[str, Any], run_id: str) -> None:
    logged = {slot["engine"] for slot in site.api(f"/projects/{baseline['project_id']}/waves/{run_id}")["wave"]["slots"]}
    shown = {key.rsplit(".", 1)[1] for key in report_page.metric_keys("scope.engine.")}
    assert logged and shown == logged


@page
def test_the_report_counts_its_answers_one_way(report_page: Page) -> None:
    """Defect 2, three denominators for one panel: the scope card counts from the slot log, no sentence counts
    "of every 10 answers", and the method no longer says every question is asked several times."""
    assert "several times" not in report_page.text
    # The whole number: the glossary's "42 of every 100" is an example, for 0.9
    assert not re.search(r"\bof every 10\b", report_page.text)


def test_every_chatgpt_slot_is_located(db: Any, project: Any, run_id: str, expected: Dict[str, Any]) -> None:
    from app import wave

    slots = [slot for slot in wave.build(db, project, run_id)["slots"] if slot["engine"] == "chatgpt"]
    assert slots and all(slot["location"]["set"] and slot["location"]["country"] == expected["location_country"] for slot in slots)


# --- counts, not a composite (0.2) ----------------------------------------------------------------------


@page
def test_no_overall_score_anywhere(report_page: Page, site: Any, baseline: Dict[str, Any]) -> None:
    assert not COMPOSITE.search(read_aloud(report_page))
    assert "conditionHistory" not in site.api(f"/projects/{baseline['project_id']}/report")


@page
def test_the_headline_is_a_count(report_page: Page, expected: Dict[str, Any]) -> None:
    assert report_page.fraction("headline") == tuple(expected["headline"])


@page
def test_the_clients_sentiment_and_accuracy_are_na(report_page: Page, brand_ids: Dict[str, str], expected: Dict[str, Any]) -> None:
    assert report_page.metric(f"brand.{brand_ids[expected['brand']]}.sentiment") == "N/A"
    # No accuracy is worked out of a tone that wasn't measured
    assert all(report_page.metric(key) == "N/A" for key in report_page.metric_keys("accuracy"))


@page
def test_rivals_named_once_are_tied_without_place_tone_or_share(report_page: Page, brand_ids: Dict[str, str], expected: Dict[str, Any]) -> None:
    first, second = (brand_ids[name] for name in expected["tied_at_one"])
    answers = expected["scope"]["completed"]
    assert report_page.fraction(f"brand.{first}.mentions") == report_page.fraction(f"brand.{second}.mentions") == (1, answers)
    # Tied: they share one row of the competitors' list (since 29 Nov 2026 it shows no rank number, ties grouped)
    ties = [report_page.root.find("data-metric", f"brand.{brand}.mentions") for brand in (first, second)]
    assert all(node is not None and "data-tie" in node.attrs for node in ties)
    assert ties[0].attrs["data-tie"] == ties[1].attrs["data-tie"]
    assert not re.search(r"#\d", report_page.text)
    assert not re.search(r"\b100\s*/\s*100\b", report_page.text)
    assert "too few mentions" in (report_page.metric("share_of_voice") or "")


# --- every brand, counts behind every share, the branded check apart (0.3) ------------------------------


@page
def test_every_tracked_brand_is_shown_with_its_count(report_page: Page, brand_ids: Dict[str, str], expected: Dict[str, Any]) -> None:
    """Passes since 0.2 (21 Nov 2026): the competitors' table lists every tracked brand with its count, at 0/n too."""
    answers = expected["scope"]["completed"]
    shown = {name: report_page.fraction(f"brand.{brand_ids[name]}.mentions") for name in expected["competitors"]}
    assert shown == {name: (count, answers) for name, count in expected["competitors"].items()}


@page
def test_the_brand_question_check_is_labelled_and_apart(report_page: Page, expected: Dict[str, Any]) -> None:
    assert report_page.block("branded") is not None
    assert {verdict: report_page.number(f"claims.{verdict}") for verdict in expected["claims"]} == expected["claims"]
    # Its answers aren't counted among the buyers' answers
    assert report_page.fraction("headline") == tuple(expected["headline"])


def test_a_share_is_rounded_once_half_up() -> None:
    from app.metrics import share

    assert [share(24, 26), share(1, 15), share(0, 15), share(1, 8)] == [92, 7, 0, 13]


@page
def test_every_percentage_equals_its_count(report_page: Page) -> None:
    shown = report_page.percentages()
    assert shown
    for value, k, n in shown:
        assert k is not None and n, f"{value}% stands without its count"
        assert float(value.replace(",", ".")) == math.floor(k / n * 100 + 0.5), f"{value}% shown for {k}/{n}"


# --- domain types and the actions they allow (0.4) ------------------------------------------------------


@page
def test_every_cited_domain_typed_and_no_action_on_platform_docs(report_page: Page, site: Any, baseline: Dict[str, Any], expected: Dict[str, Any]) -> None:
    types = report_page.domains()
    assert len(types) == expected["cited_domains"] and all(types.values())
    actions = json.dumps(site.api(f"/projects/{baseline['project_id']}/actions"))
    for domain in expected["platform_docs"]:
        assert types[domain] == "platform_docs"
        assert domain not in actions


# --- evidence (0.5) -------------------------------------------------------------------------------------


@page
def test_the_top_finding_opens_both_answers(report_page: Page, baseline: Dict[str, Any], expected: Dict[str, Any]) -> None:
    block = report_page.block("top-finding")
    assert block is not None and expected["top_finding"]["prompt"] in block.text
    shown = block.find_all("data-answer")
    assert len(shown) == expected["top_finding"]["answers"]
    answers = {answer["id"]: answer for answer in baseline["tables"]["answers"]}
    for node in shown:
        answer = answers[node.attrs["data-answer"]]
        assert node.attrs.get("data-engine") == answer["engine"] and node.attrs.get("data-date")
        # The whole answer, not its beginning
        words = plain_words(answer["text"])
        assert len(words & plain_words(node.text)) >= 0.95 * len(words)
        cited = {citation["url"] for citation in baseline["tables"]["citations"] if citation["answer_id"] == answer["id"]}
        assert cited <= set(node.links())


@page
def test_every_evidence_card_names_its_channel_and_place(report_page: Page, baseline: Dict[str, Any]) -> None:
    # Spec rule 3 and §4.13: every answer opened as evidence says where it comes from (its slot's surface) and
    # what the assistant was told of the customer's place (its slot's location), the top finding's two included. The
    # answers are under their questions in the questions section since 6 Dec 2026 (the evidence section until then)
    evidence = report_page.section("appendix")
    finding = report_page.block("top-finding")
    assert evidence is not None and finding is not None
    cards = evidence.find_all("data-answer") + finding.find_all("data-answer")
    # The fixture's answers are the buyer answers: every one has its card in the questions section
    assert len(evidence.find_all("data-answer")) == len(baseline["tables"]["answers"])
    # The baseline was asked before 0.7: ChatGPT with its search tool's location, Gemini told the place in a sentence
    said = {"chatgpt": ("web search on", "asked as from"), "gemini": ("Google Search on", "told the place only in its instructions")}
    for card in cards:
        surface, location = card.find("data-field", "surface"), card.find("data-field", "location")
        assert surface is not None and location is not None
        channel, place = said[card.attrs["data-engine"]]
        assert surface.text == channel and location.text.startswith(place)


# --- the Free Snapshot and the digest (0.8) -------------------------------------------------------------


@page
def test_the_snapshot_says_it_is_one_run(site: Any, baseline: Dict[str, Any]) -> None:
    first_run = baseline["tables"]["first_runs"][0]["id"]
    assert site.page(f"/en/snapshot/{first_run}").block("single-run-note") is not None


def test_the_digest_is_six_lines_of_known_numbers(db: Any, project: Any, run_id: str) -> None:
    from app import digest, metrics, wave

    built = wave.build(db, project, run_id)
    computed = metrics.compute(built)
    link = "https://example.test/report"
    text = digest.render(built, computed, language="en", link=link)
    assert 0 < len(text.strip().splitlines()) <= 6
    known = numbers_in(computed) | numbers_in(built["wave"]["collected_at"])
    assert set(re.findall(r"\d+", text.replace(link, ""))) <= known


# --- the template (0.9) ---------------------------------------------------------------------------------
# The audit's skipped numbers and empty headings (spec §3.2, defect 13) don't show on today's page of the
# baseline (21 Nov 2026: sections 1 to 13 in English and Uzbek, every heading with content under it), so
# these two pass and stay as guards; 0.9 checks the PDF's text as well.


@page
def test_the_sections_are_numbered_without_gaps(report_page: Page) -> None:
    numbers = report_page.section_numbers()
    assert numbers and numbers == list(range(1, len(numbers) + 1))


@page
def test_no_heading_stands_empty(report_page: Page) -> None:
    assert report_page.empty_headings() == []


@page
def test_a_check_with_nothing_to_show_says_why(db: Any, site: Any, baseline: Dict[str, Any]) -> None:
    """Spec defect 13: an explicit empty state ("No data: reason") in the place of a bare heading or a table of
    headings alone, on a made-up check where nothing is cited, nobody is named and no brand question was asked."""
    import empty_check

    project_id = empty_check.make(db, baseline["tables"]["projects"][0]["user_id"])
    try:
        shown = site.page(f"/en/projects/{project_id}/report")
        assert shown.empty_headings() == []
        assert shown.section_numbers() == list(range(1, len(shown.section_numbers()) + 1))
        sources = shown.section("sources")
        assert sources is not None and "No data: no answer in this check cited a site." in sources.text
        assert not any(node.tag == "table" for node in sources.walk())
        topics = shown.block("topics-unranked")
        assert topics is not None and "aren't ranked" in topics.text
        assert "No tracked business is named in any buyer answer yet" in shown.block("top-finding").text
    finally:
        empty_check.remove(db, project_id)


@page
def test_a_check_naming_only_businesses_not_tracked_says_who(db: Any, site: Any, baseline: Dict[str, Any]) -> None:
    """The audit of 6 Dec 2026: where the answers named businesses the client doesn't track and no tracked one, the
    summary's top finding (on the Free Snapshot too) said "the shelf is open to whoever gets there first"."""
    import empty_check

    project_id = empty_check.make(db, baseline["tables"]["projects"][0]["user_id"], others=["Zeta Shop"])
    try:
        shown = site.page(f"/en/projects/{project_id}/report")
        finding = shown.block("top-finding").text
        assert "Zeta Shop (3)" in finding and "of 3 answers" in finding
        assert "whoever gets there first" not in shown.text and "a chance to be the first" not in shown.text
    finally:
        empty_check.remove(db, project_id)


@page
def test_a_fact_check_that_failed_reads_as_not_checked(db: Any, site: Any, baseline: Dict[str, Any]) -> None:
    """The audit's second review of 6 Dec 2026: answers whose check against the owner's facts failed left the report
    saying "No wrong fact was found in this check". The report says how many couldn't be checked, never "none found"."""
    import empty_check
    from sqlalchemy import select

    from app.db import Run

    project_id = empty_check.make(db, baseline["tables"]["projects"][0]["user_id"])
    try:
        run = db.scalar(select(Run).where(Run.project_id == project_id))
        run.facts_checked, run.facts_unchecked = False, 2
        db.commit()
        shown = site.page(f"/en/projects/{project_id}/report")
        assert "2 answers naming you couldn’t be checked against your facts" in shown.block("facts-unchecked").text
        assert "2 answers couldn’t be checked against your facts." in shown.text
        assert "No wrong fact was found" not in shown.text and "No wrong facts about you were found" not in shown.text
    finally:
        empty_check.remove(db, project_id)


@page
def test_a_checks_report_shows_what_it_was_issued_with(db: Any, site: Any, baseline: Dict[str, Any]) -> None:
    """The audit's last finding (6 Dec 2026): a check's report read the plan and the competitors as they stand, so it
    changed after it was sent. Issued with one action to do and its competitor, then the action done, another added and
    the competitor removed: the report shows the plan and the competitor it was issued with, and says when."""
    import empty_check
    from sqlalchemy import select

    from app import fixes, projects
    from app.db import Action, Project, Run, now

    project_id = empty_check.make(db, baseline["tables"]["projects"][0]["user_id"])
    try:
        project = db.get(Project, project_id)
        db.add(Action(project_id=project_id, key="technical:no_faq", kind="technical", details={"check": "no_faq"}, impact="low"))
        db.flush()
        fixes.issue(db, project, db.scalar(select(Run).where(Run.project_id == project_id)))
        db.commit()
        done = db.scalar(select(Action).where(Action.project_id == project_id))
        done.status, done.done_at = "done", now()
        db.add(Action(project_id=project_id, key="technical:no_sitemap", kind="technical", details={"check": "no_sitemap"}, impact="low"))
        projects.remove_competitor(db, project, next(brand.id for brand in projects.brands_of(db, project_id) if not brand.own))
        db.commit()
        # The plan as it stands has both, the first done
        assert sorted(action["status"] for action in fixes.listed(db, project)) == ["done", "new"]
        shown = site.page(f"/en/projects/{project_id}/report")
        assert "0 of 1 actions done" in shown.text and "1 of 2 actions done" not in shown.text
        assert "The plan as it stood on " in shown.text
        assert "Other Co" in shown.text
    finally:
        empty_check.remove(db, project_id)


@page
def test_questions_answered_unevenly_are_compared_each_once(db: Any, site: Any, baseline: Dict[str, Any]) -> None:
    """The audit's backlog (6 Dec 2026): a check with more answers to one question than the check before compared by the
    answers alone, so repeats moved a share by themselves. The check after answers the first question three times: what
    changed shows what came, each line with the shares every question counted once, and says why."""
    import datetime

    import empty_check
    from sqlalchemy import select

    from app.db import Answer, Prompt, Run

    project_id = empty_check.make(db, baseline["tables"]["projects"][0]["user_id"])
    try:
        first = db.scalar(select(Run).where(Run.project_id == project_id))
        prompts = list(db.scalars(select(Prompt).where(Prompt.project_id == project_id).order_by(Prompt.position)))
        later = Run(project_id=project_id, kind="weekly", status="done", collected_at=first.collected_at + datetime.timedelta(days=7), method=first.method, sources={}, brand_view=[], answered=5, total=5)
        db.add(later)
        db.flush()
        for prompt, count in zip(prompts, (3, 1, 1)):
            db.add_all(Answer(run_id=later.id, prompt_id=prompt.id, engine="chatgpt", sample=sample, model="stand-in", text=f"There are many shops. {prompt.text}", searches=[]) for sample in range(1, count + 1))
        db.commit()
        shown = site.page(f"/en/projects/{project_id}/report?run={later.id}")
        assert "Each question counts once" in shown.block("change-scope").text
        assert "(each question counted once: 0% → 0%)" in shown.text
    finally:
        empty_check.remove(db, project_id)


@page
def test_the_pdf_numbers_its_sections_without_gaps(site: Any, baseline: Dict[str, Any], tmp_path: Any) -> None:
    """The printed report (0.9 checks the paper too): its section titles, written in capitals, run 1, 2, 3...
    without a gap, read from the PDF Chrome prints of the report's page."""
    import shutil
    import subprocess

    from pypdf import PdfReader

    chrome = next((path for path in ("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", shutil.which("chromium"), shutil.which("google-chrome")) if path and shutil.os.path.exists(path)), None)
    if chrome is None:
        pytest.skip("no Chrome on this computer")
    target = tmp_path / "report.pdf"
    url = f"{site.web_url}/en/projects/{baseline['project_id']}/report"
    subprocess.run([chrome, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", "--virtual-time-budget=20000", f"--print-to-pdf={target}", url], capture_output=True, timeout=240)
    text = "\n".join(page.extract_text() or "" for page in PdfReader(str(target)).pages)
    numbers = [int(match.group(1)) for match in re.finditer(r"^(\d{1,2})\.\s*([^a-zа-яё\n]{4,})$", text, re.MULTILINE)]
    assert numbers and numbers == list(range(1, len(numbers) + 1)), numbers


@page
def test_the_glossary_examples_are_marked(report_page: Page) -> None:
    """Passes since 0.2 (21 Nov 2026): the definitions were rewritten without the score, and hold no example number."""
    glossary = report_page.section("glossary")
    assert glossary is not None
    assert not re.search(r"\d+\s*%", text_outside(glossary, "data-example"))
