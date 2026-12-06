"""The Telegram digest (report spec §4.15, Phase 0 item 0.8): at most six lines in the client's language, every
number from the check's data object and its metrics, one link. There is no Telegram bot: the digest is copied by
hand from Hisobotlar or the Free Snapshot, and opens the report's email (the user's choice, 21 Nov 2026).

    Seenova · <brand> · <date> · <assistants>
    In AI answers: <brand> k/n (baseline, or what it was at the check before)
    Most named instead of you: <competitors> k/n
    Biggest change: <one line over the questions asked the same way in both checks, or no change>
    This week's action: <one line and its owner, or monitoring>
    Full report: <link>
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session as Db

from . import fixes, metrics, projects, wave
from .db import Project, Run
from .engines import ENGINE_NAMES

# A change the digest reports: a tracked brand's count on the same questions moved by 2 answers or more and its share by
# 10 points or more (the user's choice, 22 Nov 2026, after the first 3-run check called "1/30, was 1/10" the biggest
# change: one answer either way). Anything less is "no material change" (spec §4.15). The report's "what changed" uses
# the same rule since 6 Dec 2026 (`metrics.change`), so the two are kept in one place
MATERIAL_ANSWERS = metrics.MATERIAL_ANSWERS
MATERIAL_POINTS = metrics.MATERIAL_POINTS

WORDS: Dict[str, Dict[str, Any]] = {
    "en": {
        "months": ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
        "date": "{day} {month} {year}",
        "and": "and",
        "visibility": "In AI answers: {brand} {named}/{answers} ({change})",
        "baseline": "baseline",
        "was": "was {named}/{answers}",
        "wasOther": "was {named}/{answers}, asked another way",
        "instead": "Most named instead of you: {names} {named}/{answers}",
        "nobody": "Most named instead of you: no tracked competitor",
        "change": "Biggest change: {name} {named}/{answers}, was {before}/{of} on the same questions",
        "byQuestion": " (each question counted once: {before}% → {now}%)",
        "first": "Biggest change: none yet, this is the first check",
        "same": "Biggest change: no material change on the same questions",
        "unmatched": "Biggest change: can't compare, no question was asked the same way in both checks",
        "action": "This week's action: {title} ({owner})",
        "monitoring": "This week's action: no confirmed action, monitoring",
        "report": "Full report: {link}",
        "owners": {"listing": "Marketing", "content": "Content", "technical": "Developer", "fact": "Marketing"},
        "titles": {
            "listing": "get listed on {domain}",
            "content": "write a page about “{topic}”",
            "fact": "correct “{claim}”",
            "ai_bots_blocked": "let AI bots read the website",
            "prices_as_images": "write the prices as text",
            "no_business_markup": "add business markup to the website",
            "contacts_missing": "put the contacts on the website",
            "technical": "fix the website",
        },
    },
    "ru": {
        "months": ["янв", "фев", "мар", "апр", "мая", "июн", "июл", "авг", "сен", "окт", "ноя", "дек"],
        "date": "{day} {month} {year}",
        "and": "и",
        "visibility": "В ответах ИИ: {brand} {named}/{answers} ({change})",
        "baseline": "первая проверка",
        "was": "было {named}/{answers}",
        "wasOther": "было {named}/{answers}, спрашивали иначе",
        "instead": "Чаще всего вместо вас: {names} {named}/{answers}",
        "nobody": "Чаще всего вместо вас: ни один отслеживаемый конкурент",
        "change": "Главное изменение: {name} {named}/{answers}, было {before}/{of} на тех же вопросах",
        "byQuestion": " (каждый вопрос учтён один раз: {before}% → {now}%)",
        "first": "Главное изменение: пока нет, это первая проверка",
        "same": "Главное изменение: на тех же вопросах без заметных изменений",
        "unmatched": "Главное изменение: сравнить нельзя, ни один вопрос не задавали одинаково в обеих проверках",
        "action": "Действие недели: {title} ({owner})",
        "monitoring": "Действие недели: подтверждённого действия нет, наблюдаем",
        "report": "Полный отчёт: {link}",
        "owners": {"listing": "маркетинг", "content": "контент", "technical": "разработчик", "fact": "маркетинг"},
        "titles": {
            "listing": "разместиться на {domain}",
            "content": "написать страницу о «{topic}»",
            "fact": "исправить «{claim}»",
            "ai_bots_blocked": "открыть сайт для ИИ-ботов",
            "prices_as_images": "написать цены текстом",
            "no_business_markup": "добавить на сайт разметку компании",
            "contacts_missing": "разместить контакты на сайте",
            "technical": "исправить сайт",
        },
    },
    "uz": {
        "months": ["yanvar", "fevral", "mart", "aprel", "may", "iyun", "iyul", "avgust", "sentabr", "oktabr", "noyabr", "dekabr"],
        "date": "{day}-{month}, {year}",
        "and": "va",
        "visibility": "AI javoblarida: {brand} {named}/{answers} ({change})",
        "baseline": "birinchi tekshiruv",
        "was": "avval {named}/{answers}",
        "wasOther": "avval {named}/{answers}, boshqacha soʻralgan",
        "instead": "Sizning oʻrningizga eng koʻp: {names} {named}/{answers}",
        "nobody": "Sizning oʻrningizga eng koʻp: kuzatilayotgan raqobatchi yoʻq",
        "change": "Eng katta oʻzgarish: {name} {named}/{answers}, oʻsha savollarda avval {before}/{of}",
        "byQuestion": " (har bir savol bir marta hisoblangan: {before}% → {now}%)",
        "first": "Eng katta oʻzgarish: hali yoʻq, bu birinchi tekshiruv",
        "same": "Eng katta oʻzgarish: oʻsha savollarda sezilarli oʻzgarish yoʻq",
        "unmatched": "Eng katta oʻzgarish: solishtirib boʻlmaydi, ikkala tekshiruvda bir xil soʻralgan savol yoʻq",
        "action": "Haftaning harakati: {title} ({owner})",
        "monitoring": "Haftaning harakati: tasdiqlangan harakat yoʻq, kuzatamiz",
        "report": "Toʻliq hisobot: {link}",
        "owners": {"listing": "marketing", "content": "kontent", "technical": "dasturchi", "fact": "marketing"},
        "titles": {
            "listing": "{domain} saytiga joylashish",
            "content": "«{topic}» haqida sahifa yozish",
            "fact": "«{claim}» xatosini tuzatish",
            "ai_bots_blocked": "saytni AI botlarga ochish",
            "prices_as_images": "narxlarni matn bilan yozish",
            "no_business_markup": "saytga biznes belgilarini qoʻshish",
            "contacts_missing": "saytga kontaktlarni joylash",
            "technical": "saytni tuzatish",
        },
    },
}


def _names(names: List[str], words: Dict[str, Any]) -> str:
    return names[0] if len(names) == 1 else f"{', '.join(names[:-1])} {words['and']} {names[-1]}"


def _title(action: Dict[str, Any], words: Dict[str, Any]) -> str:
    titles = words["titles"]
    kind = action.get("kind", "")
    if kind == "listing":
        return titles["listing"].format(domain=action.get("domain", ""))
    if kind == "content":
        return titles["content"].format(topic=action.get("topic", ""))
    if kind == "fact":
        return titles["fact"].format(claim=action.get("claim", ""))
    return titles.get(str(action.get("check")), titles["technical"])


def render(built: Dict[str, Any], computed: Dict[str, Any], language: str, link: str, previous: Optional[Dict[str, Any]] = None, action: Optional[Dict[str, Any]] = None) -> str:
    """The six lines of a check, from its data object (`built`) and metrics (`computed`); `previous` is the check
    before's (`{"wave": its data object, "metrics": its metrics}`), `action` the plan's first open action
    (`fixes.action_json`). No number is written here that the data objects, their metrics or the check's date don't
    hold. The visibility line says when the check before was asked another way (its settings differ, spec §9.2);
    the biggest change is counted only over the questions asked on the same assistant in both checks (spec §4.15:
    "matched questions")."""
    words = WORDS.get(language, WORDS["uz"])
    brand = built["project"]["brand"]["name"]
    year, month, day = built["wave"]["collected_at"][:10].split("-")
    date = words["date"].format(day=int(day), month=words["months"][int(month) - 1], year=year)
    engines = ", ".join(ENGINE_NAMES.get(row["engine"], row["engine"]) for row in computed["scope"]["engines"])
    seen = computed["visibility"]
    rows = {row["id"]: row for row in computed["brands"]["rows"]}

    lines = [" · ".join(part for part in ("Seenova", brand, date, engines) if part)]
    # The check before compared by the report's own rule (`metrics.change`: the same question on the same assistant, in
    # the same words, from the same place, each counted once), so the digest never tells another number
    compared = metrics.change(built, previous["wave"]) if previous else None
    if previous and compared:
        before = previous["metrics"]["visibility"]
        change = words["was" if compared["same_way"] else "wasOther"].format(named=before["named"], answers=before["answers"])
    else:
        change = words["baseline"]
    lines.append(words["visibility"].format(brand=brand, named=seen["named"], answers=seen["answers"], change=change))

    top = computed["brands"]["rivals_top"]["named"]
    if top["value"] > 0:
        lines.append(words["instead"].format(names=_names([rows[key]["name"] for key in top["ids"]], words), named=top["value"], answers=seen["answers"]))
    else:
        lines.append(words["nobody"])

    if compared is None:
        lines.append(words["first"])
    elif not compared["shared"]["answers"]:
        lines.append(words["unmatched"])
    else:
        # The tracked brand whose share moved most, in whole points by the one rounding rule, of those whose move is
        # material: one answer either way is never a change, and a question answered more often weighs no more
        moves = [(abs(row["points"]), row["id"]) for row in compared["brands"] if row["material"] and row["points"] is not None]
        if moves:
            row = next(row for row in compared["brands"] if row["id"] == max(moves)[1])
            shared = compared["shared"]
            line = words["change"].format(name=rows[row["id"]]["name"] if row["id"] in rows else row["name"], named=row["now"], answers=shared["answers"], before=row["before"], of=shared["answers_before"])
            # Questions answered unevenly: the counts are what came, the move is each question's (`shared.even`)
            lines.append(line if shared["even"] else line + words["byQuestion"].format(before=row["share_before"], now=row["share"]))
        else:
            lines.append(words["same"])

    lines.append(words["action"].format(title=_title(action, words), owner=words["owners"].get(action.get("kind", ""), words["owners"]["technical"])) if action else words["monitoring"])
    lines.append(words["report"].format(link=link))
    return "\n".join(lines)


def for_run(db: Db, project: Project, run_id: str, language: str, link: str) -> str:
    """A check's digest as it is sent: with the check before it for the change, and the plan's first open action."""
    found = wave.payload(db, project, run_id)
    done = list(db.scalars(select(Run).where(Run.project_id == project.id, Run.status == "done").order_by(Run.collected_at)))
    index = next((at for at, run in enumerate(done) if run.id == found["wave"]["wave"]["id"]), None)
    # The check before, without its own comparison (`wave.payload` would build the one before it too), with the brands
    # of this check's report as it was issued
    view = projects.view_of(db, project, done[index]) if index is not None else None
    then = wave.build(db, project, done[index - 1].id, view) if index else None
    previous = {"wave": then, "metrics": metrics.compute(then)} if then else None
    # The plan's first open action as the check's report was issued (`fixes.listed`)
    action = next((item for item in fixes.listed(db, project, done[index].id if index is not None else None) if item["status"] in ("new", "in_progress")), None)
    return render(found["wave"], found["metrics"], language, link, previous, action)
