"""The email a project's owner gets when the team changes the project's plan on the admin page (7 Dec 2026, the user: "I
can give any plan for any user and if I give it must send an email to each user about their plan"; asked, "Every
change"): a plan given, changed or taken back, in the language the owner used for their free check, with what the plan
does now, when the next check is, and a link to the project. Every number in it comes from the plan's limits and the
check days (`projects.PLAN_LIMITS`, `CHECK_DAYS`), never from a writer."""

from __future__ import annotations

import datetime
import html
from email.message import EmailMessage
from typing import Any, Dict, List, Optional

from . import mail
from .config import settings
from .engines import ENGINE_NAMES

LANGUAGES = ("uz", "ru", "en")
# Tashkent keeps UTC+5 all year
TASHKENT = datetime.timedelta(hours=5)

PLAN_NAMES = {
    "en": {"start": "Standard", "business": "Pro", "agency": "Enterprise"},
    "ru": {"start": "Стандарт", "business": "Про", "agency": "Enterprise"},
    "uz": {"start": "Standart", "business": "Pro", "agency": "Enterprise"},
}
MONTHS = {
    "en": ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"],
    "ru": ["января", "февраля", "марта", "апреля", "мая", "июня", "июля", "августа", "сентября", "октября", "ноября", "декабря"],
    "uz": ["yanvar", "fevral", "mart", "aprel", "may", "iyun", "iyul", "avgust", "sentabr", "oktabr", "noyabr", "dekabr"],
}
WEEKDAYS = {
    "en": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
    "ru": ["понедельник", "вторник", "среда", "четверг", "пятница", "суббота", "воскресенье"],
    "uz": ["dushanba", "seshanba", "chorshanba", "payshanba", "juma", "shanba", "yakshanba"],
}
AND = {"en": "and", "ru": "и", "uz": "va"}

