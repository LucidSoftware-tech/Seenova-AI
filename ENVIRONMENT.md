# Variables

Every setting the project reads from its environment, where each is set, and what it does. **No values of
secrets are written here or anywhere in this repository** (it is public): secrets live in files that git
ignores and on the server.

Rule: when a change adds, renames or removes a variable, this file is updated in the same piece of work, and
the user is told in the reply which variable, where to set it (this computer, Vercel, the server) and to what.

## Where they are set

| Place | File or screen | Read by |
| --- | --- | --- |
| This computer, frontend | `frontend/.env.local` (ignored by git; `frontend/.env.example` is its pattern) | `npm run dev` |
| This computer, backend | `backend/.env`, and `backend/pilot/.env` for the OpenAI key (both ignored) | `uvicorn`, the pilot script |
| Vercel (the frontend) | Project → Settings → Environment Variables; a change needs a redeploy | the deployed site |
| The server (the backend) | `/opt/geo-backend/.env`, readable by the service's user only | the `geo-backend` service; restart it after a change |
| Hand-over | `backend/.env.server` (ignored): values the user writes for the server, copied there over SSH | nobody; it is a way to pass secrets without the chat |

## Frontend

All three are public (built into the site), none is a secret. Since 5 Dec 2026 a build on Vercel that lacks one of
them takes the value in the Vercel column (`LIVE_SITE` in `frontend/next.config.ts`; Vercel's own `VERCEL=1` tells it
apart from this computer), after the site was built once with none of them and nobody could log in. A value set in
the Vercel project still wins. Nothing of Stripe's is set here: the backend makes the
checkout and billing pages and the site only follows their links, so Stripe's keys live on the server alone.

| Variable | What it does | This computer | Vercel |
| --- | --- | --- | --- |
| `NEXT_PUBLIC_API_URL` | The backend's address. The browser reaches it through the site itself (`/api/backend`) | `http://localhost:8000` | `https://geo-api.shopsready.com` |
| `NEXT_PUBLIC_USE_MOCKS` | `true`: pages the backend doesn't serve yet use sample data. `false`: everything calls the backend | `true` | `true` |
| `NEXT_PUBLIC_LIVE` | The parts of the API that are the backend's while the rest are sample data: `auth`, `first-run`, `projects` (since 15 Nov: the project list, a project's questions and its report) | `auth,first-run,projects` | `auth,first-run,projects`. Since 16 Nov `first-run` alone also makes projects the backend's (a real first run saved into sample data became the sample dental clinic), so the old value `auth,first-run` works too once the new code is deployed |

## Backend

Since 16 Nov 2026 this computer's `backend/.env` also has `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER` and `SMTP_PASSWORD`,
copied from the server's `.env`, so a local login emails its code as the server does. Remove them to have codes
printed to the backend's log again.

