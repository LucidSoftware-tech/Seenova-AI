"""Settings, read from the environment and from `backend/.env` (never committed).

Locally nothing has to be set: the database is a file beside the code, login codes are printed to the
server's log, and only the assistants whose keys exist are asked. On the server, `DATABASE_URL` points at
Supabase's Postgres and `SUPABASE_URL` + `SUPABASE_ANON_KEY` turn on Supabase's email login.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional

BACKEND = Path(__file__).resolve().parent.parent


def _load(path: Path) -> None:
    """KEY=value lines into the environment; what is already set wins."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip().strip("\"'"))


_load(BACKEND / ".env")
_load(BACKEND / "pilot" / ".env")  # the pilot script's key, so one file is enough on this computer


@dataclass(frozen=True)
class Settings:
    database_url: str = field(default_factory=lambda: os.environ.get("DATABASE_URL", f"sqlite:///{BACKEND / 'local.db'}"))
    # Where the frontend runs: the only origin allowed to call with the session cookie
    frontend_origin: str = field(default_factory=lambda: os.environ.get("FRONTEND_ORIGIN", "http://localhost:3000"))
    # Supabase's email login; without them the backend makes and checks the codes itself (development)
    supabase_url: Optional[str] = field(default_factory=lambda: os.environ.get("SUPABASE_URL"))
    supabase_anon_key: Optional[str] = field(default_factory=lambda: os.environ.get("SUPABASE_ANON_KEY"))
    # Our own login emails: with these set, this service makes the six-digit code and sends it itself
    # (Gmail: smtp.gmail.com, 465, the address, an app password). Supabase's own emails are then not used:
    # its dashboard kept sending the default sign-in link whatever the saved template said (15 Nov 2026).
    smtp_host: Optional[str] = field(default_factory=lambda: os.environ.get("SMTP_HOST"))
    smtp_port: int = field(default_factory=lambda: int(os.environ.get("SMTP_PORT", "465")))
    smtp_user: Optional[str] = field(default_factory=lambda: os.environ.get("SMTP_USER"))
    smtp_password: Optional[str] = field(default_factory=lambda: os.environ.get("SMTP_PASSWORD"))
    smtp_from: Optional[str] = field(default_factory=lambda: os.environ.get("SMTP_FROM"))
    openai_key: Optional[str] = field(default_factory=lambda: os.environ.get("OPENAI_API_KEY"))
    gemini_key: Optional[str] = field(default_factory=lambda: os.environ.get("GEMINI_API_KEY"))
    # DataForSEO's API login and password, for Google's AI Overview (`app/serp.py`, 30 Nov 2026): asked only when
    # `google_aio` is in ANSWER_ENGINES too
    dataforseo_login: Optional[str] = field(default_factory=lambda: os.environ.get("DATAFORSEO_LOGIN") or None)
    dataforseo_password: Optional[str] = field(default_factory=lambda: os.environ.get("DATAFORSEO_PASSWORD") or None)
    # Stripe (`app/billing.py`): the secret key (sk_test_… in test mode, then sk_live_…) and the webhook's signing
    # secret, which `python -m app.billing setup` writes. Without the key, plans are switched on by hand as before
    stripe_secret_key: Optional[str] = field(default_factory=lambda: os.environ.get("STRIPE_SECRET_KEY") or None)
    stripe_webhook_secret: Optional[str] = field(default_factory=lambda: os.environ.get("STRIPE_WEBHOOK_SECRET") or None)
    # The assistants that answer customers' questions (comma-separated), of those with a key. Gemini with Google
    # Search is paused on the server (the user's decision, 21 Nov 2026): Google's terms for it (Service Specific
    # Terms 20(k)) allow its answers to be shown only to the person who asked, and forbid storing, analysing or
    # reselling them, which a report for a business does. Gemini still reads and writes for us (READ_MODEL,
    # WRITE_MODEL), without Google Search, which those terms don't cover. Back on since 23 Nov 2026. `google_aio`
    # (30 Nov 2026) adds Google's AI Overview through DataForSEO, when its login is set: off unless listed here.
    answer_engines: List[str] = field(default_factory=lambda: [name.strip().lower() for name in os.environ.get("ANSWER_ENGINES", "chatgpt,gemini").split(",") if name.strip()])
    # The models that answer customers' questions, and the one that reads the answers
    chatgpt_model: str = field(default_factory=lambda: os.environ.get("CHATGPT_MODEL", "gpt-6.1-terra"))
    gemini_model: str = field(default_factory=lambda: os.environ.get("GEMINI_MODEL", "gemini-3.8-flash"))
    # Gemini through Vertex AI (Google Cloud): the project, its location ("global" for Gemini 3 models) and a
    # credentials file named by GOOGLE_APPLICATION_CREDENTIALS, which Google's own library reads. With a
    # project set, Vertex is used and GEMINI_API_KEY is not.
    google_cloud_project: Optional[str] = field(default_factory=lambda: os.environ.get("GOOGLE_CLOUD_PROJECT"))
    google_cloud_location: str = field(default_factory=lambda: os.environ.get("GOOGLE_CLOUD_LOCATION", "global"))
    # The models that work for us, not the ones measured. READ_MODEL reads who an answer names, gathers a
    # business's spellings and checks facts; WRITE_MODEL writes a website's profile and questions, the first
    # check's conclusion and the briefs. Gemini's on Vertex when a Google Cloud project is set (the user's
    # decision, 15 Nov 2026), else OpenAI's. Reading is many calls at once, so it has the steadier model.
    read_model: str = field(default_factory=lambda: os.environ.get("READ_MODEL") or ("gemini-3.8-flash" if os.environ.get("GOOGLE_CLOUD_PROJECT") else "gpt-6.1-terra"))
    write_model: str = field(default_factory=lambda: os.environ.get("WRITE_MODEL") or ("gemini-4-hydrogen" if os.environ.get("GOOGLE_CLOUD_PROJECT") else "gpt-6.1-terra"))
    # The first run a new account gets: questions, each asked once to every assistant (10 until 30 Nov 2026)
    first_run_questions: int = field(default_factory=lambda: int(os.environ.get("FIRST_RUN_QUESTIONS", "15")))
    # Of those, how many ChatGPT is asked when Gemini is asked too. 15 Nov 2026: 5 of 10, to keep a free first check
    # cheap; since 30 Nov 2026 all 15 on both (the user: "increase first result 15 chatgpt, 15 gemini"; about $1.40 a
    # check). Alone, ChatGPT is asked all.
    first_run_chatgpt_questions: int = field(default_factory=lambda: int(os.environ.get("FIRST_RUN_CHATGPT_QUESTIONS", "15")))
    # A first run costs real money: how many one account may start in a day
    first_runs_a_day: int = field(default_factory=lambda: int(os.environ.get("FIRST_RUNS_A_DAY", "3")))
    # Free first checks a day across every account but the team's (each about $0.6 on ChatGPT): past it a new one is
    # refused until the next day and the team is emailed once (`app/limits.py`; the user's number, 22 Nov 2026)
    free_checks_a_day: int = field(default_factory=lambda: int(os.environ.get("FREE_CHECKS_A_DAY", "20")))
    # Our own accounts (emails, comma-separated): not bound by "one free check an account", so the team can
    # try the product. Nobody's when left out.
    team_emails: List[str] = field(default_factory=lambda: [email.strip().lower() for email in os.environ.get("TEAM_EMAILS", "").split(",") if email.strip()])
    # The team's admin page (`app/superadmin.py`, 25 Nov 2026): its login name and the password's hash, which
    # `python -m app.admin password` makes; the password itself is kept nowhere. Without both the admin page is off.
    admin_username: str = field(default_factory=lambda: os.environ.get("ADMIN_USERNAME", "").strip())
    admin_password_hash: str = field(default_factory=lambda: os.environ.get("ADMIN_PASSWORD_HASH", "").strip())
    # Development: a first run replays the latest saved one in the place of asking the assistants, so the
    # pages can be built and tried without a paid request. Never set on the server.
    first_run_replay: bool = field(default_factory=lambda: os.environ.get("FIRST_RUN_REPLAY", "false") == "true")
    # A weekly check: how many times each tracked question is asked to each assistant. One until the prices
    # are decided: every extra sample multiplies what a check costs.
    run_samples: int = field(default_factory=lambda: int(os.environ.get("RUN_SAMPLES", "1")))
    # Whether the server's timer starts the weekly checks (Mondays, 01:00 UTC): the report then says when the
    # next one is. Set where the timer is installed, nowhere else.
    weekly_runs: bool = field(default_factory=lambda: os.environ.get("WEEKLY_RUNS", "false") == "true")
    # The browser that prints a report as a PDF (Chrome or Chromium). Left out, the usual places are tried.
    chrome_path: Optional[str] = field(default_factory=lambda: os.environ.get("CHROME_PATH"))
    session_days: int = 30
    # Cookies go over HTTPS only on the server
    secure_cookies: bool = field(default_factory=lambda: os.environ.get("SECURE_COOKIES", "false") == "true")

    @property
    def own_email(self) -> bool:
        """This service sends the login code itself."""
        return bool(self.smtp_host)

    @property
    def supabase_login(self) -> bool:
        """Supabase sends and checks the code: only when this service doesn't send its own emails."""
        return bool(self.supabase_url and self.supabase_anon_key) and not self.own_email

    @property
    def login(self) -> str:
        return "email" if self.own_email else "supabase" if self.supabase_login else "development"

    @property
    def can_read(self) -> bool:
        """A model that reads and writes for us can be reached."""
        return bool(self.openai_key or self.google_cloud_project)

    @property
    def engines(self) -> List[str]:
        """The assistants that are asked customers' questions now: those with a key, of `ANSWER_ENGINES`."""
        keys = (("chatgpt", self.openai_key), ("gemini", self.gemini_key or self.google_cloud_project), ("google_aio", self.dataforseo_login and self.dataforseo_password), ("google_ai_mode", self.dataforseo_login and self.dataforseo_password))
        return [name for name, key in keys if key and name in self.answer_engines]


settings = Settings()