WORDS: Dict[str, Dict[str, str]] = {
    "en": {
        "given_subject": "{brand}: your {plan} plan is on",
        "changed_subject": "{brand}: your plan is now {plan}",
        "ended_subject": "{brand}: your {plan} plan has ended",
        "given": "Your project {site} is on the {plan} plan from today.",
        "changed": "Your project {site} has moved from the {before} plan to the {plan} plan.",
        "ended": "The {plan} plan of your project {site} has ended. Your reports and everything found so far stay in your account; the regular checks have stopped.",
        "includes": "What it includes:",
        "questions": "{count} questions tracked",
        "weekly": "checked every Monday at 06:00, Tashkent time",
        "twice": "checked every Monday and Thursday at 06:00, Tashkent time",
        "assistants": "asked of {assistants}",
        "facts": "what AI says checked against your own facts (up to {count})",
        "reruns_week": "up to 3 reruns a week, of up to 10 questions each",
        "reruns_day": "a rerun a day, of up to 10 questions",
        "first_now": "Your first check has started. You can follow it at the top of your project's pages; its report is ready when it ends, usually within an hour.",
        "next": "Your next check: {date}.",
        "date": "{weekday}, {day} {month}, 06:00 (Tashkent time)",
        "open": "Open your project",
        "plans": "See the plans",
        "ended_more": "To start the checks again, choose a plan.",
        "reply": "Questions? Just reply to this email.",
    },
    "ru": {
        "given_subject": "{brand}: тариф {plan} подключён",
        "changed_subject": "{brand}: ваш тариф теперь {plan}",
        "ended_subject": "{brand}: тариф {plan} закончился",
        "given": "Ваш проект {site} с сегодняшнего дня на тарифе {plan}.",
        "changed": "Ваш проект {site} переведён с тарифа {before} на тариф {plan}.",
        "ended": "Тариф {plan} вашего проекта {site} закончился. Отчёты и всё, что найдено до сих пор, остаются в вашем аккаунте; регулярные проверки остановлены.",
        "includes": "Что входит в тариф:",
        "questions": "{count} отслеживаемых вопросов",
        "weekly": "проверка каждый понедельник в 06:00 по Ташкенту",
        "twice": "проверка каждый понедельник и четверг в 06:00 по Ташкенту",
        "assistants": "вопросы задаются: {assistants}",
        "facts": "сказанное AI сверяется с вашими фактами (до {count})",
        "reruns_week": "до 3 повторных проверок в неделю, до 10 вопросов каждая",
        "reruns_day": "одна повторная проверка в день, до 10 вопросов",
        "first_now": "Первая проверка уже началась. Её ход виден вверху страниц проекта; отчёт будет готов, когда она закончится, обычно в течение часа.",
        "next": "Следующая проверка: {date}.",
        "date": "{weekday}, {day} {month}, 06:00 (по Ташкенту)",
        "open": "Открыть проект",
        "plans": "Посмотреть тарифы",
        "ended_more": "Чтобы возобновить проверки, выберите тариф.",
        "reply": "Если есть вопросы, просто ответьте на это письмо.",
    },
    "uz": {
        "given_subject": "{brand}: {plan} tarifi yoqildi",
        "changed_subject": "{brand}: tarifingiz endi {plan}",
        "ended_subject": "{brand}: {plan} tarifi tugadi",
        "given": "{site} loyihangiz bugundan boshlab {plan} tarifida.",
        "changed": "{site} loyihangiz {before} tarifidan {plan} tarifiga oʻtkazildi.",
        "ended": "{site} loyihangizning {plan} tarifi tugadi. Hisobotlaringiz va shu paytgacha topilgan hamma narsa hisobingizda qoladi; muntazam tekshiruvlar toʻxtatildi.",
        "includes": "Tarifga nimalar kiradi:",
        "questions": "{count} ta savol kuzatiladi",
        "weekly": "har dushanba soat 06:00 da tekshiriladi (Toshkent vaqti)",
        "twice": "har dushanba va payshanba soat 06:00 da tekshiriladi (Toshkent vaqti)",
        "assistants": "savollar beriladigan AI yordamchilar: {assistants}",
        "facts": "AI aytganlari sizning faktlaringiz bilan solishtiriladi ({count} tagacha)",
        "reruns_week": "haftasiga 3 tagacha qayta tekshiruv, har biri 10 tagacha savol",
        "reruns_day": "kuniga bitta qayta tekshiruv, 10 tagacha savol",
        "first_now": "Birinchi tekshiruvingiz boshlandi. Uning borishi loyihangiz sahifalarining yuqorisida koʻrinadi; hisobot tekshiruv tugagach, odatda bir soat ichida tayyor boʻladi.",
        "next": "Keyingi tekshiruv: {date}.",
        "date": "{day}-{month}, {weekday}, 06:00 (Toshkent vaqti)",
        "open": "Loyihani ochish",
        "plans": "Tariflarni koʻrish",
        "ended_more": "Tekshiruvlarni qayta boshlash uchun tarif tanlang.",
        "reply": "Savollaringiz boʻlsa, shu xatga javob yozing.",
    },
}


def language_of(project: Any, first_run_draft: Optional[Dict[str, Any]]) -> str:
    """The owner's language: the one their free check's page was in when they confirmed it (the queue's email uses it too),
    else the one chosen for the project's report, else English (the site's default)."""
    for found in ((first_run_draft or {}).get("language"), (getattr(project, "report_settings", None) or {}).get("language")):
        if found in LANGUAGES:
            return found
    return "en"


def kind_of(before: str, was_paid: bool, after: str, paid: bool) -> Optional[str]:
    """What the change is to the owner: "given" (a plan where there was none), "changed" (another plan), "ended" (taken
    back), or None (nothing the owner would notice: the same plan, or a trial's limits moved)."""
    if paid and not was_paid:
        return "given"
    if paid and was_paid and after != before:
        return "changed"
    if was_paid and not paid:
        return "ended"
    return None