| Variable | Secret | What it does | Default | Set on the server (since 15 Nov 2026; later changes dated in the cell) |
| --- | --- | --- | --- | --- |
| `DATABASE_URL` | yes | The database, as `postgresql+psycopg://…`. Supabase's Postgres in Mumbai until 30 Nov 2026; since then the server's own Postgres 17 (the Docker container `geo-postgres` on `127.0.0.1:5433`, its data in `/opt/geo-backend/pgdata`, its password in `/opt/geo-backend/postgres.env`, readable by root alone), the user's choice when pages were slow | a file, `backend/local.db` | yes: the server's own Postgres since 30 Nov 2026 (the `.env` before it kept as `.env.bak-before-localdb`, pointing at Supabase, whose copy stays as it was at the move) |
| `SUPABASE_URL` | no | The Supabase project. With the key below and no `SMTP_HOST`, Supabase sends and checks login codes | none | yes (unused while `SMTP_HOST` is set; the database left Supabase on 30 Nov 2026) |
| `SUPABASE_ANON_KEY` | no (public key) | The Supabase project's public key | none | yes (unused while `SMTP_HOST` is set) |
| `SMTP_HOST` | no | The mail server for the login email. Set: the backend makes the code and sends it itself. Since 16 Nov the same account also emails each demo request from the landing page to `SMTP_FROM` (or `SMTP_USER`) | none: the code is printed in the log | yes |
| `SMTP_PORT` | no | 465 for SSL; another port uses STARTTLS when offered | `465` | yes |
| `SMTP_USER` | no | The mail account | none | yes |
| `SMTP_PASSWORD` | yes | The mail account's password (Gmail: an app password) | none | yes |
| `SMTP_FROM` | no | The sender's address when it differs from `SMTP_USER` | `SMTP_USER` | no |
| `OPENAI_API_KEY` | yes | Asks ChatGPT. Its model also reads and writes for us when Gemini on Vertex is not set up or fails. Without it ChatGPT is not asked | none | yes |
| `GEMINI_API_KEY` | yes | Asks Gemini. Without it Gemini is not asked | none | **no** |
| `STRIPE_SECRET_KEY` | yes | New on 22 Nov. Stripe's secret key: `sk_test_…` in test mode first, then `sk_live_…`. With it, Standard and Pro are paid through Stripe's checkout and billing page (`backend/app/billing.py`); without it, a plan is asked for and switched on by hand as before. Put into `backend/.env.server` by the user, copied to the server's `.env`, never in chat. A restricted key (`rk_live_…`, "Full access except sensitive operations": no payouts or transfers) works as well | none | **yes, live, since 7 Dec 2026**: a restricted key named "Seenova AI" (the user chose live with no test step; the account's two older keys belong to another product of theirs). It passed through the chat that day, so it is owed a rotation (Stripe: the key's ⋯ → Rotate key; the new value into `backend/.env.server`, then the server's line replaced, not added to: the `.env` keeps a variable's first line). The `.env` before kept as `.env.bak-before-stripe-live` |
| `STRIPE_WEBHOOK_SECRET` | yes | New on 22 Nov. The signing secret of Stripe's webhook (`/stripe/webhook`), which `python -m app.billing setup --env-file .env` writes into the server's `.env` when it makes the webhook | none | yes, since 7 Dec 2026: written by the setup command (live mode) |
| `FREE_CHECKS_A_DAY` | no | New on 22 Nov. Free first checks a day across every account but the team's (each about $0.6 on ChatGPT); past it a confirmed check joins the queue and the team is emailed once. Since 25 Nov 2026 the server asks the queue by itself every 15 minutes, within the day's limit (`geo-queue.timer`); by hand, `python -m app.queue --run N`, or Approve on the admin page. The other limits against abuse (login codes, websites read, forms, per connection) are fixed in `backend/app/limits.py` | `20` | yes: `10` since 25 Nov 2026 (the user: "need to make daily check 10 not 2"; it was `2` from 22 Nov, while the OpenAI balance was about $2) |
| `ANSWER_ENGINES` | no | New on 21 Nov. The assistants asked customers' and brand questions, comma-separated, of those with a key: `chatgpt`, `gemini`, since 30 Nov 2026 `google_aio` (Google's AI Overview through DataForSEO, about $0.002 to $0.004 a search; with `DATAFORSEO_LOGIN` and `DATAFORSEO_PASSWORD`; to turn it on on the server: `chatgpt,gemini,google_aio`), and since 5 Dec 2026 `google_ai_mode` (Google's AI Mode through the same DataForSEO login, $0.004 a search, every question answered in the test of 50; on the server: `chatgpt,gemini,google_aio,google_ai_mode`). `chatgpt` pauses Gemini with Google Search (the server did from 21 to 23 Nov; the user turned it back on on 23 Nov, accepting the risk until Google answers): Google's terms for it (Service Specific Terms 20(k)) allow its answers to be shown only to the person who asked and forbid storing, analysing or reselling them, which a report for a business does. Gemini still reads and writes for us (`READ_MODEL`, `WRITE_MODEL`), without Google Search. With ChatGPT alone, the free check asks it all its questions and the competitor search goes to it | `chatgpt,gemini` | **`chatgpt,gemini,google_aio`** since 3 Dec 2026 (the user: "make the AI overview work"; the `.env` before kept as `.env.bak-before-aio-on`); **`chatgpt,gemini,google_aio,google_ai_mode`** since 5 Dec 2026 (the user: "Commit, push, deploy, turn on"; the `.env` before kept as `.env.bak-before-ai-mode`); `chatgpt,gemini` from 23 Nov, `chatgpt` from 21 to 23 Nov |
| `GOOGLE_CLOUD_PROJECT` | no | Gemini through Vertex AI: the Google Cloud project. With it set, Vertex is used and `GEMINI_API_KEY` is not. It also turns on Gemini as the model that reads and writes for us (`READ_MODEL`, `WRITE_MODEL`) | none | yes (the IELTS project's, for now) |
| `GOOGLE_CLOUD_LOCATION` | no | The Vertex location; Gemini 3 models answer only at `global` | `global` | no (the default) |
| `GOOGLE_APPLICATION_CREDENTIALS` | yes (the file it names) | The path of the Google credentials file Vertex is reached with. Read by Google's own library | none | yes (a copy of the IELTS project's file, for now) |
| `CHATGPT_MODEL` | no | The model that answers the questions | `gpt-6.1-terra` | no |
| `GEMINI_MODEL` | no | The Gemini model that answers the questions | `gemini-3.8-flash` (the user's choice, 15 Nov). Asked with Google Search on; an answer that came without a search is asked once more | no |
| `READ_MODEL` | no | The model that reads who an answer names, gathers a business's spellings and checks facts. A name that starts with `gemini` goes to Vertex | `gemini-3.8-flash` when `GOOGLE_CLOUD_PROJECT` is set (since 15 Nov), else `gpt-6.1-terra` | no (the default) |
| `WRITE_MODEL` | no | New on 15 Nov. The model that writes a website's profile and questions, the first check's conclusion and the briefs of pages. If it fails or takes over a minute, `gemini-3.8-flash` does the call, then OpenAI's model | `gemini-4-hydrogen` when `GOOGLE_CLOUD_PROJECT` is set, else `gpt-6.1-terra` | no (the default) |
| `FIRST_RUN_QUESTIONS` | no | Questions in a new account's first run | `15` (since 30 Nov 2026, the user: "increase first result 15 chatgpt, 15 gemini"; `10` before) | no |
| `FIRST_RUN_CHATGPT_QUESTIONS` | no | Of a first check's questions, how many ChatGPT is asked when Gemini is asked too (Gemini gets all) | `15`: all of them, since 30 Nov 2026 (`5` before); about $1.40 a free check | no (the default) |
| `FIRST_RUNS_A_DAY` | no | First runs one account may start in a day (each costs money) | `3` | no |
| `FIRST_RUN_REPLAY` | no | Development: a first run replays a saved one and asks nobody. Never on the server | `false` | no (on this computer: `true`; taken out for one real check on 16 Nov and put back the same day, the user: "replay") |
| `TEAM_EMAILS` | no | Our own accounts, comma-separated emails: not bound by "one free check an account", so the team can try the product; since 24 Nov 2026 also where the alerts go (`app/alerts.py`) | empty | no (on the server: the team's address, set 16 Nov) |
| `ADMIN_USERNAME` | no | New on 25 Nov 2026. The admin page's login name (`/admin` on the site, `backend/app/superadmin.py`): the numbers, the accounts, the projects with their reports, the waiting list with Approve. Without it and the next one the admin page is off (its routes answer 404) | none: off | yes, since 25 Nov 2026: the name the user chose, kept out of this public repository like the password |
| `ADMIN_PASSWORD_HASH` | yes | New on 25 Nov 2026. The admin page's password as a hash (`pbkdf2_sha256:600000:<salt>:<key>`), never the password itself: `python -m app.admin password` asks for it twice and prints this line. A new one ends every admin session. Five wrong logins an hour from a connection, then twenty from everyone, shut the login for the hour and email the team (`python -m app.admin unlock` opens it) | none: off | yes, since 25 Nov 2026: the hash of the password the user chose, made on the server (the password itself is kept nowhere) |
| `RUN_SAMPLES` | no | A weekly check: how many times each tracked question is asked to each assistant. Every extra one multiplies the check's cost; the prices of 15 Nov assume one, as the landing page says ("one answer a question"). A paid First Audit's 3 runs are asked for one check by hand (`python -m app.weekly --project <id> --runs 3`, since 21 Nov 2026), not with this | `1` | no (the default) |
| `WEEKLY_RUNS` | no | `true` where the server's timer starts the checks (every day at 01:00 UTC; Standard is due on Mondays, Pro and Enterprise on Mondays and Thursdays): the report then says when the next check is, and since 30 Nov 2026 every page of a paid project shows it in its bar (`Project.nextCheckAt`) | `false` | set to `true` on 15 Nov, with the timer `geo-weekly` |
| `CHROME_PATH` | no | The browser that prints a report as a PDF (Chrome or Chromium). Left out, the usual places are tried | found by itself | not yet (29 Nov 2026): Chrome for Testing is installed at `/opt/geo-backend/chrome/current/chrome-linux64/chrome`, the value to set once Vercel's Firewall lets the server through. It was set and taken out the same day: Vercel answered the server's Chrome with its Security Checkpoint (`CLAUDE.md`, "Done") |
| `DATAFORSEO_LOGIN` | no | DataForSEO's API login (shown on its API Access page), for Google's AI Overview. Read by the test of 50 questions (`backend/pilot/aio.py`, 29 Nov 2026) and, since 30 Nov 2026, by the backend (`app/serp.py`): Google's AI Overview is asked as a third assistant when this and the password are set and `google_aio` is in `ANSWER_ENGINES` | none | yes, since 3 Dec 2026 (copied from `backend/.env.server`) |
| `DATAFORSEO_PASSWORD` | yes | DataForSEO's API password (shown on its API Access page; not the account's password). Passed through the chat on 30 Nov 2026: reset it there before adding money, then copy the new one to the server | none | yes, since 3 Dec 2026 (the one of 30 Nov, not yet reset) |
| `FRONTEND_ORIGIN` | no | The site's public address. Since 15 Nov it is the address in a report's link and email, and the page the server prints as a PDF, so it must open without Vercel's own login. Also the site allowed to call the backend directly (CORS) | `http://localhost:3000` | **`https://www.seenovai.com` since 23 Nov 2026**: the site's public address, the user's own domain on Vercel, which Vercel's own login doesn't cover (it was the default `http://localhost:3000`) |
| `SECURE_COOKIES` | no | `true`: the login cookie only over HTTPS | `false` | `true` |

## Not variables, but needed to run it

- Vercel's Web Analytics (since 22 Nov 2026, `@vercel/analytics` in the root layout): switched on in the Vercel
  project's Analytics tab; it counts only on the deployed site and needs no variable.
- The server's address and login, the DNS record `geo-api.shopsready.com`, the Supabase project: see `CLAUDE.md`,
  "Where the project stands", and `backend/README.md`, "On the server".
- Passwords that passed through a chat must be replaced: see `CLAUDE.md`, "Waiting on the user".
