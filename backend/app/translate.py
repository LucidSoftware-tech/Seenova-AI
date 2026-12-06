"""The report's own words in its reader's language (6 Dec 2026, the user: "I dont like the English, Russian, and Uzbek
is mixed up in the report"; asked, they chose "Switch + set apart"). Every question a project asks (its buyer questions
and its brand questions) and every topic's name is put into Uzbek, Russian and English once, by the reading model, and
kept on the project (`Project.translations`: the text as written → its three languages). The report shows a question
in its reader's language, with the original set apart beside it.

What the assistants and the pages said is never translated here: it stays word for word, as evidence. Nor may a
translation write a number: one whose numbers differ from its original's is dropped, and the report shows the text as
written (report spec §10).
"""

from __future__ import annotations

import re
from typing import Dict, List

from sqlalchemy.orm import Session as Db

from . import engines, projects
from .db import Project
from .firstrun import STR, arr, obj

LANGUAGES = ("uz", "ru", "en")
# Texts a call: a project's questions and topics are a few dozen, so usually one call
BATCH = 40

RULES = """You translate short texts of one business's report on how AI assistants answer its customers: the questions customers ask an AI assistant, and the names of the topics the questions are grouped into.

Give every text in Uzbek (Latin script, with oʻ and gʻ), Russian and English. A text already in one of these languages is given unchanged in that language.

Keep every name of a business, brand, product, website, exam, city or district exactly as written, and every number, price and abbreviation. Keep the meaning and the register: a question stays a question, worded as a customer would ask it; a topic's name stays a short name in lower case. Answer for every id."""

SCHEMA = obj(items=arr(obj(id=STR, uz=STR, ru=STR, en=STR)))

NUMBER = re.compile(r"\d+")


def texts_of(db: Db, project: Project) -> List[str]:
    """What the report writes in the project's own languages: the questions it asks, its brand questions, its topics."""
    asked = [prompt for prompt in projects.prompts_of(db, project.id) if prompt.archived_at is None]
    texts = [prompt.text for prompt in asked]
    texts += [question.get("text", "") for question in project.brand_questions or [] if isinstance(question, dict)]
    texts += [prompt.topic for prompt in asked if prompt.topic]
    texts += [topic for topic in project.topics or [] if isinstance(topic, str)]
    return list(dict.fromkeys(text.strip() for text in texts if text and text.strip()))


def missing(project: Project, texts: List[str]) -> List[str]:
    """The texts without all three languages yet."""
    known = project.translations or {}
    return [text for text in texts if not all((known.get(text) or {}).get(language) for language in LANGUAGES)]


def _same_numbers(original: str, translated: str) -> bool:
    return sorted(NUMBER.findall(original)) == sorted(NUMBER.findall(translated))


def translate(db: Db, project: Project) -> float:
    """Every text of `texts_of` without its three languages, put into them; the project's translations kept. Returns
    the cost in US dollars. A call that fails leaves its texts as written: the report shows them so, and the next check
    tries again."""
    todo = missing(project, texts_of(db, project))
    if not todo:
        return 0.0
    known: Dict[str, Dict[str, str]] = dict(project.translations or {})
    usd = 0.0
    for start in range(0, len(todo), BATCH):
        batch = todo[start : start + BATCH]
        listed = "\n".join(f"{index}: {text}" for index, text in enumerate(batch))
        try:
            read, cost = engines.read(RULES, listed, "translations", SCHEMA)
        except engines.EngineError as error:
            print(f"translate: project {project.id}: {error}")
            continue
        usd += cost or 0.0
        for item in (read or {}).get("items") or []:
            try:
                text = batch[int(str(item.get("id", "")).strip())]
            except (ValueError, IndexError):
                continue
            put = {language: " ".join(str(item.get(language) or "").split()) for language in LANGUAGES}
            if all(put.values()) and all(_same_numbers(text, value) for value in put.values()):
                known[text] = put
    # A new dict, so the JSON column is saved
    project.translations = known
    return usd


__all__ = ["LANGUAGES", "missing", "texts_of", "translate"]
