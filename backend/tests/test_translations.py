"""The report in its reader's language (6 Dec 2026, the user: "I dont like the English, Russian, and Uzbek is mixed up in
the report"; asked, "Switch + set apart"): a project's questions, brand questions and topics put into the three
languages once and served with the report; what the assistants said stays word for word. The model is a stand-in, and
the businesses and questions are made up."""

from __future__ import annotations

from typing import Any, Dict, List

from sqlalchemy import delete

from app import engines, firstrun, projects, translate
from app.db import Brand, Project, Prompt, User

QUESTION = "Какая клиника лучше для чистки зубов за 300 000 сум?"
TOPIC = "чистка зубов"
BRAND_QUESTION = "Clinic Example haqida nima bilasiz?"


def _stand_in(calls: List[str]) -> Any:
    """The reading model: each text in three languages, one with a number it made up."""
    english = {
        QUESTION: "Which clinic is best for teeth cleaning for 300 000 soums?",
        TOPIC: "teeth cleaning",
        # A number the original doesn't have: the translation is dropped
        BRAND_QUESTION: "What do you know about Clinic Example in 2026?",
    }

    def read(instructions: str, content: str, name: str, schema: Dict[str, Any]) -> Any:
        calls.append(content)
        items = []
        for line in content.splitlines():
            index, text = line.split(": ", 1)
            items.append({"id": index, "uz": f"{text} (uz)", "ru": f"{text} (ru)", "en": english.get(text, text)})
        return {"items": items}, 0.0012

    return read


def test_questions_brand_questions_and_topics_get_three_languages(db: Any, monkeypatch: Any) -> None:
    owner = User(email="translations@example.test")
    db.add(owner)
    db.flush()
    project = Project(user_id=owner.id, category="tests", city="", country="UZ", brand_questions=[{"text": BRAND_QUESTION, "language": "uz"}], topics=[TOPIC])
    db.add(project)
    db.flush()
    db.add(Brand(project_id=project.id, name="Clinic Example", domain="clinic.example", aliases=[], own=True))
    db.add(Prompt(project_id=project.id, text=QUESTION, language="ru", topic=TOPIC))
    db.commit()
    calls: List[str] = []
    monkeypatch.setattr(engines, "read", _stand_in(calls))
    try:
        assert translate.texts_of(db, project) == [QUESTION, BRAND_QUESTION, TOPIC]
        usd = translate.translate(db, project)
        db.commit()
        assert usd == 0.0012 and len(calls) == 1
        kept = project.translations
        assert kept[QUESTION]["en"] == "Which clinic is best for teeth cleaning for 300 000 soums?"
        assert kept[TOPIC] == {"uz": f"{TOPIC} (uz)", "ru": f"{TOPIC} (ru)", "en": "teeth cleaning"}
        # A translation that writes a number its original doesn't have is not kept: the report shows the text as written
        assert BRAND_QUESTION not in kept
        assert translate.missing(project, translate.texts_of(db, project)) == [BRAND_QUESTION]
        # What is translated is kept: the next check asks only for what is missing
        translate.translate(db, project)
        assert calls[-1] == f"0: {BRAND_QUESTION}"
        # The report carries the translations of what it shows
        monkeypatch.setattr(projects, "_checks", lambda *args, **kwargs: [])
        report = projects.report(db, project)
        assert set(report["translations"]) == {QUESTION, TOPIC}
    finally:
        db.rollback()
        for table in (Prompt, Brand):
            db.execute(delete(table).where(table.project_id == project.id))
        db.execute(delete(Project).where(Project.id == project.id))
        db.execute(delete(User).where(User.id == owner.id))
        db.commit()


def test_a_brand_answer_keeps_its_own_words() -> None:
    answer = {"engine": "gemini", "language": "uz", "asked": BRAND_QUESTION, "text": "Clinic Example — Toshkentdagi stomatologiya.", "citations": [{"url": "https://clinic.example/", "title": "Clinic Example"}]}
    view = {"known": "knows", "statements": []}
    [shown] = firstrun._views([answer], [(view, 0.0)])
    # Shown word for word under its assistant in the report; the statements stay what the report counts
    assert shown["text"] == answer["text"] and shown["question"] == BRAND_QUESTION and shown["known"] == "knows"