def _date(moment: datetime.datetime, language: str) -> str:
    local = moment + TASHKENT
    return WORDS[language]["date"].format(weekday=WEEKDAYS[language][local.weekday()], day=local.day, month=MONTHS[language][local.month - 1])


def _joined(names: List[str], language: str) -> str:
    return names[0] if len(names) == 1 else f"{', '.join(names[:-1])} {AND[language]} {names[-1]}"


def includes(plan: str, language: str) -> List[str]:
    """What the plan does, line by line, from its limits and check days."""
    from .projects import CHECK_DAYS, PLAN_LIMITS  # projects imports billing, which the admin page loads first

    words, limits = WORDS[language], PLAN_LIMITS[plan]
    lines = [words["questions"].format(count=limits["prompts"]), words["twice" if len(CHECK_DAYS.get(plan, [0])) > 1 else "weekly"]]
    if settings.engines:
        lines.append(words["assistants"].format(assistants=_joined([ENGINE_NAMES.get(engine, engine) for engine in settings.engines], language)))
    if limits["facts"]:
        lines.append(words["facts"].format(count=limits["facts"]))
    from .rerun import ALLOWANCES, RERUN_PLANS

    if plan in RERUN_PLANS:
        lines.append(words["reruns_week" if ALLOWANCES.get(plan, (1, "day"))[1] == "week" else "reruns_day"])
    return lines


def message(kind: str, language: str, site: str, project_id: str, before: str, after: str, next_at: Optional[datetime.datetime], first_now: bool) -> EmailMessage:
    """The email for one change. `next_at`: the plan's next check time (UTC), said when no check starts now; `first_now`:
    the project's first check started with the plan."""
    language = language if language in LANGUAGES else "en"
    words, names = WORDS[language], PLAN_NAMES[language]
    plan_name = names.get(before if kind == "ended" else after, after)
    origin = settings.frontend_origin.rstrip("/")
    url = f"{origin}/{language}/projects/{project_id}" + ("/settings/plan" if kind == "ended" else "")
    lead = words[kind].format(site=site, plan=plan_name, before=names.get(before, before))
    lines: List[str] = []
    after_lines: List[str] = []
    if kind == "ended":
        after_lines.append(words["ended_more"])
    else:
        lines = includes(after, language)
        if first_now:
            after_lines.append(words["first_now"])
        elif next_at is not None:
            after_lines.append(words["next"].format(date=_date(next_at, language)))
    button = words["plans" if kind == "ended" else "open"]

    made = EmailMessage()
    made["Subject"] = words[f"{kind}_subject"].format(brand=mail.BRAND, plan=plan_name)
    text = [mail.BRAND, "", lead]
    if lines:
        text += ["", words["includes"], *[f"  · {line}" for line in lines]]
    text += ["", *after_lines, "", f"{button}: {url}", "", words["reply"]]
    made.set_content("\n".join(text) + "\n")
    listed = "".join(f'<li style="margin:0 0 4px">{html.escape(line)}</li>' for line in lines)
    made.add_alternative(
        f"""<div style="font-family:system-ui,-apple-system,Segoe UI,Arial,sans-serif;color:#14182b;max-width:480px">
{mail.WORDMARK_HTML}
<p style="margin:0 0 16px;line-height:1.5">{html.escape(lead)}</p>
{f'<p style="margin:0 0 6px;font-weight:600">{html.escape(words["includes"])}</p><ul style="margin:0 0 16px;padding-left:20px;line-height:1.5">{listed}</ul>' if lines else ''}
{''.join(f'<p style="margin:0 0 16px;line-height:1.5">{html.escape(line)}</p>' for line in after_lines)}
<p style="margin:0 0 20px"><a href="{html.escape(url)}" style="display:inline-block;background:#14182b;color:#fff;text-decoration:none;padding:10px 18px;border-radius:8px;font-weight:600">{html.escape(button)}</a></p>
<p style="margin:0;color:#666b7a;font-size:13px">{html.escape(words["reply"])}</p>
</div>""",
        subtype="html",
    )
    return made
