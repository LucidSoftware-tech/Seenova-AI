"""Google's AI Overview as the third assistant (30 Nov 2026, the user's "Third assistant"): its text cleaned of Google's
marks, its cited pages at their real addresses, a refused call asked again, and a search with no overview recorded as
an outcome, never as a failure. Nothing reaches DataForSEO or Google: the replies are written here."""

from __future__ import annotations

import dataclasses
from typing import Any, Dict, List, Optional

import pytest
from sqlalchemy import delete, select

from app import engines, firstrun, serp, slots
from app.db import Slot

OVERVIEW_MARKDOWN = (
    "Для магазина в ` [Начало выделения] Узбекистане лучше бот с Telegram [Конец выделения] `.[[1]](https://google.com/goto?url=abc)"
    "\n\n- **[Stand-in Bot](https://google.com/goto?url=def)** . Работает с Payme."
)


def reply(items: List[Dict[str, Any]], code: int = 20000, cost: float = 0.004) -> Dict[str, Any]:
    return {"status_code": 20000, "tasks": [{"status_code": code, "status_message": "Ok." if code == 20000 else "error", "cost": cost, "result": [{"items": items}] if code == 20000 else None}]}


OVERVIEW = {
    "type": "ai_overview",
    "markdown": OVERVIEW_MARKDOWN,
    "references": [{"url": "https://google.com/goto?url=abc", "title": "Stand-in Bot", "source": "standin.example"}, {"url": "https://other.example/page", "title": "Other"}],
    "items": [{"references": [{"url": "https://other.example/page", "title": "Other again"}]}],
}


@pytest.fixture()
def dataforseo(monkeypatch: Any) -> List[Dict[str, Any]]:
    """DataForSEO's replies, given in order; the place list is Tashkent's; Google's links lead to a stand-in page."""
    replies: List[Dict[str, Any]] = []
    monkeypatch.setattr(serp, "settings", dataclasses.replace(serp.settings, dataforseo_login="stand-in", dataforseo_password="stand-in"))
    monkeypatch.setattr(serp, "place_of", lambda country, city: {"code": 1028523, "country": "UZ", "city": "Tashkent"})
    monkeypatch.setattr(serp, "_landing", lambda url: "https://standin.example/bots" if "google.com/goto" in url else url)
    monkeypatch.setattr(serp, "_call", lambda path, body=None, timeout=0: replies.pop(0))
    monkeypatch.setattr(serp.time, "sleep", lambda seconds: None)
    return replies


def test_the_overview_is_read_clean(dataforseo: List[Dict[str, Any]]) -> None:
    dataforseo.append(reply([{"type": "organic"}, OVERVIEW]))
    answer = serp.ask("Какой бот лучше?", "ru", "UZ", "Tashkent")
    assert answer["shown"] and answer["engine"] == "google_aio" and answer["usd"] == 0.004
    # The highlight's marks, the backticks around them and the citation links are gone; a link keeps its words
    assert "выделения" not in answer["text"] and "`" not in answer["text"] and "google.com" not in answer["text"]
    assert "Узбекистане лучше бот с Telegram" in answer["text"] and "Stand-in Bot" in answer["text"]
    # Each cited page once, Google's own link followed to its page
    assert [citation["url"] for citation in answer["citations"]] == ["https://standin.example/bots", "https://other.example/page"]


def test_an_answer_s_images_and_entities_are_cleaned() -> None:
    # As AI Mode answered on 5 Dec 2026: an image's Markdown before the text, an apostrophe written as HTML's entity
    text = serp.clean("![Toshkent klinikalari ro&#39;yxati](https://example.com/a.png)Toshkentda &quot;eng yaxshi&quot; klinika [Clinic](https://clinic.example) ro&#39;yxati")
    assert text == 'Toshkentda "eng yaxshi" klinika Clinic ro\'yxati'


def test_no_overview_is_an_outcome(dataforseo: List[Dict[str, Any]]) -> None:
    dataforseo.append(reply([{"type": "organic"}, {"type": "people_also_ask"}], cost=0.002))
    answer = serp.ask("Qaysi bot yaxshi?", "uz", "UZ", "Tashkent")
    assert engines.no_overview(answer) and answer["text"] == "" and answer["usd"] == 0.002


def test_a_refused_call_is_asked_again(dataforseo: List[Dict[str, Any]]) -> None:
    # Refused as unverified, then failed on Google's side, then answered: neither is charged
    dataforseo.extend([{"status_code": 40104, "status_message": "Please verify your account", "tasks": None}, reply([], code=40101), reply([OVERVIEW])])
    assert serp.ask("Какой бот лучше?", "ru", "UZ", "Tashkent")["shown"]
    dataforseo.extend([reply([], code=40501)])
    with pytest.raises(serp.SerpError):
        serp.ask("Какой бот лучше?", "ru", "UZ", "Tashkent")


def test_ai_mode_is_read_as_an_overview(dataforseo: List[Dict[str, Any]], monkeypatch: Any) -> None:
    """Google's AI Mode, the fourth assistant (5 Dec 2026): its answer comes as an `ai_overview` item on its own
    endpoint, and a search with no answer is an outcome of its own (`no_ai_answer`)."""
    paths: List[str] = []
    monkeypatch.setattr(serp, "_call", lambda path, body=None, timeout=0: (paths.append(path), dataforseo.pop(0))[1])
    dataforseo.append(reply([OVERVIEW]))
    answer = engines.ask("google_ai_mode", "Какой бот лучше?", "UZ", "Tashkent", "Asia/Tashkent", language="ru")
    assert paths == ["/serp/google/ai_mode/live/advanced"]
    assert answer["shown"] and answer["engine"] == "google_ai_mode" and answer["model"] == "google-ai-mode" and "page" not in answer
    assert "Узбекистане лучше бот с Telegram" in answer["text"] and len(answer["citations"]) == 2
    dataforseo.append(reply([], cost=0.004))
    assert engines.no_overview(serp.ask_ai_mode("Qaysi bot yaxshi?", "uz", "UZ", "Tashkent"))
    assert (engines.nothing_shown("google_ai_mode"), engines.nothing_shown("google_aio")) == ("no_ai_answer", "no_ai_overview")
    assert slots.location("google_ai_mode", "UZ", "Tashkent", "Asia/Tashkent")["how"] == "serp_location"


QUESTIONS = [{"text": f"Stand-in question {number}?", "language": "ru" if number <= 2 else "uz", "topic": "stand-in"} for number in range(1, 5)]
NOT_SHOWN = {QUESTIONS[1]["text"]}


def stand_in_ask(engine: str, question: str, country: str, city: str, timezone: str, language: Optional[str] = None) -> Dict[str, Any]:
    assert language in ("ru", "uz"), "every search is told its question's language"
    if question in NOT_SHOWN:
        return {"engine": engine, "model": serp.MODEL, "text": "", "citations": [], "searches": [question], "usd": 0.002, "shown": False}
    return {"engine": engine, "model": serp.MODEL, "text": f"An overview for {question}", "citations": [], "searches": [question], "usd": 0.004, "shown": True}


def stand_in_model(instructions: str, content: str, name: str, schema: Any) -> Any:
    return {"answer_reading": {"businesses": []}, "name_groups": {"groups": []}, "brand_view": {"known": "unknown", "statements": []}, "first_conclusion": {"uz": "-", "ru": "-", "en": "-"}}[name], 0.0


def test_a_first_check_records_a_search_without_an_overview(db: Any, monkeypatch: Any) -> None:
    monkeypatch.setattr(engines, "ask", stand_in_ask)
    monkeypatch.setattr(engines, "read", stand_in_model)
    monkeypatch.setattr(engines, "write", stand_in_model)
    who = {"name": "Stand-in Co", "aliases": [], "category": "stand-ins", "city": "", "cityEn": "", "country": "UZ", "description": "", "services": [], "questions": QUESTIONS, "competitors": [], "brandQuestions": []}
    draft = {"who": who, "country": "UZ", "own": "stand-in.example", "checks": [], "siteText": "", "brandQuestions": []}
    first_run_id = "stand-in-aio-first-run"
    try:
        firstrun.check(draft, firstrun.confirmed_of(draft), lambda *step: None, ["google_aio"], log=slots.SlotLog(first_run_id=first_run_id))
        db.expire_all()
        found = {slot.question_index: slot for slot in db.scalars(select(Slot).filter_by(first_run_id=first_run_id))}
        assert len(found) == 4 and all(slot.surface == "serp_api" and slot.location["how"] == "serp_location" for slot in found.values())
        assert (found[1].status, found[1].reason, float(found[1].cost_usd)) == ("excluded", "no_ai_overview", 0.002)
        assert [found[index].status for index in (0, 2, 3)] == ["completed"] * 3
        assert not [slot for slot in found.values() if slot.status == "failed"]
    finally:
        db.execute(delete(Slot).where(Slot.first_run_id == first_run_id))
        db.commit()
