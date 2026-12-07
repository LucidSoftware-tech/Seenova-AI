# Seenova AI: AI visibility for businesses in Uzbekistan (repository `geo-uz`)

Start here in a new session: this file says what the project is, how the work is organized, what is done and
what comes next. "Where the project stands" below is the place to pick the work up from. The details live in three other places, and each should be read before the work it covers:

- `PLAN.md`: the plan to the MVP: what the MVP is, the five stages in order, every value the product shows and
  whether it is real yet, the decisions the user owes. Read it before choosing what to build next.
- `ENVIRONMENT.md`: every variable, what it does and where it is set (this computer, Vercel, the server).
- `frontend/CLAUDE.md`: folder structure, the API contract, how the scores and charts work, and the rules
  that keep the landing page fast. Read it before changing frontend code.
- `backend/PLAN.md`: what the backend has to do, written from the frontend pages, with a change log of what
  was measured and decided. `backend/README.md`: what of it is built (`backend/app/`) and how to run it.
  `backend/pilot/README.md`: the pilot report's script.
- The two teardown documents in this folder ("Peec AI Teardown & Our Plan for Central Asia.md" and "GEO
  Competitor Teardown & Our Feature List.md"): every Peec feature with our version of it, the other
  competitors, and prices. Read them before adding a feature or making a pricing claim.

Keep "Done" and "To do" below current. When a page is finished or a decision is made, change them in the
same piece of work, with the date.

## What the project is

**Seenova AI** (the user's name for it, 17 Nov 2026; until then the working name GEO, which the repository, the
server and the code's internal names keep).

A tool that shows a business how AI assistants talk about it, and what to do about it.

Every week (Pro: twice a week) it asks ChatGPT and Gemini, with web search on, the questions customers ask,
such as "best dental clinic in Tashkent?", one answer a question (`RUN_SAMPLES`), and asks each assistant
about the business by its name (the brand questions). From the answers it measures how often the brand is
named compared with its competitors (visibility, share of voice, position, tone), which sites the assistants
rely on, and what they say about the brand that is wrong. Then it gives the owner a short list of fixes: get
listed on a site AI cites, correct a wrong fact, write a page on a topic where only competitors are named, fix
something on the website.

- **Buyers:** local businesses (the owner or their marketer) and agencies. Uzbekistan first, then the rest
  of Central Asia. Many will read their report on a phone, from Telegram.
- **Languages:** the interface is in English (the default since 22 Nov 2026; Uzbek until then), Uzbek and Russian. The questions are in the languages
  of the business's country (16 Nov): Uzbek and Russian in Uzbekistan, Russian in Kazakhstan, Kyrgyzstan,
  Tajikistan, Turkmenistan, Russia and Belarus, English elsewhere.
- **Reference product:** Peec AI (peec.ai). We copy its layout where it works and make ours simpler, local
  and in plain words. We never copy its name, logo, colors, wording, customer quotes or logos.
- **Which assistants:** ChatGPT and Gemini (`ANSWER_ENGINES=chatgpt,gemini` on the server). Gemini with Google Search
  was paused from 21 to 23 Nov 2026, because Google's terms for it (Service Specific Terms 20(k)) allow its answers to
  be shown only to the person who asked and forbid storing, analysing or reselling them, which a report for a
  business does. On 23 Nov the user turned it back on ("Turn it on now"), on the same Google Cloud account and credits
  as EngProgress, knowing that Google could act on its terms against that account until it answers the letter
  (drafted the same day, not sent: "leave it for now"). Gemini also reads and writes for us, without Google Search. Google's
  AI answers in Search and Yandex are "tez
  orada". The first reason given for ChatGPT alone (about 95% of AI visits in Uzbekistan, said to be
  DataReportal's) could not be found in DataReportal's report (corrected 16 Nov). StatCounter's October 2026
  figures for Uzbekistan: among AI chatbots Gemini 58%, ChatGPT 35%; in search Google 76%, Yandex 22%. The
  landing page shows them with their month.
- **Plans (the user's decision, 15 Nov, in dollars; the soʻm plans of October are gone; the prices of 22 Nov):**
  the first check free, once an account · Standard $34.99 a month (weekly, 25 questions; was $39.99) · Pro $79.99
  (twice a week, 50 questions, wrong facts against the owner's facts; was $89.99) · Enterprise "Custom" (several
  projects) · Managed GEO "Custom". A year costs 10 months. Standard and Pro are paid through Stripe, live since 7 Dec
  2026 (`backend/app/billing.py`); Enterprise, and a customer who can't pay by card, is switched on by hand (`python -m app.admin
  plan`). The table is in `PLAN.md`.

## Where the project stands (7 December 2026)

Read this section first in a new session: it says what exists, how to run it, and where to go on. The entries
under "Done" hold the detail, newest first.

**Three parts, all on `main` (GitHub: LucidSoftware-tech/Seenova-AI, a public repository, since 5 Dec 2026; every branch
was pushed there from Baxa1997/geo-uz, kept as the remote `geo-uz` and not archived; the site's Vercel project,
`seenova-ai`, serves it since 5 Dec and builds from its `main` a minute after a push), every branch merged. Baxa1997, the
GitHub CLI's usual account, can only read the new repository, so a session pushes as its owner and switches back:
`gh auth switch --user LucidSoftware-tech && git push origin main <branch>; gh auth switch --user Baxa1997` (the user, 5
Dec: "you can push it yourself"; with that go-ahead the permission check let it through). No push to `geo-uz` (the
user: no need).**

1. **`frontend/`: a Next.js 16 app, every page built, in three languages.** With
   `NEXT_PUBLIC_LIVE=auth,first-run,projects` (this computer) a real account's pages read and write the backend;
   sample data (Tashkent dental clinics) stays for the landing page's preview and wherever a slice is off
   (`frontend/CLAUDE.md`). Deployed on Vercel and public at https://www.seenovai.com, the user's own domain (since
   23 Nov the server's links point there too); Vercel's own login covers only its vercel.app addresses.
2. **`backend/app/`: the API** (`backend/README.md`): login by a code the backend emails itself; the first check
   (the website read, the owner confirms the business, competitors and questions, then ChatGPT and Gemini are
   asked, with the results filling in as they come); real projects behind every page; checks by plan, started
   by a timer; fixes and wrong facts; the report by its link, as a PDF and by email. Deployed at
   `https://geo-api.shopsready.com` on the Contabo server, with its own Postgres on the same server since 30 Nov
   (Supabase's in Mumbai before).
3. **The pilot report**: `/pilots/<slug>` draws a one-off report from `frontend/pilots/<slug>.json`, made by
   `backend/pilot/` from a brief (`backend/pilot/README.md`). Run for real for the first client; on hold until
   the platform's flow is set up (the user, 14 Nov).

**The latest work (7 Dec), on the branch `admin-plans`, merged, pushed and deployed; no plan given on the live site yet:** a plan given to any project from the admin page,
every change emailed to its owner ("Done", 7 Dec).

**The work before it (7 Dec), on the branch `first-paid-check`, merged, pushed and deployed; not tried with a real payment:** the plans and their limits checked end to end,
and a project that has just paid checked at once ("Done", 7 Dec).

**The work before it (7 Dec), on the server, no code change: Stripe live** ("Done", 7 Dec): Standard and Pro can be paid
through Stripe's checkout; no real payment has gone through yet.

**The work before it (6 Dec), on the branch `resume-reruns-timer`, merged, pushed and deployed; its bar not looked at live:** the audit's review of the resume and its
document on the next check's timer and reruns (`docs/`), checked against the code: a rerun given to `--resume` no longer
becomes a full check, two resumes of one check no longer both send its report, a rerun left by a restart no longer
blocks the next; Pro has 3 reruns a week; the bar's timer says what the server says the check is doing, on a phone too
("Done", 6 Dec).

**The work before it (6 Dec), on the branch `comparison-recovery`, merged, pushed and deployed, looked at live:** the audit's
backlog, its items 1 and 3:
one rule for comparing two checks (the same question on the same assistant, in the same words and from the same place,
each question counted once) in "what changed", the digest, a done action's result and the daily rerun; and every paid
answer committed as it comes, with a command that resumes a check that broke off ("Done", 6 Dec).

**The work before it (6 Dec), on the branch `report-issued`, merged, pushed and deployed, looked at live:** each check's report
kept as it was issued, the audit's last open finding: its competitors, questions, wrong facts and plan stay as they stood
once its plan was made ("Done", 6 Dec).

**The work before it (6 Dec), on the branch `process-integrity`, merged, pushed and deployed, looked at live:** the audit's second review (`docs/`, updated by
its author the same day) checked against the code and the live data, its four failures in how a check runs and its
reworded-question point reproduced by tests that failed first, and fixed ("Done", 6 Dec).

**The work before it (6 Dec), on the branch `report-audit`, merged, pushed and deployed, the user's platform rechecked, looked at
live:** an audit of the report the user had (`docs/`, not in git) checked against the code and the live report of the
user's platform, its six findings reproduced by tests that failed first, and fixed ("Done", 6 Dec).

**The work before it (6 Dec), on the branch `report-true`, merged, pushed and deployed, the user's platform rechecked, looked at
live:** every line of the report made true on the live report of the user's
platform: what changed counted on the answers both checks share, the businesses not tracked counted wherever the report says
who leads, the plan's site actions judged on the whole website, a page declaring the wrong language flagged ("Done", 6 Dec).

**The work before it (6 Dec), on the branch `report-include-languages`, merged and pushed (frontend only), looked at live:** the
text in other languages left out until the reader includes it, and the last two things the day's changes had cut, back ("Done",
6 Dec).

**The work before it (6 Dec), on the branch `report-restore`, merged and pushed, looked at live on the screen and as for print:**
what the day's changes had cut, back: section 8's Google research, each statement's questions, the matching statements on paper
("Done", 6 Dec).

**The work before it (6 Dec), on the branch `report-summary-story`, merged and pushed (frontend only), looked at live:** the
summary leads with the businesses AI names most when they aren't tracked ("Done", 6 Dec).

**The work before it (6 Dec), on the branch `report-sections-4-8`, merged and pushed (frontend only), looked at live:** section 4
shows per assistant only what to act on, the matching statements folded; section 8 no longer repeats section 6's research
("Done", 6 Dec).

**The work before it (6 Dec), on the branch `report-languages`, merged, pushed and deployed, every project translated:** the report
in its reader's language with the quotes set apart and a switch for them, section 4 a block per assistant, one section for
every question and its answers ("Done", 6 Dec).

**The work before it (6 Dec), on the branch `report-full-screen`, merged and pushed:** a report's page in the app keeps its top
in place and scrolls only the report, with a full-screen view ("Done", 6 Dec).

**The work before it (5 Dec), on the branch `after-check-steps`, merged, pushed and deployed:** a page that breaks off read
as far as it came, and each step after a check run on its own, found on a new check of the user's own IELTS platform
("Done", 5 Dec).

**The work before it (5 Dec), on the branch `findings-leftovers`, merged, pushed and deployed:** the review's three leftovers: a
wrong fact in the reader's language, the Sources pages' "listed" said as what was checked, directories not counted as
businesses ("Done", 5 Dec).

**The work before it (5 Dec), on the branch `true-findings`, merged, pushed and deployed, the test project re-run:** the report's findings made true on a real
website (a menu read as the page, a footer cut off, a page asked for that exists, absences claimed that weren't checked),
after a review of the test clinic's live report ("Done", 5 Dec).

**The work before it (5 Dec), on the branch `google-ai-mode`, merged, pushed, deployed and on:** Google's AI Mode asked as
the fourth assistant in every check ("Done", 5 Dec).

**The work before it (5 Dec), on the branch `aio-advice`, merged, pushed and deployed, filled in on the test project:** advice for Google's AI Overview, the last unbuilt
point of the user's list of 30 Nov: a report section (8) and its actions, from the results page each search returns
("Done", 5 Dec).

**The work before it (5 Dec), on the branch `aio-filter`, merged, pushed and live, looked at on the live site:** a full first check on the live site with all
three assistants, and four fixes it found, the main one choosing Google AI Overview on a page ("Done", 5 Dec).

**The work before it (5 Dec), on the branch `vercel-defaults`, merged and pushed to both repositories:** a build on
Vercel that lacks one of the site's three variables takes the live site's value (`frontend/next.config.ts`,
`LIVE_SITE`; `ENVIRONMENT.md`), a value set in Vercel still winning. Why: on 4 Dec at 01:09 UTC Vercel stopped the old
project ("402 Payment required, `DEPLOYMENT_DISABLED`": its own stop on the account, not a failed build); the user
moved the site to a new Vercel project, `seenova-ai`, from the new repository, whose first build (5 Dec, 09:39 UTC) had
none of the three variables, so the site sent its backend calls to `localhost:8000` (Vercel's 404
`DNS_HOSTNAME_RESOLVED_PRIVATE`): nobody could log in from at least 4 Dec 01:09 UTC to 5 Dec 10:11 UTC. The user then set the three
(Production) and pushed `main` to the new repository as LucidSoftware-tech; the site rebuilt a minute later, and since
10:11 UTC the login reaches the backend (checked: `/api/backend/auth/me` 401 without a session, `/api/backend/health`
200, the pages in the three languages 200, the three values built into the live scripts).

**The work of 3 Dec, on the branch `chatgpt-may-differ`, merged and pushed on 4 Dec, live since 5 Dec:** a note wherever
answers are counted and read, saying why the owner's own ChatGPT or Gemini may answer differently ("Done", 3 Dec).

**The work of 2–3 Dec, on the branch `feedback-2-dec`, merged, pushed and deployed on 3 Dec:** the user's list of 2 Dec: the website as AI
reads it with what AI looks for and what to change (a report section and a page), the report and the pages' numbers in
color, the next check's countdown, tours only from their button, the logout loader, the Actions badge, Yandex removed,
Google's AI Overview asked in every check, and the "2/2" question answered ("Done", 3 Dec).

**The work of 22–26 Nov, each merged, pushed and deployed, each waiting for the user's look** (entries
under "Done", newest first): the customers' market read from the website, and websites we can't read, with the two
owners concerned emailed on 26 Nov and what stops AI from reading a website first in every plan (25–26 Nov); the
team's admin page; the queue's page moving on by itself; 10 free checks a day, the queue asked by the server every
15 minutes; the Terms of use, the Privacy policy and the contact; nightly backups and failure alerts; the Answers
page by language, a loader while a choice loads, a brief for every page of a new project; the picture a shared link
shows; the site public at www.seenovai.com; each page's tour once per account; Gemini back on; the research and the
decision page; the user's test of 23 Nov; English as the default language; the free checks' queue; Vercel's
Analytics; the new prices; "Check for free" going to the login; paying with Stripe (no key yet); limits against
abuse; Free Snapshots for prospects. Before them, **(21 Nov) Phase 0 of the report spec**: every item built and
deployed, 0.1–0.3 confirmed by the user. Before that (17–19 Nov): the name Seenova AI and its logo, the list of 17
Nov's first part, Harakatlar, Notoʻgʻri faktlar and Savollar made simple, the PDF download, full-height screens.

**The user's decisions that hold now:**

- The first flow (16 Nov, "confirm, then check"): login → the website and country → the business, competitors
  and questions, confirmed → the check on ChatGPT and Gemini → the first statistics → the project's dashboard.
  One free check an account; one website, one project.
- The database is Postgres on the Contabo server itself since 30 Nov (the user's "Postgres on our server", when pages
  were slow; Supabase in Mumbai from 15 to 30 Nov, its copy left as it was). The backend sends the login email itself
  (15 Nov, "switch to backend": Supabase's emails kept the default sign-in link through six tests, whatever the saved
  templates said). The server at Contabo runs the backend; the frontend talks only to it. Google login comes later.
- The free first check asks 15 questions on ChatGPT and Gemini both (30 Nov: "increase first result 15 chatgpt, 15
  gemini"; about $1.40). Pro and Enterprise may rerun up to 10 questions once a day (30 Nov, the user's choice of three;
  a full Pro check is about $6-7, so a daily full rerun would cost about $200 a month); since 6 Dec Pro three times a
  week, from Monday 00:00 in Tashkent, usable on one day (the user's "3 a week"), Enterprise still once a day.
- The prices of 22 Nov ("What the project is", and `PLAN.md`); Standard and Pro are paid through Stripe (live since 7
  Dec 2026), and for Enterprise a plan is switched on by hand.
- The pilot report "is good for now"; its polishing and sending come after the platform's flow is set up.
- The look is "navy and paper" with our own key icons and Phosphor for the rest; the Uzbek metric names are
  Tilga olinish, Oʻrni, Baho; the name is Seenova AI and the mark two rounds (`frontend/CLAUDE.md`, "Our look").
- A paid request (OpenAI, Gemini) is made only when the user has chosen it, as for the real checks of 16 Nov
  and the one request of 17 Nov. On this computer first checks are replayed (`FIRST_RUN_REPLAY=true`; the user,
  16 Nov: "replay"). Since 22 Nov nothing on the server spends by itself: the paid project is a trial again
  (below), and free checks are capped for everyone at 10 a day since 25 Nov (`FREE_CHECKS_A_DAY=10` on the server; it
  was 2 from 22 Nov; the OpenAI balance was about $2, and an alert comes when it runs out).

**Go on from here.** Nothing is finished until the user confirms it, and most of "Done" since 15 Nov still
waits for their look. The open work, in the order the user picks (ask as a short choice):

0. **Phase 0 of the report spec, item by item, a plan shown before each** (section "Seenova report: source of
   truth" below): every item built and deployed (step 1, 0.1–0.9, 21 Nov), 0.1–0.3 confirmed, the rest waiting for
   the user's look. Spec §2: Phase 1 waits for the demand signal (at least 5 paid First Audits out of 20 offers);
   until then the First Audits are made with these tools plus the founder's review. The Phase 0 review (21 Nov)
   found three gaps before the demand test; the close-out (branch `phase0-closeout`, merged and deployed 21 Nov) handles them:
   Gemini paused for Google's terms (back on since 23 Nov, the user's choice), each evidence card's channel and place, the
   digest's change over the same questions; the links open at www.seenovai.com since 23 Nov.
1. The rest of the user's list of 17 Nov: the bug in the dynamics window, which waits for its screenshot. The report's
   competitors and sources (3–4) were rebuilt on 29 Nov from the live report itself (no screenshot came), waiting for
   the user's look. (Savollar, point 5, was made simple on 18 Nov from the user's own screenshot of it.)
2. The live site: public at https://www.seenovai.com, and `FRONTEND_ORIGIN` on the server is that address (23 Nov).
   A shared link shows a picture in its language since 23 Nov. Left: the PDF on the live site and the emailed
   report's attachment. Chrome is installed on the server since 29 Nov, and it waits for a rule in Vercel's
   Firewall that lets the server's address through (Vercel answers the server with its Security Checkpoint; see
   "Done", 29 Nov). (The contacts on the public pages came on 24 Nov, `robots.txt` and a sitemap on 29 Nov.)
3. The database moved to the server itself on 30 Nov 2026 (the user's "Postgres on our server": "Too slow, some pages
   are not even opening"): a report made afresh takes 0.05–0.13 s there (1.9 s against Mumbai). Left: a copy of the
   nightly backup kept off the server, and the Supabase project, to delete when the user is sure.
4. Stage 5 of `PLAN.md`, ready for a paying client: new passwords, and a lawyer's answer on where personal data may
   be stored (the domain, the limits against abuse, the nightly backups, the alerts, the Terms and the Privacy policy
   are built: 22–24 Nov).

**Waiting on the user (ask once, don't block on it):**

- (7 Dec) Pro's cost before 1 Jan 2027 (Gemini Flash's price doubles): measured on the first Pro customers, the user's
  "Keep, measure first"; and whether to fix the downgrade (every question still asked) and the plan page's texts.
- (7 Dec) Stripe: the first real payment, to see the plan switch on by itself (the plan page's "Choose" → Stripe's
  checkout → back to the plan page; the webhook sets the plan within a minute); the live key rotated, as it passed through
  the chat (Stripe: the key's ⋯ → Rotate key, the new value into `backend/.env.server`, then the server's line replaced);
  whether the Stripe account's public business name and logo, shown on the checkout and the card statement, should be
  Seenova's (the account is the user's older one, used by another product).

- (5 Dec) The new Vercel project `seenova-ai` serves www.seenovai.com with its three variables (Production) since
  5 Dec. Not checked: Web Analytics switched on in it. The old project, stopped by Vercel on 4 Dec, can be removed when
  the user is sure. `FRONTEND_ORIGIN` on the server stays as it is while the domain is the same.

- (3 Dec) DataForSEO: its API password reset (it passed through the chat) and money added ($0.43 left on 5 Dec after the
  AI Overview advice's searches and the AI Mode test, about 7 free checks with AI Overview at $0.06 each; nothing warns
  when it runs out); the new password into `backend/.env.server`, then copied to the server.

- (30 Nov) For the list of 30 Nov: a top-up of the OpenAI balance before the 15 + 15 first check goes live (about $0.66
  of each free check is ChatGPT's; the balance was about $2 on 22 Nov); a DataForSEO account for Google's AI Overview
  (`DATAFORSEO_LOGIN`, `DATAFORSEO_PASSWORD` in `backend/.env.server`); whether to try the new question rules once (a
  paid request of about a cent); where to keep a copy of the nightly backup off the server; when to delete the Supabase
  project, left as it was at the move.
- (21 Nov, back on 23 Nov) Gemini with Google Search breaks Google's terms (Service Specific Terms 20(k)) until Google
  permits it in writing; the user turned it back on on 23 Nov, on EngProgress's Google Cloud account. The letter to
  Google is drafted (a Claude Doc, 23 Nov; the user filled the signature) and waits: its volume, project and contact
  blanks, then the "Contact sales" form. A Google Cloud project of Seenova's own would keep a suspension off
  EngProgress.

- (30 Nov) Google's AI Overview: the user asked for it in their list of 30 Nov, made a DataForSEO account (its first one
  could not be verified, phone verification "not available" for it; a second one was) and its login is in
  `backend/.env.server` (it passed through this chat: reset the API password before adding money). The test of 50 buyer
  questions ran the same day ("yes run", $0.166, live mode, desktop, from Tashkent): an AI Overview for 34 of 49 answered
  (Uzbek 19/24, Russian 15/25; one failed on Google's side), about 280 words and 10 cited pages each, most cited pages as
  Google's `google.com/goto` links to follow; a tracked brand named in 19 of the 34, the client itself in 9, in 2 of the 5
  projects. `aio.py` now asks again a call refused as unverified (DataForSEO's servers disagreed for a while after the
  verification) and a search failed on Google's side, neither charged. Asked how to build it in, the user chose "Third
  assistant": built the same day (`app/serp.py`, "Done", 30 Nov), off on the server until `google_aio` is in its
  `ANSWER_ENGINES` with the login in its `.env`; tried for real twice ($0.006: one search with no overview, one with an
  overview of 377 words and 13 pages, every Google link followed). Left about $0.82: about 14 free checks.
- (29 Nov) Google's AI Overview as a third assistant: "Not now", the user's choice, after asking how to add it, what
  DataForSEO is, why Peec collects with its own browsers ("I need own our") and whether DataForSEO is reliable. Found:
  Google lists Uzbekistan, Uzbek and Russian for AI Overviews; DataForSEO returns an AI Overview's text and cited pages
  for about $0.0012 a search (queue) or $0.004 (live), refunded when none is shown; our own collector would need
  Uzbek residential proxies and Google's bot checks passed, at our risk under Google's terms (spec §9.2, §12 rule it
  out for now). Ready when it comes back: `backend/pilot/aio.py` (the branch `aio-pilot`, merged and pushed on 30 Nov, when the user said "commit, push") and the
  50 buyer questions in `backend/pilot/out/aio-questions.json` (this computer only); it needs a DataForSEO account
  (`DATAFORSEO_LOGIN`, `DATAFORSEO_PASSWORD` in `backend/.env.server`), about $0.20. The spec's own test (§9.3 question
  3) and a comparison with Google on the user's phone in Tashkent come before any build.
- (17 Nov) The screenshot of the bug in the dynamics window, the last of the list of 17 Nov (only Brend savollari's
  arrived; Savollar's came on 18 Nov and the page was rebuilt; the report's competitors and sources were rebuilt on 29
  Nov without one).
- (29 Nov, parked by the user: "Park it for now") A rule in Vercel's Firewall for the server's address (its IPv4 and
  IPv6, action "Bypass"), when the user wants the PDF: Chrome is installed on the server, but Vercel answers every page
  to the server with its Security Checkpoint (403), so the report can't be printed there. Then: deploy `delivery.py`
  (the one-page guard), set `CHROME_PATH`, download a PDF through the site. Until the rule exists `CHROME_PATH` stays out of the server's `.env`, the PDF buttons
  open the print dialog and the emailed report has no PDF. (Vercel's login: settled on 23 Nov.)
- The paid project on the server: the user's own site, switched to Standard by hand on 16 Nov for the first
  weekly check, and back to a trial on 22 Nov (the user's choice: "Skip it this week", to keep the OpenAI balance of
  about $2 for visitors), so the timer leaves it. Back on: `python -m app.admin plan <id> start` (without `--trial`).
- (22 Nov) The OpenAI balance is about $2, which the user can't top up for now; free checks were capped at 2 a day on
  the server, 10 a day since 25 Nov (the user: "need to make daily check 10 not 2"; `FREE_CHECKS_A_DAY=10`, the
  previous `.env` kept as `.env.bak-before-cap10`). Past the cap a check joins the queue (live since 22 Nov), and when
  the balance is empty a check goes back to it and the team gets an alert; since 25 Nov the server asks the queue by
  itself every 15 minutes within the day's limit (`geo-queue.timer`), and by hand: `python -m app.queue --run N`.
- New passwords, since all were pasted in chat on 15 Nov: the server's root password (since 29 Nov it no longer
  opens SSH, which takes keys only; it still opens Contabo's web console), the Supabase database password (the same
  one, and it still opens the database) and the Gmail app password; each goes into `backend/.env.server` (ignored by
  git), not into chat.
- Google: Gemini runs through Vertex with the IELTS project's Google Cloud project and a copy of its
  credentials, for now; a Google Cloud project of our own is owed. A Gemini API key (the other path in
  `backend/app/engines.py`) has never run.
- A mail service on the product's domain for the emails' sender: Gmail's account is for login codes and testing.
  (The site's address is the user's domain, www.seenovai.com, since 23 Nov.)
- Contacts for the pilot report's last page. (The public pages' contact is settled: since 24 Nov the footer, the Terms
  and the Privacy policy give the email the user chose, and no Telegram, the user's "Email only".)
- Three answers pasted from the ChatGPT app, to compare the app with the API.
- (Settled by the landing page's rebuild, 16 Nov, waiting for the user's look.) The weekly Telegram report is
  marked "tez orada" and "no sign-up needed" is gone: the free check is "sign in with your email, no card".
- The frontend on Vercel (the user, 15 Nov: "geo right now will be in Vercel, then it will be in its domain, I
  don't know yet"; the subdomain is for the API only). The browser calls the backend through the frontend
  (`/api/backend`, a rewrite), so the login works from any domain; the user used it there on 16 Nov (the
  fifteen corrections). Vercel's variables are in `ENVIRONMENT.md`. The Vercel connector in this session is
  not authorized.

**What is measured (details in `backend/PLAN.md`, change log):** an answer with web search costs $0.024 to
$0.077 on OpenAI's models ($0.044 on `gpt-6.1-terra`, the default) and about $0.035 on Gemini. A first check
on both assistants (ten questions on Gemini, five of them on ChatGPT, the brand questions) took about five
minutes and cost $0.84 (16 Nov; since 30 Nov it asks 15 on both, about $1.40 by that measure, not yet measured); a weekly check on Standard (ten questions on both, six brand questions) took
about seven minutes and cost $1.63. At that rate Standard's 25 questions cost about $3.50 a check, about $15 a
month against its $34.99. Gemini Flash's price doubles on 1 Jan 2027. Answers differ between runs and between
models (about half the businesses in common); the pattern over many answers holds.

**On this computer only, never in git** (the repository is public): the OpenAI key (`backend/pilot/.env`, read
by `backend/app` too), clients' briefs (`backend/pilot/briefs/*` except the example), clients' report files
(`frontend/pilots/*.json`), the answers collected (`backend/pilot/out/`), the local database
(`backend/local.db`) and the Python environment (`backend/.venv`). Never write a client's name into a file
that is committed.

**To run it:**

- Frontend: `cd frontend`, `npm run dev`, http://localhost:3000. On this computer `node` is not on the shell's
  path: `export PATH="$HOME/.nvm/versions/node/v22.23.1/bin:$PATH"` first. Login needs the backend running
  (below): any email, and the code arrives by email (since 16 Nov this computer's `backend/.env` has the server's
  `SMTP_*`; without them the code is printed in the backend's log). An account sees its own projects (the slice
  `projects` is on here); one without a project starts at the first check. With `NEXT_PUBLIC_LIVE` empty the
  login is a mock again (demo@geo.uz with any six-digit code) and every page shows the sample project "Oq Tabassum".
- A pilot report: http://localhost:3000/ru/pilots/<slug> (the first client's two files are in `frontend/pilots/`).
  To make one: `cd backend/pilot`, `set -a; . ./.env; set +a`, `python3 pilot.py briefs/<brief>.json`.
- Backend: `cd backend`, `. .venv/bin/activate`, `uvicorn app.main:app --reload --port 8000`; `GET /health` says
  which assistants have a key and whether first runs are replayed (`FIRST_RUN_REPLAY=true` in `backend/.env`:
  no paid request, and every step of the first check says in a banner that it shows a saved check, not the
  website typed; remove the line for a live run, about $0.85 on both assistants). A login code is emailed (the `SMTP_*` lines in `backend/.env`), or
  printed to the server's log when they are removed.
- To check a pilot report as a PDF: Chrome headless, `--print-to-pdf` against the dev server.

## How we work

1. **One page at a time.** For each page the user sends Peec's screenshots of that page. Say which of its
   information we need and which we don't, build it, wait for the user's corrections, apply them. Only then
   start the next page.
2. **Clear enough for a business owner.** Every number and chart has to be professional, clear and simple
   to explain, and it has to help a decision. A block says in a plain sentence what its numbers mean and
   how to read them. On a page, the numbers and charts come first and the "what to do" blocks under them.
   Every table heading, figure and mark explains itself on hover (a tap on a phone), as on Peec: the rule
   is in `frontend/CLAUDE.md`, "Explanations on hover".
3. **Three languages, always.** Every piece of interface text goes into `uz.json`, `ru.json` and `en.json`.
4. **Check before saying done.** Open the change in a real browser, on desktop and phone width, and run the
   type check and the linter. Judge speed on a production build, not on `npm run dev`.
5. **Variables are reported (the user's rule, 15 Nov).** A change that adds, renames or removes a variable
   updates `ENVIRONMENT.md` in the same piece of work, and the reply names the variable, where the user has to
   set it (this computer, Vercel, the server) and to what. A secret's value is never written in the repository
   or asked for in chat: it goes into `backend/.env.server`, which git ignores.
6. **Finished means the user said so (the user's rule, 15 Nov).** When a feature is built and checked, say so
   and ask the user to confirm it. Only after they do is it written as finished in "Done" and in `PLAN.md`;
   until then it is recorded as built and waiting for their look. Every feature that is confirmed is
   documented: what it does, where it lives, how to run it, what it needs.
7. **Commit only when the user asks.** Say plainly which branch the work is on. "commit, push" has meant each
   time: a branch for the work, a commit, a merge into `main`, and a push of both. Before any commit, check
   that no key and no client's name is in it.

## Done (newest first; the latest of 7 December 2026)

- **Built, waiting for the user's look: a project's plan from the admin page, each change emailed to its owner (7 Dec), on
  the branch `admin-plans`; merged, pushed and deployed the same day (the user: "deploy push everything"; the server's
  previous `app/` kept as `app.bak-before-admin-plans`; nothing was running).** The user: "I need each user plan control, so I can give any plan for any user
  and if I give it must send an email to each user about their plan". A plan belongs to a project (most accounts have
  one); asked, the user chose a plan lasting until it is changed again, the first check at once as after a payment, and
  an email on every change. Built: `POST /admin/projects/{id}/plan` (`superadmin.change_plan`: start, business, agency, or
  trial to take it back; the project's row held while it changes; 409 `stripe` for a project Stripe keeps the plan of,
  `billing.managed_by_stripe`); the owner's email (`app/plan_mail.py`): given, changed or ended, in the language of their
  free check's page (else the report's, else English), what the plan includes counted from `PLAN_LIMITS`, `CHECK_DAYS`,
  the assistants asked and the reruns, then "your first check has started" or the next check's date in Tashkent time, and
  a button to the project or the plans; nothing sent for a change the owner wouldn't notice. A plan given to a project
  never checked by its plan starts `weekly.first_paid_check`. The admin page (`PlanControl`): the plan on the Projects
  page and beside each project on the Users page, "given by the team" or "paid through Stripe", "Change plan" opening a
  window with the four choices, what each does, what will happen and the email's language; after saving, whether the
  email went (or "tell the owner yourself"). Texts in the three languages; the old plan cell's texts removed. Tests:
  `pytest` 185 pass (4 new, `tests/test_admin_plan.py`: given, changed and taken back each emailed in Russian with the
  plan's numbers and dates, no second first check, Stripe's plans left to Stripe, Uzbek and English); type check and
  linter clean; 12,144 messages parse. Looked at on this computer (a copy of the local database, a test admin login,
  email off): Projects in English (Give Pro, then Standard; "Saved, but the email couldn't be sent", as email was off),
  Users in Russian at 390px (the plan taken back), the window in Uzbek; the three emails rendered (Russian given,
  English changed, Uzbek ended). Seen and fixed: with nothing to change the button read "Change to Trial (no plan)", cut
  on a phone; it reads "Save" now. No new variable. On the server after the deploy: `/health` answers, the plan route asks
  for the admin login (401 `not_admin`), the webhook refuses a fake event; the admin lists read on the live database (7
  projects, all on trial, their emails in English 5, Russian 1, Uzbek 1, none kept by Stripe; every project on the Users
  page with its plan). Not done: a plan given on the live site (it emails a real owner: the user's to do).

- **Built, waiting for the user's look: the plans checked, and the first check right after paying (7 Dec), on the branch
  `first-paid-check`; merged, pushed and deployed the same day (the user chose "Commit, push, deploy"; the server's
  previous `app/` kept as `app.bak-before-first-paid-check`; nothing was running).** The user: "also check out the limitation, subscription plans". Checked: the limits
  (Standard 25 questions, 5 competitors, no owner's facts, Mondays; Pro 50, 5, 20, Mondays and Thursdays; Enterprise 300, 5,
  50) the same in the backend, the plan page and the landing page, and enforced when questions, competitors or facts are
  added; only paid projects checked, each Stripe subscription read again first; reruns Pro 3 a week, Enterprise 1 a day,
  paid only; checkout and the billing page only for the project's owner. A live checkout tried by the setup's key, nothing
  charged: Standard monthly and Pro yearly sessions opened at Stripe's page ($34.99, $799.90), then expired; the account
  takes payments and pays out (US, dollars). Found, the user's choices after: (1) Pro's cost, estimated from the 5 Dec check
  (10 questions on the four assistants and 6 brand questions, $1.71 with the steps after it: about $0.095 a question on the
  four): a Pro project using its 50 questions and 3 reruns a week about $61 a month against $79.99 ($66.66 a month paid
  yearly), about $82 once Gemini Flash's price doubles on 1 Jan 2027; Standard about $14; an Enterprise project of 300
  questions about $285, which its custom price must cover. The user: "Keep, measure first" (the first Pro customers'
  real cost, a decision before 1 Jan). (2) Not fixed, the user didn't choose it: a downgrade keeps every tracked question
  asked (a Pro project of 50 moved to Standard on Stripe's billing page is asked 50 a week; the limit only stops adding).
  (3) Not fixed, the user didn't choose it: the plan page's "Unlimited users" (members aren't built) and Enterprise's
  "Agency-branded reports" (not built; the landing page says "soon"), "Recommended actions" shown as Pro's while every
  project gets them, the landing page's "AI answers a month" (200, 800, 4,800) counted on two assistants (four since 5
  Dec), its FAQ naming three, the plan cards' empty "Soon" row, Enterprise's request window saying online payment isn't
  ready. (4) Built, the user's "First check after paying": a project that paid waited for its plan's next check day, up to
  6 days for Standard. Now the webhook that turns a project paid (its row held, so Stripe's several events for one payment
  start one check; `billing.handle`'s `on_paid`) starts `weekly.first_paid_check` in a thread of the web process: asked as
  the timer asks it, where `WEEKLY_RUNS` is on, for a project never checked by its plan (a weekly check with answers; the
  free first check doesn't count), unless its next check day is under 12 hours away (`FIRST_PAID_GAP`); the bar shows it
  as any weekly check. The plan page's note after paying says so (three languages). Tests: `pytest` 181 pass (2 new in
  `tests/test_billing.py`: one event of a payment tells once, the rule's cases). (5) Stripe shows the account's name, the
  user's own, on the checkout and the card statement (Settings → Business → Public details, the statement descriptor).
  No new variable. On the server, the rule read against every project: `WEEKLY_RUNS` on, the four assistants, no
  project paid, so nothing started; `/health` answers and the webhook refuses a fake event. Not tried with a real payment.


- **Done on the server, waiting for the first real payment: Stripe live (7 Dec), no code change.** The user: "users cannot
  pay into subscription need to switch on the stripe". The code of 22 Nov had never had its key: the plan page's "Choose"
  asked for a plan by hand. Asked, the user first chose test mode first, then "no test": live at once, with a new
  restricted key ("Full access except sensitive operations": no payouts or transfers; named Seenova AI; the account's two
  older live keys belong to another product of the user's and Stripe never shows them again). The key came through the
  chat, then into `backend/.env.server` and the server's `.env` (the one before kept as `.env.bak-before-stripe-live`).
  `python -m app.billing setup` in live mode: the user's two monthly prices of 22 Nov tagged as Standard and Pro (their ids,
  read off a screenshot then, had a small `l` where Stripe has a capital `I`; the setup refused them and listed the real
  one), the yearly prices made ($349.90, $799.90), the billing page's settings, the webhook with its six events (its
  secret written into the server's `.env` by the command). Nothing was running; the backend restarted. Checked: the four
  prices found by their lookup keys with their amounts, the webhook enabled, the billing page's settings there; from
  outside, `/health` answers and the webhook refuses a fake event as `bad_signature` (it answered 503 without the key). Not
  done: a real payment (the user's to make, on their own project), the key's rotation, the account's public name. No
  new variable; `STRIPE_SECRET_KEY` and `STRIPE_WEBHOOK_SECRET` set on the server (`ENVIRONMENT.md`).

- **Built, waiting for the user's look: the resume kept to weekly checks and to one process, Pro's 3 reruns a week, and the
  bar's timer from the server (6 Dec), on the branch `resume-reruns-timer`; merged, pushed and deployed the same day (the
  user chose "Commit, push, deploy").** The user: "check updated
  report". The audit (`docs/`) had a new section on `03ee864` and a new document, "When is my next Seenova check?" Checked
  against the code, with tests that failed first: (1) holds: a failed rerun's id given to `--resume` was taken for a weekly
  check, ended `done` (so a full check in the project's history, its ten questions or fewer), its report issued and emailed;
  (2) holds: taking a check to resume it moved nothing, so a second resume while the first read its answers took it for
  stopped (its calls an hour old), read it again and sent its report twice. Both only when the team runs `--resume` by
  hand. Found on the way: a rerun runs in the web process, so a restart left it "running" for ever, the day's rerun used
  and the Overview asking for it every five seconds. The document's facts hold (one rerun a Tashkent day; on a phone the
  bar showed neither the countdown nor the trial; at zero it said "Next check is starting" by the browser's clock; right
  after 06:00 it jumped to the next check day while that morning's check was still asking; two starts at the same moment
  could both pass); the rest of it is a proposal, with "3 reruns a week for Pro" as a requested change. Asked, the user
  chose "Fix both + stuck rerun", "3 a week" and "Fix the timer". Built: `--resume` and `--reread` take a weekly check only
  and take it in one statement (`weekly._claim`, as it was read: its status, error and mark), a check's process marks it
  alive (`runs.moved_at`, a new column added at start: at its start, a claim, every minute of its reading, `weekly._mark`),
  and a check counts as stopped only when its calls and its mark have stood still for half an hour (`slots.stopped`); Pro's
  reruns three a Tashkent week from Monday 00:00, Enterprise and the team's accounts on other plans one a day
  (`rerun.allowance`, `usage`), counted in the period a rerun was started in, one at a time (409 `rerun_running`), the
  project's row held while a start is counted, one that failed, got no answer or was left by a stopped process given back,
  a stopped one ended `stopped` by the next start (`_settle`); `GET /reruns/latest` adds `allowance`, `serverTime` and
  `schedule` (`projects.schedule`: the next check, and what the one that came due is doing from its row: waiting up to 6
  hours, collecting with its answers in, reading until its report is issued, ready for 12 hours with its id, delayed for a
  day when it failed or its process stopped). The bar (`CheckStatus`): the countdown on the server's clock; at zero "Check
  due · checking…" and the server asked; the due check's state in its place ("Checking now · 12/40", "Reading the
  answers", "New report ready" linking to its report, "Check delayed"), asked every minute meanwhile, the page read again
  when a check is seen finishing, each state said once to a screen reader; on a phone too, shorter ("9h 24m", "Checking
  12/40"), its explanation on a tap; Pro's reruns left on the button ("Rerun 2/3"), and the window says how many are left
  until when, or why one can't start (one running, the week's used). Texts in the three languages (`Rerun`; `nextNow` and
  `rerun_used_today` gone). Tests: `pytest` 179 pass (5 new: `tests/test_recovery.py`, 2 failing on the code before,
  with a takeover once a resume's own process stood still half an hour; `tests/test_rerun.py`'s week, Sunday night, one at
  a time and a stopped rerun; `tests/test_next_check.py`'s states), `-m page` 24 pass; type check and linter clean; 12,051
  messages parse. Looked at on this computer (one local project paid on Pro for the look, a second backend with
  `WEEKLY_RUNS=true`, stand-in checks; all put back after): the bar in English on desktop ("Next check in 9h 24m",
  "Rerun 3/3"), the window ("3 of 3 reruns left this week, until Monday, December 7, 00:00 Tashkent time"), the week's
  reruns used ("All 3 reruns of this week are used…"), and collecting, reading, ready and delayed in English on desktop
  and Russian and Uzbek at 390px, nothing wider than the screen; on a phone the language switch now wraps to a line of its
  own. Not looked at: "waiting" and "checking…" (they need the clock at a check's time; in the tests). No new variable;
  one new column. No paid Pro project is on the server, so nobody's reruns change; no other page or plan text speaks of
  reruns. Not done from the document: a request id on a start (a second press giving back the same rerun), a history of
  uses with the rule's version, a block of its own on the Overview (the bar shows both on every page), and "delayed" for a
  check the timer never started (after 6 hours the countdown goes on to the next). Deployed (the server's previous `app/`
  kept as `app.bak-before-resume-reruns`; nothing was running; `runs.moved_at` made at start; Vercel's build passed in 40
  s). On the server, every project's new rerun answer read there: the user's platform (a team account) one rerun a day as
  before, the trial projects "plan", no schedule (no project is paid); through the site the login pages answer in the
  three languages, `/health` answers and the rerun's route asks for a login. Not looked at live: the bar inside the
  workspace, which needs a login; writing a short session for the team's test account into the live database was refused
  by the permission check, so it waits for the user's look.

- **Built, waiting for the user's look: one rule for comparing two checks, and a check that broke off resumed (6 Dec), on
  the branch `comparison-recovery`; merged, pushed and deployed the same day (the user chose "Commit, push, deploy").** The user pasted the audit's ordered backlog (`docs/`, updated by its
  author at 18:29: "I'd fix three things first: how Seenova measures change, whether an issued report stays accurate
  over time, and whether a collection failure loses paid answers"). Checked on today's code: (1) holds: one question
  always naming the client and one never, answered 1 and 3 times then 3 and 1, read "1 of 4 → 3 of 4", +50 points told as
  material (reproduced); two questions swapping Tashkent and Samarkand were compared and called "asked alike" (the
  settings hash a set over the whole check; read in the code); the Overview's rerun card summed each question over every
  assistant, unmatched (read); (2) built and deployed an hour after the audit was written (its probes ran on the code
  before; its unfinished case, a competitor added later, a test now; left: a calculation version on each report); (3)
  holds: the check committed its answers five at a time, so a seventh save that failed kept 5 answers and 5 completed
  slots of 6 paid for (reproduced), and a check that broke off could only be asked again whole; 4–6 are product and
  testing work (three priorities with their quote and page, Uzbek–Russian pairs, a test check through every output with a
  delivery log), not built. No finished check on the server has more than one answer to a question on an assistant and
  no rerun has run, so nothing sent changes. Asked, the user chose "Fix 1 and 3". Built: (1) `metrics.match` (a
  (question, assistant) compared when both checks answered it in the same words from the same place, `place_key`: told or
  not, the country, the city, the whole country not its city; unknown compared and counted), `metrics.weigh` (each counts
  once, its answers sharing its weight, in exact fractions), `metrics.change` on them (the counts stay what came, the move
  and `material` from the shares, each row's `share` and `share_before`; `shared.pairs`, `even`, `left_out`,
  `unknown_place`), the settings hash question by question; the digest through `metrics.change` (one rule, its words for
  "each question counted once"); a done action's result (`fixes._proof`, `even`); the rerun card (`rerun.latest`: the
  rerun's answer beside the check's first on the same question and assistant, `compared`, `why`, `textBefore`). With one
  answer a question, as every weekly check asks, every number reads as before. The frontend: "what changed" adds "(each
  question counted once: X% → Y%)" to each line and says why under its scope when questions were answered unevenly, and
  says how many answers to questions asked in other words or from another place aren't compared; the plan's done action
  the same; the rerun card sums only what it compared and says why another isn't (three languages). (3)
  `weekly._collect` commits each answer with its cited pages and its slot as it comes, Google's results pages with them;
  `weekly.resume` (`python -m app.weekly --resume <run>`, in the team's alert for "internal" and "no_answers") asks only
  the calls that didn't come, as planned, never one whose answer is saved, then reads every answer and sends the report;
  it takes too a check left "running" when its process stopped, once none of its calls has moved for half an hour.
  Tests: `pytest` 174 pass (7 new: `tests/test_comparison_rule.py`, five failing on the code before and one guarding that
  a check of one answer a question reads as before; the resume in `tests/test_process_integrity.py`, failing before),
  `-m page` 24 pass (1 new, failing before); type check and linter clean; 11,961 messages parse. On this computer's local
  project with two checks the comparison is identical to the code before. Seen on the way: on the code before, a check
  with one question answered three times against one of one answer each read "asked the same way: 5 answers in each",
  the first having 3. No new variable, no new column. Deployed (the server's previous `app/` kept as
  `app.bak-before-comparison-recovery`; nothing was running; Vercel's build passed; `--resume` on the server). The user's
  platform's comparison, read from the live API before and after: identical (15 shared answers, 6 brands, 3 sites; `even`,
  nothing left out, every place known). Looked at live on its report: "what changed" as before in English on desktop and
  Russian and Uzbek at 390px, no "each question counted once" (one answer a question), nothing wider than the screen.

- **Built, waiting for the user's look: each check's report kept as it was issued (6 Dec), on the branch `report-issued`;
  merged, pushed and deployed the same day (the user chose "Commit, push, deploy").** After "what is next" the user chose "Freeze each report", the audit's last open finding ("A dated report
  can still use today's tracked roster or action list"). Reproduced first on the code before, on the baseline: a
  competitor removed after the check left its report and its data object (6 brands, then 5); one added later, a name its
  answers hold, was counted in it (named in 8 of its 15 answers); a question moved to another topic showed there; a wrong
  fact found again a week later left it (only the facts whose last check it was were read); and its plan was always
  today's (the report's page read the plan as it stands). Built: the last step after a check (`fixes.after_check`, once its
  plan is made) issues its report (`fixes.issue`; the column `runs.issued`, added at start: the tracked brands, every
  question with its words and topic, the wrong facts it found, the plan with each action's status and what it changed);
  every report of the check reads them there (`projects.view_of`): its own report, its data object and the comparison with
  the check before (read with this check's brands), the digest, the Free Snapshot, the email, and its plan (`GET
  /projects/{id}/actions?run=`, which the report's page and a report in Hisobotlar ask for); the plan's section says "The
  plan as it stood on <date>" (`Report.issuedAt`, `Report.actions.asOf`, three languages). The app's pages, the Actions
  page and Hisobotlar's register read the project as it is now. A wrong fact counts for every check from its first finding
  to its last. A competitor no longer tracked keeps its row (`brands.removed_at`, added at start) and its answers their
  link to it, so a report issued while it was tracked still counts it; tracked again, it comes back with its answers; one
  added later shows in the app's pages at once and never in a report issued without it. The team's commands that revise
  the latest check (`classify`, `audit`, `research`, `google`, `website`, `recheck`, `after`, `brandview`, `briefs`) issue
  its report again; `python -m app.admin issue all` keeps the checks made before as their reports now read (to run once
  after the deploy, free), `issue <project>` issues the latest again. Not kept: the sites' types, the translations, the
  project's own texts, which stay live. Seen and fixed on the way: a Russian line ended "г.." (the long date already ends
  in "г."), the new note and "what changed"'s "Сравнение с проверкой от {date}". Tests: `pytest` 167 pass (5 new,
  `tests/test_issued_reports.py`, each failing on the code before), `-m page` 23 pass (1 new, failing with the frontend
  before); type check and linter clean; 11,934 messages parse. Looked at on this computer (its local checks issued by
  `issue all`): an earlier check's report with "The plan as it stood on December 6, 2026." in English on desktop, Uzbek and
  Russian at 390px, nothing wider than the screen. No new variable; two new columns, added at start. Deployed (the
  server's previous `app/` kept as `app.bak-before-report-issued`; nothing was running; `runs.issued` and
  `brands.removed_at` made at start; Vercel's build passed), then `python -m app.admin issue all` on the server: the 8
  finished checks' reports kept as they read (free). Looked at live on the user's platform's report: in English on desktop
  "0 of 14 actions done" with "The plan as it stood on December 6, 2026.", the comparison with the check before on the 15
  answers both share as before, 40 answers in its report and its data object; its 24 Nov check's report reads the same plan
  and date (kept on 6 Dec, as it then read); in Russian and Uzbek at 390px the same note, nothing wider than the screen.

- **Built, waiting for the user's look: the audit's second review checked and made true (6 Dec), on the branch
  `process-integrity`; merged, pushed and deployed the same day (the user chose "Commit, push, deploy").** The user: "The md file seenova-report-audit.md is updated look at it". Its new
  section, a second review of `89dc788`, confirmed the morning's six fixes and reported four failures in how a check runs;
  each was reproduced by a test that failed on the code before, and the user chose "Fix all five". Found: (1) a weekly
  check saved its answers only after reading them, so one reading that failed (the reading model, its stand-in and OpenAI
  all refusing) rolled the whole check back: the slot log said 10 answered, 0 answers were kept, the money was spent and
  the client got no report; the free check had the same weakness, one such answer ending the visitor's check (the audit
  missed it); (2) a reading against the owner's facts that failed recorded a clean check ("No wrong fact was found"), and
  a wrong fact found before left the report as if corrected (Pro with typed facts only; none yet); (3) Google's searches:
  a project keeps its city as its website writes it ("Ташкент": two of the live projects), DataForSEO knows "Tashkent", so
  their weekly checks would search Google from the whole country while the slot log said Ташкент, and their second report
  would say "asked another way" (their first checks recorded "Tashkent"); a city DataForSEO doesn't list was searched from
  the country and logged as the city; the user's platform (no city, told Tashkent, which DataForSEO lists) not affected;
  (4) a done action's before and after compared different questions on the same assistant ("0 of 1 → 1 of 1"), a gap in
  the morning's fix; (5) a question reworded between two checks was still compared in "what changed" and the digest.
  Fixed: (1) each answer saved the moment it comes, with its cited pages (`weekly._save_answer`), and read after
  (`_read`); a reading that fails is asked again after 20 and 60 s (`engines.read_again`: the weekly check, the free check,
  the facts); one that still fails ends the check "unread", its answers kept, the team's alert giving `python -m app.weekly
  --reread <run>`, which reads them, asks nobody again and sends the report; a check that broke off while asking stays
  "internal"; (2) `runs.facts_unchecked` (a new column, added at start) and `Report.factsUnchecked`: the report's accuracy
  section, its summary, "what changed" and the Wrong facts page say how many answers couldn't be checked against the
  facts (new texts in the three languages), never "none found", and the check before's wrong facts on those questions
  stay listed; the brand answers' website check no longer makes such a check clean; (3) every call is told a city of ours
  by its English name (`places.english`), as the first check always was, DataForSEO's place is found by it
  (`serp.place_of`), and the slot log keeps where a Google search was really made from (`slots.searched_from`: the
  country with no city when DataForSEO lists no such city); (4) the proof over the questions both checks answered on the
  same assistant, asked in the same words; (5) one rule for "what changed" and the digest (`metrics.shared_pairs`): a
  question compared only when asked in the same words. Not changed, the audit's suggestions on what works as designed: a
  first check that couldn't save itself is saved from its page; the email sends the link without a PDF until the server
  prints; a check with answers missing finishes, its scope card saying what's missing; a client found only by its name in
  an answer's text counted with a "neutral" tone; an old report reading today's competitors and actions (the bigger
  "freeze each report" work). Tests: `pytest` 162 pass (8 new, `tests/test_process_integrity.py`: 7 failing on the code
  before, the eighth guarding the "unread" rule), `-m page` 22 pass (1 new, failing first); type check and linter clean;
  11,931 messages parse in the three languages. No new variable. Deployed (the server's previous `app/` kept as
  `app.bak-before-process-integrity`; nothing was running; `runs.facts_unchecked` made at start). On the server, against
  DataForSEO's own list of places (a free call): "Ташкент" and "Toshkent" now find Tashkent, where "Ташкент" fell back to
  the whole country; Samarkand and Chirchiq aren't in the list, so their searches are made from Uzbekistan, and the slot
  log now says so. Looked at live on the user's platform's report in English, Russian and Uzbek (390px): as before, no
  answer left unchecked ("No wrong fact was found"), the four sites "Not read", its data object 40 answers, "what changed"
  on the 15 shared; nothing wider than the screen.

- **Built, waiting for the user's look: the audit's findings checked and made true (6 Dec), on the branch `report-audit`;
  merged, pushed and deployed the same day (the user chose "Commit, push, deploy").** The user asked me to read `docs/seenova-report-audit.md` (written that morning by another tool beside
  this session's work, on the working tree; not in git), then: "Yes fix them but first check whether the audit is
  correctly done, and the issues is really exist". Checked against the code, the live report of the user's platform and
  tests that failed first: its findings hold (its line numbers had moved; two it saw fixed that morning, the missing texts
  and "#8"); of its two "P0", the comparison is a real bug, "old reports change" real in part (freezing a report whole is
  bigger work it ranks too high). Reproduced: (1) "what changed" took a move's way from its count: a check of 3 runs a
  question against one of 1 gave a competitor 9 of 30, then 5 of 10, shown falling, in green (not on the platform's
  report, 15 and 15 there; on every First Audit client's second report), and a site was "new" against a check citing
  none; (2) the top finding said "the shelf is open to whoever gets there first" where AI named a business not tracked in
  every answer (a page test; on the summary and the Free Snapshot); (3) a cited site whose pages weren't read read "No",
  its listing "The pages it cited there don't name you": on the platform's report 4 of the 15 such sites never read (15
  pages a check, two a site in order), Facebook's page read as 1 word and Instagram's as its login screen, both "No"; and
  section 11's lead still gave the rule before 23 Nov ("with a known way onto them"); (4) a question archived after its
  check left the report's lists (15 answers became 13) while the data object counted 15, a section 10 card then said no
  tracked business named, and a question reworded showed its new words over answers to the old (a first check before the
  slot log lost its answers); (5) a done action's before and after read a fall to "0 of 0" when a later check didn't ask
  its questions, and mixed assistants; (6) the answers' CSV downloaded as `….csv.csv`, and a cell starting with "-" or "="
  broke in Excel. Fixed: (1) `metrics.move`: signed `points` give the way, the 2 answers counted on the smaller check,
  `sites.compared`; the digest the same rule; (2) `Report.topFinding.openOthers`, the open shelf only when AI named no
  business; (3) a page not read is null (`fixes._on_page`: no answer, a network that shows posts only after a login, under
  60 words), `checked` per site, 30 pages read, the first of every site first, "Not read" in section 11 (table, target
  list, note), a listing's reason, the app's Sources table, a site's header and verdict and the presence bar; `recheck`
  reads them again; (4) a check's own report holds every question it asked, in the words asked (`projects.asked_words`);
  the report's page and Hisobotlar read the data object first, then that check's report, so a page never shows two checks;
  a first check before the slot log is matched by its answers; (5) `_proof` over the assistants in both, none without
  answers; (6) `toCsv`. Found by parsing every message: the AI task for a weak title held `<title>` and `<h1>` as tags the
  message library can't read (the step showed its key); quoted now. Tests: `pytest` 154 pass (9 new, each failing on the
  code before), `-m page` 21 pass (1 new, failing first); type check and linter clean; the 11,919 messages parse in the three languages.
  No new variable. Deployed (the server's previous `app/` kept as `app.bak-before-report-audit`; nothing was running),
  then `python -m app.admin recheck` on the user's platform ($0): the cited sites a business can be listed on read 11 of
  15 (before, 4 never read and 2 read as a login screen or 1 word), not read Instagram, YouTube and Facebook (a login
  screen or next to nothing) and g2.com (no answer); 14 actions. Looked at on its live report in English, Russian and
  Uzbek: section 11 says "Not read" for those four in the table and the target list, with its note and the new lead; the
  plan's listings for the three networks say to look; section 3 as before (no tracked brand moving 2 answers, the same
  three sites); the check's report and its data object both 40 answers; Uzbek at 390px nothing wider than the screen.

- **Built, waiting for the user's look: every line of the report true (6 Dec), on the branch `report-true`; merged, pushed
  and deployed the same day (the user chose "Make it all true": no paid calls, deployed after).** Asked "what
  is left for perfect report", I read the live report of the user's platform end to end in English and Uzbek and checked
  each line against the data and the website. Wrong: (1) "What changed" compared the whole of the 24 Nov check (15
  answers, ChatGPT 5 and Gemini 10) with the 5 Dec one (40 on four assistants): "You rose to 4th place", "Visibility up 3
  points", "<a competitor> lost 8 points", the chart, and percentages without their counts ("cited in 15% of answers",
  "25 points away"); (2) "who leads" counted the tracked brands alone: section 4 said Google AI Mode "Names nobody" (it
  named other businesses in 10 of 10 answers), Gemini named most two competitors "· 1 of 10" (it named an AI assistant in
  4), section 9 "Nobody named: a chance to be the first" in four topics (Speaking practice: two businesses not tracked
  in 6 of 8 answers); (3) the plan's "Put your prices on your site as text" (high impact, recommended in key figures)
  and "Add a page of questions and answers": the platform's pricing page states its prices in plain text and carries
  FAQ structured data, both judged on the first check's few pages and never again; (4) the website section listed all
  40 pages as English while the platform's 8 Russian and Uzbek pages declare `lang="en"`; (5) an Uzbek quote tagged
  English. Asked, the user said the report must keep every prompt, answer and analysis ("only in language we made some
  changes") and chose "Make it all true". Built: the check against the one before over the answers both share, in
  counts, a move told at 2 answers and 10 points (`metrics.change`, the digest's rule) for section 3, the highlights,
  the risks register, the register of reports (`history[].asked`), the scope card and the chart's note; the businesses
  not tracked counted beside the tracked ones per assistant, topic, language and question (`others`,
  `shelf.questions[].names`) in sections 4, 9, 10 and the register; the first check's site checks judged again on every
  page the website reading reads (`website.site_checks_of`, after every check) and `python -m app.admin recheck
  <project>` (free: the website read again by rule, its AI reasons kept, the plan brought in line); a page's language
  from its words, `wrong_lang` and `no_hreflang`; key figures against the "strongest tracked competitor"; the brand
  questions tagged with their language. Found by the page tests and fixed: an answer's card (this morning's restore)
  numbered the businesses "#8", read as a place where the report says "no rank (unordered)"; it lists every business
  it named in order without numbers, the ones not tracked in a dashed frame. Nothing removed: every question, answer
  and statement stays. Tried on the platform's real website (free page reads): 8 pages flagged `wrong_lang`, no site
  check failing, so the two actions go. Tests: `pytest` 145 pass (5 new), `-m page` 20 pass; type check and linter
  clean; the new texts formatted in the three languages. No new variable. Deployed (the server's previous `app/` kept as
  `app.bak-before-report-true`; nothing was running), then `python -m app.admin recheck` on the user's platform ($0: 40
  pages, no site check failing, the plan 16 → 14 actions). Looked at on its live report: the scope card and section 3 say
  the check before was asked another way and compare the 15 answers both share (the client 0 of 15 in both, no tracked
  competitor moving 2 answers, two sites new and two cited less, each in counts); the highlights open on "Asked another
  way: 4 assistants and 40 answers, 2 and 15 before" where "You rose to 4th place" stood; section 4's AI Mode row names
  two businesses not tracked at 3 of 10, Gemini's an AI assistant at 4 of 10 with the tracked ones' 1 of 10 under it;
  section 9's four topics "Absent" with who AI named there; section 10's cards list the businesses not tracked with their
  counts, an opened answer every business it named without a number; section 7 "EN 32 · UZ 4 · RU 4" and "Declare each
  page's language"; the prices and Q&A actions gone; the brand questions tagged RU and UZ; in Russian and Uzbek the same,
  Uzbek at 390px nothing wider than the screen; as for print, section 3's comparison and every answer's names. Seen and
  fixed the same hour: the chart's note listed the assistants out of order, and the Uzbek line put a suffix on a date.

- **Built, waiting for the user's look: the other languages left out until the reader includes them, and the last of the
  day's cuts back (6 Dec), on the branch `report-include-languages`; merged and pushed the same day (the user: "Commit,
  push, check live"; frontend only).** The user: "is there
  anything data we need to restore cause only language must be fixed in report, and if user asks or clicks include
  uzbek and russian too we must include". Compared with the report of that morning, two more things were missing: each
  answer's tracked businesses in their order with their place and tone (the old opened question showed them; now under
  each answer's header, `NamedInAnswer`), and how each assistant knows the business when its answers differ (the block
  showed the worst case alone; now "Of 6 answers: knows you in 5 · confuses you with another business in 1"). The text
  in other languages than the reader's is left out by default: over the paper "Include text in Russian and Uzbek" (a
  checkbox), and each left-out quote says "Text in Russian is not included." with its own "Include"; the choice kept on
  the device (`quotes-choice.ts`), on paper as chosen. Texts in the three languages, formatted; type check and linter
  clean. Looked at on the live report of the user's platform in a fresh browser: left out by default (48 quotes each
  with its line and "Include", 1% of the text in another language), one quote's "Include" brings all back (the checkbox
  ticked, 23%), unticked out again; an opened answer's "Named, in order"; as for print, the choice made, without the
  checkbox or the buttons. No new variable, no backend change.

- **Built, waiting for the user's look: what the day's changes had cut, back (6 Dec), on the branch `report-restore`, not
  committed (frontend only).** The user: "does report still includes full info about brand, I mean did not you cut the
  infos?" Checked against the live report of the user's platform: nothing was deleted from the data or the CSV, and the
  answers, the brand answers and the originals were folded, not removed; but three things were cut. (1) My mistake in
  "section 8 no longer repeats section 6" (below): it left out Google's own research for the 9 questions section 6 also
  has, and for all 9 Google's research names another competitor and cites another page, with 10 facts section 6 doesn't
  have. (2) Section 4 pooled each assistant's statements, so which brand question each came from no longer showed. (3)
  Section 4's 119 matching statements no longer printed. Asked, the user chose "Restore all three": section 8 shows
  Google's research again, its summary line on the screen and its findings folded behind "Show the research of 9
  questions" (all printed: `Research`'s `folded`, the `skip` of that morning removed, `Fold` moved to shared); every
  statement in section 4 says its questions ("question 3", "questions 1, 4", numbered as the list at the section's top,
  so an assistant that left one unanswered keeps the numbers); the matching statements print under "Matches your
  website (28)". Texts in the three languages, formatted (the ones no longer used removed); type check and linter clean.
  Not looked at yet: on the live report after a push, on the screen and as for print. No new variable, no backend change.

- **Built, waiting for the user's look: the summary tells the real story (6 Dec), on the branch `report-summary-story`;
  merged and pushed the same day (the user: "Commit, push, check live"; frontend only).** Asked "what else can be improved in the report", I measured the live report of the
  user's own platform and offered four; the user chose "Summary: the real story". It ranked the client 4th against its
  tracked competitors (three of them "ahead · 2/40") while the names AI gave most were not tracked (an AI assistant in
  10 of 40 answers, three other platforms in 8 and 7), said only halfway down. Now, whenever AI names
  businesses not tracked more often than every tracked brand: the headline's tag compares with the most named ("<name>
  (not tracked) ahead · 10/40") and the count's color follows it; the competition area reads "4th among tracked" with
  the sentence on who is named more (in Hisobotlar too); the conclusion says "The businesses AI names most are not the
  ones you track: <name> (10), <name> (8), … of 40 answers. Your tracked competitors appear in at most 2 answers.";
  "Named by AI in your place" marks each name "not tracked" and says to add the ones that
  compete in Competitors. Every number from the data object (`providers`, `brands`). Texts in the three languages,
  formatted; type check and linter clean. Looked at on the live report of the user's platform: the headline's tag, the
  competition area, the conclusion and the names marked as written; seen there and changed: the visibility area's tag
  still compared with the tracked competitors (the same count as the headline against another rival), now the same as
  the headline's. Seen, not changed (the user didn't choose it): the week's highlights still say "You rose to 4th
  place" from the comparison with a check asked on two assistants. Not done of the four
  offered: an honest "What changed" (it compares a two-assistant check with a four-assistant one), the conclusion first
  (the scope card before section 1 takes 860 px on a desktop, 1,280 on a phone), section 6 shorter (a quarter of the
  phone report), and the printed version checked. No new variable, no backend change.

- **Built, waiting for the user's look: section 4 shows what to act on, section 8 no longer repeats section 6 (6 Dec), on
  the branch `report-sections-4-8`; merged and pushed the same day (the user: "Commit, push, check live"; frontend
  only).** Asked "is it better now", I measured the live report
  of the user's own platform: section 4 had become its longest section (8,500 px): 129 statements over the four
  assistants, 119 matching the website, the 10 not on it among them, and the "×N" merging promised had merged none (each
  answer words a fact its own way); sections 6 and 8 researched the same lost questions twice (7,000 and 6,500 px). The
  user: "yes, fix section 4 and section 8". Section 4 opens on every assistant's counts (differs, not on the website,
  matches), and each block shows only what differs from the website or isn't on it (a different fact first), its counts
  beside its name, "Everything it said matches your website" when nothing does, and the matching statements folded
  behind "Show the 28 statements that match your website" (on the screen only). Section 8's research leaves out the
  questions section 6 researches and says "Section 6 already researches 9 questions …: questions 1, 2, …", the section's
  name a link; what is left (questions only the overview lost) keeps its own summary, and a report whose section 6 is
  empty (the test clinic's) shows them all as before. Texts in the three languages, formatted; type check and linter
  clean. Looked at on the live report of the user's platform (this computer's checks are replays, without brand answers
  or Google's research): "All assistants: Differs: 0 · Not on the website: 10 · Matches: 119", ChatGPT 4 rows shown,
  Gemini 3, Google AI Overview 3, Google AI Mode none (each with its matching ones folded); section 4 8,471 → 2,012 px,
  section 8 6,509 → 1,498 px (its one line: all 9 questions are section 6's), the page 42,953 → 31,483 px. Seen there and
  changed: the count "not on the website" read grey like a zero, and stands out now when above 0. No new variable, no
  backend change.

- **Built, waiting for the user's look: the report's languages, its section on each assistant and one section for the
  questions (6 Dec), on the branch `report-languages`; merged, pushed and deployed the same day, every project
  translated (the user: "Deploy and translate").** The user: "the section each question gemini knows
  you, and after gemini and AI overview again gemini knows you repeated, I need to make it under section gemini info
  about you or more professional way … and all questions and answers under one"; "I dont like the English, Russian, and
  Uzbek is mixed up in the report … either ask to include or not if yes just make it somehow separate from main
  language"; "better UI/UX for this prompts, and logic research". Measured on the live English report of the user's own
  platform: 48% of its text Russian or Uzbek (the answers' words 72% of the evidence section, 77% of the summary, 51% of
  the research), topics' names inside English sentences ("Write a page about “…”"), and section 4's B a line per brand
  answer (up to 24, "Gemini knows you" again after other assistants). Researched: Peec and Profound track questions in
  each market's language and publish nothing on showing answers to a reader of another; translated content is shown in
  the reader's language with "Translated from X · Show original" (Nielsen Norman Group's Etsy study, Booking.com,
  Amazon's translate-all); brand perception reports give each assistant one block (Semrush's Perception). Asked, the
  user chose "One block per assistant", "One section, a card each" and "Switch + set apart". Built: (1) the questions,
  brand questions and topics translated once a project into the three languages (`app/translate.py`,
  `projects.translations`, the first step after every check, `python -m app.admin translate <project | all>`, about a
  cent a project; a translation whose numbers differ from its original's dropped) and served with the report
  (`Report.translations`); (2) every quote (answers, pages, a question's original) in a tinted block with its language's
  tag (`Quote`), never inside a sentence of ours, and "Quotes in Russian and Uzbek: Show / Hide" over the paper
  (`QuotesRoot`, the choice kept on the device, shown by default); (3) section 4's B: the brand questions once, then a
  block per assistant (whether it knows the business over its answers, what it said once each with the answers that
  said it, each against the website, its answers folded; a brand answer keeps its words from now on, `brandView[].text`);
  (4) "All questions and answers" and "Evidence" one section 10, "Questions and answers": a card a question with a ✓ / ✗
  per assistant and who was named, its answers one tab per assistant, the findings' links (A1…) opening them, every
  answer in full on paper; the report has 16 sections (17 before). Tests: `pytest` 140 pass (2 new); type check and
  linter clean; 177 texts formatted in the three languages; looked at on this computer on a local report (replayed, so
  without brand answers or translations): section 10's ten cards, an answer opened, the quotes hidden and shown, Uzbek
  at 390px with nothing wider than the screen. Not looked at with real data: section 4's blocks and the translations
  (after a deploy and `translate all`). The page tests weren't run (the user's dev server holds the frontend's folder);
  the one that read the evidence section reads section 10. No new variable; a new column `projects.translations`,
  added at start. Deployed (the server's previous `app/` kept as `app.bak-before-report-languages`; nothing was running;
  `/health` answers, the column made at start) and `translate all` run: the seven projects' questions and topics in the
  three languages, $0.0722 (one call timed out on the test clinic and was asked again). On the live report of the user's
  platform in English: four blocks in section 4 ("Knows you · 6 of 6 answers" each), the six brand questions in English
  with their originals, section 10's ten cards in English, the topics' names in English ("Write a page about “best
  platform”"); of the text shown, 23% Russian or Uzbek with the quotes shown and 13% hidden, most of the rest the copy
  suggested for the client's pages, in its site's language, which then hid with the quotes too ("Text in Russian and
  Uzbek: Show / Hide", pushed the same day).

- **Built, waiting for the user's look: a report's page with its top in place and a full-screen view (6 Dec), on the
  branch `report-full-screen`; merged and pushed the same day, when the user chose "Commit and push" (frontend only, so
  no deploy to the server).** The user, with a screenshot of their platform's report
  in the app: "report make the Top sticky and scroll only the body and add full screen only report page". The page's
  title bar stuck, but the strip under it (the report's number and period, the link, Telegram, PDF) scrolled away with
  the panel. Now, from `lg`, the panel is the page's height (`Page`'s `fit`): the title bar and the strip stay, and only
  the gray ground under them scrolls, the contents beside the paper as tall as that frame (`ReportFrame`, a size
  container: the contents take `100cqh`, a section the contents jump to stops 16px under the frame's top). On a phone
  the panel scrolls as before, the title bar sticking: a fixed strip would take a third of its screen. "Full screen" in
  the strip (an icon alone on a phone) lays the strip and the report over the whole window, the sidebar and the title
  bar hidden, and asks the browser for its own full screen (not offered on an iPhone, where the report still fills the
  window); "Exit full screen" or Esc leaves both, and the report keeps its place (one element in both views). The menus,
  windows and hints stay above it (z-40 under their z-50). Texts in the three languages (`Reports.detail`). Checked: type
  check and linter clean; the new texts formatted as ICU messages in the three languages; the dev server's stylesheet
  has every new class, the `lg:` ones after the defaults. Not looked at in a browser: the permission check refused my
  way of logging in on this computer. No new variable, no backend change. Asked at the same time, on the server: the
  three page briefs of the user's own IELTS platform that Gemini's 429 had refused on 5 Dec (`python -m app.admin
  briefs`, about a cent each; no refusal this time): 6 of its 6 pages to write have a brief.

- **Built, waiting for the user's look: a page that breaks off read as far as it came, and each step after a check on
  its own (5 Dec), on the branch `after-check-steps`; merged, pushed and deployed the same day (the user: "Fix, deploy,
  finish").** The user asked for a LinkedIn post on what Seenova AI gives owners and marketers, from the report of their
  own IELTS platform; its only check (24 Nov) predated Google's assistants, and asked, they chose a new one: `python -m
  app.weekly --project` on the server, the four assistants on its 10 questions and 6 brand questions, 40 of 40 answers
  in 589 s, $1.47 (no report address set, so nothing was emailed). The steps after it stopped: a page AI cited broke
  off at 747 KB (`http.client.IncompleteRead`), the page reader didn't catch it, and the one try around the steps
  skipped the research, the website reading and the plan. Built: `web.read_body` keeps what came, in both page readers
  (other `http.client` errors read as a page that can't be read); `fixes.after_check` runs each step on its own, for the
  weekly check and a new project's first check (`after_creation`); `python -m app.admin after <project>` runs them again
  on the latest check. Tests: `pytest` 138 pass (2 new). Deployed (the server's previous `app/` kept as
  `app.bak-before-after-check`, `pilot/web.py` as `web.py.bak-before-after-check`) and the steps run on that check: the
  research of all 9 questions it lost ($0.20), the website ($0.04), 16 actions, the new "Improve your page" on two of
  them; three briefs refused by Gemini's 429 (`python -m app.admin briefs` writes them, about a cent each); $1.71 the
  check in all. The post (a private page, not in the repository) uses its numbers. No new variable.

- **Built, waiting for the user's look: the three leftovers of the report's review (5 Dec), on the branch
  `findings-leftovers`; merged, pushed and deployed the same day (the user: "Commit, push, deploy").** After the re-run below the user said "yes fix" to what was still open. (1) A wrong fact is
  quoted in the language the report is read in: the plan's fact action carries the fact's three languages
  (`fixes.suggested`, `texts`, as the report's wrong facts already did), and every place that quotes it takes the
  reader's (`shared/helpers/facts.ts`, `factIn`: the report's risks register, summary, "what changed" and plan; the
  Actions page, an action's panel and its AI task; the Overview; a question's page); before, an English report quoted it
  in Uzbek, the project's report language. (2) The app's Sources pages, a site's page and the first check's results no
  longer say "you're listed", "not listed" or "sites you're missing from" where only the pages AI cited were read: 32
  texts in each language ("On its cited pages?", "Named" and "Not named", "Sites that leave you out", "86% of what AI
  cites is sites whose cited pages leave you out"). (3) A name an answer wrote that is a cited directory's, medium's,
  platform's or reference's own name ("Catalog24" for catalog24.uz) isn't counted among the businesses named
  (`domains.NOT_A_BUSINESS`, `names_site`; applied when the data object and the report are made, so checks made before
  change too, and the research and the page actions read the same answers); a name that only holds it ("Catalog24
  Clinic") stays a business. Tests: `pytest` 136 pass (one new); type check and linter clean; the changed texts formatted
  in the three languages; the Sources page looked at on this computer in English on desktop and Uzbek at 390px. Deployed
  (the server's previous `app/` kept as `app.bak-before-findings-leftovers`) and the test project's plan brought in line
  without a model call (`fixes.sync`): its report reads 80 other names where it read 84, the four left out all
  directories, none of them any longer among the businesses named in section 5 or in Google's names; its wrong fact in
  English in the risks and the plan. No new variable.

- **Built, waiting for the user's look: the report's findings made true on a real website (5 Dec), on the branch
  `true-findings`; merged, pushed and deployed the same day, and the test project re-run (the user: "Deploy + re-run
  test").** Asked "what else, what can be improved in overall report", the test clinic's live report was read
  through (25,000 words, 88,000px on a desktop, 63% of it the answers in full) and four kinds of fault found: findings that
  are wrong on a real site, a summary that misses the story (the lead is Gemini's 15/15 while ChatGPT names the clinic in
  6/15 and Google's AI Overview in 2/10; the business named nearly as often as the clinic isn't tracked), the length on a
  phone, and AI Mode missing from section 8. The user chose "Fix wrong findings" first, then "Build it" for its plan.
  Found: the website check gave the model each page's first 1,600 characters, on that site the same menu on all 38 pages,
  so section 7 said the site states 0 of the 5 reasons AI gives, among them the JCI accreditation its about page names (at
  character 5,013) and the check-ups of the page AI cited six times; the first check's reading kept 15,000 characters of
  the home page and the address stood at 22,575, so every brand answer's address read "not on the website"; the research
  got 14,000 characters of the first check's 8 pages, so its "closest page" to inpatient care was the menu's item and a
  page on a topic the clinic has a page on was asked for; "you aren't there" was said of sites whose cited pages alone
  were read. Built: a site's repeated text (menu, header, footer) found across its pages, per language, kept once
  (`web.common_text`, `site_wide`); the website check reads each page's own text (4,000 characters, the site 80,000); the
  first check's reading puts the repeated text, the address with it, at its head, and the brand check reads 24,000
  characters of it; the research reads the website reading's crawl (`website.crawl_kept`, one crawl for both), each
  question given its closest pages first (`research.client_site`); a topic's page action takes the client's page the
  research found ("Improve your page for …", its brief reworking that page from its own words in the check's reading,
`website.kept_page`; `fixes.client_page`); the one crawl kept a quarter of an hour and then forgotten; a page reached by http
  and https or with "www." read once; a business the model spelt two ways named once; the listings' wording says what was
  checked ("The pages it cited there name … not you", "Appear on the … pages AI cites", "Check and complete your Google
  Business Profile", the sources table's "On its cited pages?", the risks register), in the three languages;
  `python -m app.admin brandview <project>` checks a first check's brand answers again. Tried on the clinic's real site
  (free page reads): the repeated text 2,137 characters (the Russian menu and the footer with the address, phones and
  hours), each page's own text opening with its content, the accreditation within what the model reads, one /en/checkups;
  the first check's reading holds the address at character 1,784 (cut before) and the menu once (nine times before); the
  research's first page for inpatient care is the inpatient page, for check-ups the check-ups page. Tests: `pytest` 135
  pass (8 new, `tests/test_site_text.py`); type check and linter clean; the changed messages formatted in the three
  languages. Not changed: the app's Sources page still says "not listed" in the same sense; directories counted among the
  businesses (two medical directories among the names). Deployed (the server's previous `app/` kept as
  `app.bak-before-true-findings`, `pilot/web.py` as `web.py.bak-before-true-findings`) and the test project re-run, $0.27
  on Gemini (research $0.108, website $0.083, brand answers $0.075; Gemini's 429 twice, asked again): section 7 says 6 of
  6 reasons on the site, each with the page's words (0 of 5 before); the research's closest pages are the inpatient,
  check-ups and neurology pages, so 4 of the 6 page actions read "Improve your page for …" (paediatrics and
  gastroenterology have no page of their own among those read); every brand answer's address matches (it read "not on
  the website"): 25 confirmed, 3 unverified, 1 contradicted, Google's AI Overview giving Saturday hours from 08:30 where
  the site's footer says 09:00, now a wrong fact with its action. Seen there: a business spelt with brackets and without
  counted twice (fixed and deployed after; it shows from the next reading); a wrong fact is kept in the project's report
  language (Uzbek here), so the English report's risks and plan quote it in Uzbek (not changed). No new variable.

- **Built, waiting for the user's look: Google's AI Mode as the fourth assistant (5 Dec), on the branch `google-ai-mode`;
  merged, pushed, deployed and turned on the same day (the user: "Commit, push, deploy, turn on").** After the test of 50 questions the user chose "Add it". `serp.ask_ai_mode` asks DataForSEO's AI Mode
  ($0.004, about 9 s) and reads its answer as an overview's; `engines.ask` routes `google_ai_mode`; `ANSWER_ENGINES` takes
  it with DataForSEO's login; it gets every question of a first check and both brand questions; a search with no answer
  is excluded as `no_ai_answer`; its surface `serp_ai_mode` ("Google's AI Mode tab"). The frontend: in the assistants'
  list (`ENGINES`, so the plan page, the switchers and the progress show it), its icon, its seat on the first check's
  ring, its name and texts in the three languages; the landing page keeps its three tiles. Tests: `pytest` 126 pass (one
  new). Looked at on this computer with three stand-in answers on a local project (removed after): the scope card in
  English and Russian at 390px, its row in "Each AI assistant", the method. Deployed (the server's previous `app/` kept as
  `app.bak-before-ai-mode`, its `.env` as `.env.bak-before-ai-mode`) with `ANSWER_ENGINES=chatgpt,gemini,google_aio,
  google_ai_mode`; `/health` lists the four, on the server and through the site. One real search through the product's
  code ($0.004): an answer in Uzbek, 224 words, 5 cited pages, 12 s. It showed two cleaning faults, fixed and deployed for
  both Google assistants: an image's Markdown left a "!" and its words (images are dropped now), and HTML's entities
  ("&#39;") stayed (read as their characters now). `pytest` 127 pass. About $0.07 a free check more on DataForSEO ($0.43
  left, about 3 free checks with both). No new variable; a new value of `ANSWER_ENGINES`.

- **Tried, waiting for the user's decision: Google's AI Mode on our 50 buyer questions (5 Dec), on the branch
  `ai-mode-test`, not committed.** After "what is next" the user chose "Test Google AI Mode" (Peec offers it). DataForSEO
  has an AI Mode SERP API ($0.004 a live search) whose languages include Uzbek and Russian; `backend/pilot/aio.py --mode
  ai_mode` asked the questions of the 30 Nov AI Overview test from Tashkent ($0.20; `backend/pilot/README.md`): AI Mode
  answered all 50 in their own language (the overview showed for 34 of 49), about 250 words and 4 cited pages each, 9 s
  a search; a tracked brand named in 20 (the overview 19), the client in 14 (the overview 9). Unknown: how many people
  here open AI Mode, a tab of its own. As a fourth assistant it would cost about $0.07 a free check more on DataForSEO.

- **Built, waiting for the user's look: advice for Google's AI Overview (5 Dec), on the branch `aio-advice`; merged, pushed and deployed the same day.** After "what
  is next" the user chose "Advice for AI Overview" (their 30 Nov point 5, "SEO recommendations for AI Overview"), then
  "Numbers, then actions", "Keep, and re-ask the test" and "Report + Actions". Found first: the search a check makes for
  each overview returns Google's whole results page and we kept only the overview. Now each check keeps, per buyer
  question searched, Google's first 50 results and its Google Maps block (`serp.page_of`, `runs.google`, a column added
  at start; no extra cost); `python -m app.admin google <project>` fills in a check made before (about $0.004 a
  question). Counted in code from the data object (`wave.google`, `metrics.google_aio`): the searches with an overview,
  the overviews naming and citing the client, whom they name and what they cite (type, a known route), the questions
  where the client's site is on Google's first page, the searches whose Maps block shows it, every question's row. The
  research also takes the overview's own lost questions (`runs.research.google`, served as `googleResearch`). Actions
  by the spec's rules (`fixes.google_suggested`): Google Business Profile (the seed list's route) when the Maps block
  shows others and not the client, merged into the Google Maps listing when answers cite it; a page about a topic for
  the overview when its questions name others and not the client, the client isn't on Google's first page and the
  research found missing facts (judged on the overview's answers). The website reading flags `nosnippet` and
  `max-snippet:0`. The report's section 8, "Google's AI Overview: how to get into it" (`google-overview.tsx`): the
  numbers with their answers, whom it names, what it cites, what to change first, why it names others, every question
  folded; the three languages; the two actions' own titles. Tests: `pytest` 123 pass (6 new, `test_overview.py`); the
  page tests couldn't run, the user's own dev server holding the frontend's folder; type check and linter clean. Looked
  at on this computer with stand-in data on a local project (7 answers copied as overviews, made-up results pages;
  removed after, the actions brought back): the section in English on desktop, Russian and Uzbek at 390px, the fold,
  the Business Profile action from the Maps blocks; two faults found and fixed (the Business Profile's reason when the
  answers cite Google Maps; a site's count from every assistant). Then the user chose "Commit, push, deploy + fill the
  test": merged and pushed (`aio-advice`), the backend deployed (its previous `app/` kept as `app.bak-before-aio-advice`,
  `pilot/web.py` as `web.py.bak-before-maps`; `runs.google` made at start), the re-ask made five at a time (a search
  takes 40 to 60 s). On the test project the live data showed two faults, fixed and deployed the same day: DataForSEO
  gives Google's results and Maps block as Google's redirects (`google.com/goto`, all 128 kept), so every result's site
  read "google.com" and the client's site was never found; the site is now read from what Google shows under the title
  (`breadcrumb`, `serp.site_of`); and the overview's `google.com/searchviewer` citations, Google's panel about a
  business (a Knowledge Graph id), read as "google.com, reference": they and `google.com/maps` are now Google Maps
  (`web.domain_of`; the test project's 43, the only ones anywhere, relabelled). A search reads Google's first page only
  (9 or 10 results), so a rank past it reads "not in the first 10" (`depth`), not 50. On the test project, searched
  again twice ($0.050 and $0.056; one search failed on Google's side the first time) and researched again ($0.084):
  the overview shown for 10 of 15 questions, naming the clinic in 2 of 10 and a business not tracked in 8; its site on
  Google's first page for none of the 15 (directories hold it: clinics.uz, docme.uz, med24.uz); Google Maps cited by 9
  of 10 overviews; 8 lost questions researched, 6 compared, 18 missing facts; new actions: Google Business Profile
  (high) and 6 pages for the overview. One page's brief wasn't written (Gemini's 429). `pytest` 125 pass. No new
  variable.

- **Docs, 5 Dec: Peec's facts checked again.** The user sent a summary of Peec AI ("some assumptions") and chose "Update
  our Peec teardown". Checked against peec.ai/pricing and the news the same day: the prices stand ($95 / $245 / $495,
  Enterprise custom, 15% off a year), the assistants are 3 of 9 now (Copilot gone; ERNIE, Bing AI Mode, Meta AI new), a
  fourth costs $30–140 a month, $21M Series A (Nov 2025, Singular), about $29M raised, about $10M annualized revenue by
  May 2026; the pricing page names no CMS or Linear integration. Written into the Peec teardown ("The company", "Pricing
  side by side" with our plans of 22 Nov, the engine rows) and the competitor teardown's Peec row. Its point for
  positioning: we cost about a third of Peec a month, but Peec gives about 5 times more answers per dollar, so we never
  claim to be cheaper per answer.

- **Tried, waiting for the user's look: a full first check on the live site with Google's AI Overview, and four fixes
  it found (5 Dec), on the branch `aio-filter`; merged, pushed and live the same day.** After "what is next" the user chose "Test a full first
  check" and, asked who logs in, "You do it all". A test account (a "+aio-test" address of the user's Seenova Gmail, so
  its login codes reach their inbox) got a one-day session written into the server's database (only the token's hash
  left this computer); a Tashkent clinic's website, readable without JavaScript and not a project before, went through
  the live site's four steps in headless Chrome: the reading 2¼ min, 5 competitors found by the search, 15 questions,
  6 brand questions, "We ask: ChatGPT, Gemini, Google AI Overview". The check, 10:27–10:31 UTC: 45 planned, 40
  completed, 5 excluded (Google showed no AI Overview), 0 failed; ChatGPT 15 and 1 brand question, Gemini 15 and 2,
  AI Overview 10 and 2; $1.57 in all with the reading (DataForSEO $0.06 of it); saved as the account's project, its
  page opening the dashboard; then the website (38 pages, 5 criteria, 10 changes, $0.05), the research (0 questions:
  the clinic is named in an answer to each), 10 actions; Gemini's writing model answered 429 and its reading model timed
  out a few times, the stand-ins covering them. AI Overview shows in the live results, the Overview's switcher, the
  report's scope card (with "Google showed no AI Overview for this search"), "Each AI assistant", the brand answers, the
  evidence cards and the snapshot. Found and fixed: (1) choosing Google AI Overview on a page showed every assistant's
  numbers: the page's filter took a word of letters and `google_aio` has an underscore (`parseReportFilters`, now
  `isEngineKey`; the backend filtered right); (2) the scope card's "Not checked yet" stood with its heading alone once
  every assistant is asked (now only when something is unchecked); (3) "(you)" after a tied pair in "Each AI assistant"
  ("A and B (you)"; now "A (you) and B"); (4) the method said "a new conversation" for Google AI Overview too (its own
  sentence now, `Report.method.assistantsAio`, three languages). Checked: tsc and lint clean; the filter parser run on
  six values; a local report asked on ChatGPT alone in English and in Uzbek at 390px (the row kept, the method line as
  before). Merged the same day (the user: "Commit, push") and pushed, live at 10:54 UTC; looked at on the live site:
  Google AI Overview chosen gives its own numbers (the Overview's visibility 20%, where all three's 57% stood; Answers
  10, where 40 stood), no "Not checked yet" row (English, Russian), the method's sentence in the three languages, the
  tie as "A (you) and B" in English and Uzbek; nothing wider than a 390px phone. Then the test's session was deleted
  (the old token answers 401; a restart of the backend with it was refused by the permission check and wasn't needed:
  a session is kept in memory a minute). The account and its project stay: its owner logs in with the "+aio-test"
  address. No new variable.

- **Built, waiting for the user's look: "Your own ChatGPT or Gemini may answer differently" (3 Dec), on the branch
  `chatgpt-may-differ`; merged and pushed on 4 Dec, when the user said "commit, push" (frontend only).** After "what is next" the user chose it of four: point 1 of their list of 2 Dec (their own
  ChatGPT didn't name the brand the report counted in "2/2") is a question every owner will ask. A note says where the
  answers are counted and read: the report's section "All questions and answers" (in its paper look, printed too), the
  Answers page under its numbers, and the first check's answers tab: these are the exact answers we got on that date,
  each question asked fresh as a new customer (no account, no past chats); the owner's app may use another model, know
  their place and past chats, or skip the web search, and answers change between asks, so the numbers count the pattern
  over many answers (`AnswersMayDiffer`, `shared/components/answers/answers-may-differ.tsx`; texts `AnswersMayDiffer`).
  An opened answer (`ChatDialog`) says the same in one line under it (`AnswersPage.dialog.exact`). Looked at on this
  computer: the report in English on desktop and Uzbek at 390px (nothing wider than the screen), the Answers page and
  an opened answer in Russian, the first check's answers tab in English. Type check and linter clean; `pytest -m page`
  20 pass. No new variable, no backend change.

- **Built, waiting for the user's look: the user's list of 2 Dec (eleven points), on the branch `feedback-2-dec`; merged,
  pushed and deployed on 3 Dec.** The user, after "read the docs": (1) a question the report counted as naming their brand ("2/2") didn't name
  it when they asked ChatGPT; (2) logout froze the site; (3) the tours shouldn't start by themselves; (4) "make the AI
  overview work"; (5) the time left to the next check in the place of "Checked once", and Rerun in its own color; (6)
  Yandex "soon" removed; (7) a report more readable, with what to change for SEO and GEO; (8) facts and numbers not
  colored and hard to see; (9) "super useful info about the client's website": every page as AI reads it, what AI looks
  for when it recommends, the important pages, what to improve; (10) a first report that makes a strong first impression;
  (11) a red badge on Actions. Asked, the user chose "Criteria + every page" (9), "Go through them yourself" (8), "Trial
  days left" (5) and navy for Rerun; then, after one part restyled before and after, "Yes, every page", and "Yes, build
  it" for the plan of (9). Done: (2) "Logging out…" in the middle of the screen from the click until the login page
  (`LoggingOut`, both logout buttons); (3) a page's tour opens only from its book button (`PageTour`, Harakatlar's own
  too; the account's memory of tours removed from the frontend, `seen_tours` left on the backend unused); (5) the bar says
  "Next check in 3d 4h", counted to the minute in the browser (the date on hover), a trial "Trial · 5 days left", then
  "Trial ended · choose a plan", an unpaid or cancelled plan "Checks paused"; Rerun is the navy `brand` button; (6) Yandex
  out of `ENGINES`, the landing's tiles (three now), its texts and FAQ, the scope card's "not checked yet" and the
  backend's `NOT_TRACKED` (the landing keeps StatCounter's "Yandex has 22%", a market figure); (11) a red count of the
  actions to do beside Actions in the sidebar, on its icon when the sidebar is folded, refreshed when an action changes;
  (8) the report's numbers in color: the client's counts in its color, each area of the decision brief and each key
  figure green, red or plain against the strongest competitor with a tag ("Rival ahead · 4/10"), the questions
  competitors hold in red, the names AI chose instead in red, the top finding's line red or green, the assistants'
  counts, the competitors' list, the topics' counts and the questions' badges the same; in the app the KPI strip's
  numbers in the client's color or green and red where they are good or bad news (`Kpi.tone`), Questions' "named you",
  Hisobotlar's register (`features/report/components/versus.tsx`; a comparison computed from the data object, not the
  status per area the user dropped on 21 Nov); (9, 7, 10) the website as AI's crawlers read it (`backend/app/website.py`,
  `runs.website`, served as `Report.website`): up to 40 of the client's pages, the sitemap's and the home page's links,
  without JavaScript, each with its title, description, H1, structured data, language, words, prices and phones in the
  text, the answers citing it and its problems; what AI looks for when it names a business in the field, read from the
  check's answers by the reading model, each reason with an answer's own words and the businesses it was given for, and
  whether the client's pages say it with the page's own words, or a section to add with blanks for the client's facts
  (every quote checked word for word in code, a number not on the site made a blank); what to change, ranked by rule
  (access, the reasons not said, then the search basics grouped with their pages). Run after a project is saved and after
  every weekly check, after the research; `python -m app.admin website <project>`. Shown as the report's section 7, "Your
  website as AI sees it", and the app's new page "Your website" under Improve (`/projects/[id]/website`, with its tour),
  in the three languages. Crawled for real on the local project's site: 40 pages in 7 seconds, a page of its sitemap
  answering 404, nine weak titles. Tests: `pytest` 117 pass (5 new, `test_website.py`: stand-in pages and model), `-m
  page` 20 pass; type check and linter clean. Looked at on this computer: the bar, the badge, the logout, the landing's
  tiles, the report's restyled sections and the new page in English and Russian on desktop and Uzbek and Russian at
  390px (with stand-in reasons on the local check, removed after); nothing wider than the screen. Not done: (1) and (4),
  which need SSH to the server (refused by this session's permission check): reading the two answers behind the "2/2",
  and turning AI Overview on (the DataForSEO login in the server's `.env`, `google_aio` in `ANSWER_ENGINES`, the public
  pages' "soon"). Not tried: the reasons with a real model (a paid call of a few cents, the user's to choose). No new
  variable; a new column `runs.website`, added at start.
  Then, the same night (3 Dec), the user chose "Commit, push, deploy" and "one real call": merged, pushed and deployed
  (the server's previous `app/` kept as `app.bak-before-website`; `runs.website` made at start). SSH worked once the user
  had asked for the deploy. The real call, on the user's own project: 40 pages read, 7 reasons from 2 to 9 answers each,
  5 said on the site with the page's words, 2 not ("materials from official organizers", "the computer exam's interface"),
  4 changes; $0.076, 2 min 10 s. It showed one flaw, fixed and deployed: a suggested text claimed something the site doesn't
  show, so the claim itself is now a blank for the owner to confirm. (1) answered: both answers behind the report's "2/2"
  name the brand by its full name (ChatGPT first, citing the brand's own page; Gemini third), so the count is right and the
  user's ChatGPT app answered differently (another model, the user's location and memory, maybe no search, answers that
  vary between asks). (4) done: `ANSWER_ENGINES=chatgpt,gemini,google_aio` and DataForSEO's login in the server's `.env`
  (the `.env` before kept as `.env.bak-before-aio-on`; `/health` lists the three); the public pages name Google's AI
  Overview as asked in every check (`ENGINES`, the landing's tiles, hero pill, plans, FAQ, login panel, the share pictures
  redrawn), the report's "not checked yet" only for a check it didn't answer. About $0.06 more a free check; DataForSEO's
  balance (about $0.82) covers about 14, then its searches fail and the checks go on without it. DataForSEO's API password
  is still the one that passed through the chat.

- **Built, waiting for the user's look: the questions written like real people's (30 Nov), on the branch
  `human-questions`; merged, pushed and deployed the same day, when the user said "commit, push and deploy" (backend
  only; the server's previous `app/` kept as `app.bak-before-human-questions`).** After "Try the new question rules" the
  user asked for a "more realistic, more human writing version", then to read how Peec AI and Vizible AI do it ("make the
  prompts as more realistic, and not too simple, but take the best options"), then for "straight questions" ("top ai
  chat bots", "ielts online practice in uzbekistan"), then shorter ones ("I have education center and I need chat bot,
  what chat bots I can use"). Read: Peec's docs (intent plus context; 25/50/25 informational, commercial,
  transactional; 20% branded; personas ask differently), Seer Interactive's 387 observed prompts (median about 20 words,
  1.24 personal details, 3% keyword-style, 37% tasks for the AI), Profound's guide; Vizible publishes nothing on it.
  The question rules in `firstrun.PROFILE_RULES` now ask for about a third straight questions (three to eight words,
  one may be English in Uzbekistan), about half simple ones (one short situation and a plain ask, eight to sixteen
  words), two or three detailed ones (a criterion or two, at most 180 characters), written as three or four kinds of
  customers read from the website, in spoken Russian and phone-typed Uzbek (o' and g'), the Russian and Uzbek questions
  from different people, every one answered well only by naming businesses; brand questions the same way. Tried four
  times on the user's own site on the server's writing model, nothing saved ($0.045, $0.055, $0.048, $0.062, $0.042;
  the last set shown to the user). `pytest` 112 pass. No new variable.

- **Built, waiting for the user's look: the user's list of 30 Nov (six points), on the branch `feedback-30-nov`; the
  database's move done on the server the same day; merged, pushed and deployed the same day, when the user said "yes"
  to "commit, push and deploy" (the server's previous `app/` kept as `app.bak-before-rerun`; the free check asks 15 + 15
  from then, so the OpenAI balance needs its top-up).** The user, after "read the
  docs": (1) "Rerun or time for next run is not showing up"; (2) "At the initial login the Projects list not working";
  (3) "Back to project is not working correctly"; (4) "Too slow, some pages are not even opening"; (5) SEO
  recommendations for AI Overview, AI Overview shown, "why the AI is choosing for competitors"; (6) a rerun button or
  one a day on Pro, the first result 15 ChatGPT + 15 Gemini + 20 AI Overview, questions in Russian and Uzbek "more
  realistically". Measured first: the server's log for the user's session of that morning; a report took 1.9 s to make
  on the server and project pages 2.5–4 s from outside, every statement going to Supabase in Mumbai; the next check's
  date is shown only for a paid project and none is paid; inside the app the logo led to the public home page, which
  says "Log in". Asked with four questions, the user chose "Postgres on our server", "Daily, up to 10 questions", "15 +
  15, as you asked" and, of the login bug, "Empty or wrong list" (not reproduced on this computer, on the dev server or a
  production build, with an account switch). Done: (4) on the server, Postgres 17 in Docker (`geo-postgres`,
  127.0.0.1:5433), Supabase's data copied with the service stopped for a minute, every table's rows the same on both
  sides (17 tables), the `.env` before kept as `.env.bak-before-localdb`, the night's backup tried on it (956 KB): a
  report 1.9 s → 0.05–0.13 s on the server, the API about 0.4 s from outside; the Privacy policy says the database is
  at Contabo in Germany (its date 30 Nov). (2) after a login and a logout the app loads the next page whole
  (`hardNavigate`), so nothing of the account before can show. (3) the app's logo opens the projects list. (1, 6) every
  page of a project shows its next check (paid) or "Checked once" with the plans, and Rerun: up to 10 questions asked
  again now on both assistants, once a Tashkent day, on a paid Pro or Enterprise project or a team account
  (`app/rerun.py`, `POST /projects/{id}/reruns`); a rerun never counts as the project's check, the Overview shows it
  beside the same questions in the last full check and a question's page counts its answers. (6) the free first check
  asks 15 questions on both (`FIRST_RUN_QUESTIONS` and `FIRST_RUN_CHATGPT_QUESTIONS` 15, ten at a time), the site's
  texts and plan table say 15 (30 answers); the question rules ask for the words people in Uzbekistan type, Russian and
  Uzbek questions different, with good and bad examples (not tried: a paid request). (5) the Competitors page has "Why
  AI names them, not you" (the report's research, moved to shared). Not done: Google's AI Overview (needs the user's
  DataForSEO account, `backend/pilot/aio.py` ready) and so its 20 searches in the first check and its SEO advice.
  Tests: `pytest` 108 pass (one new, `test_rerun.py`; the two slot tests pin the old split). Looked at on this computer:
  login, account switch, the rerun from the bar to the Overview's card and a question's page, in English, Russian at
  390px and Uzbek on desktop, the Competitors page in Uzbek; nothing wider than the screen. Type check and linter
  clean. No new variable; `FIRST_RUN_QUESTIONS` and `FIRST_RUN_CHATGPT_QUESTIONS` default to 15 (`ENVIRONMENT.md`), and
  `DATABASE_URL` on the server is the local Postgres.
  Then, the same day, Google's AI Overview as a third assistant (the user's "Third assistant", after the test of 50
  questions; `backend/README.md`, "Google's AI Overview"; on the branch `google-aio`, merged, pushed and deployed the same
  day, when the user said "yes do step 1", still off on the server; its previous `app/` kept as `app.bak-before-aio`): `app/serp.py` searches each question on Google through
  DataForSEO and reads the overview, "no AI Overview" an outcome (`no_ai_overview`, excluded, not retried); the
  assistants' lists, the scope card, the evidence, the snapshot and the first check's ring know it (`isEngineKey`), its
  name "Google AI Overview" in the three languages; the public pages keep it "soon" (`ENGINES` `live: false`, the
  landing's tiles) until the server asks it. Tests: `pytest` 112 pass (4 new, `test_serp.py`), `-m page` 20 pass; type
  check and linter clean. To turn it on: the login in the server's `.env` and `ANSWER_ENGINES=chatgpt,gemini,google_aio`,
  then the landing's texts and `live` change; about $0.06 a free check (15 questions and 2 brand questions).


- **Built, waiting for the user's look: the report's competitors and sources made clear (29 Nov), on the branch
  `report-competitors-sources`.** Points 3–4 of the user's list of 17 Nov ("Competitors show it more clear",
  "Sourcing make it more understandable"), whose screenshots never came; chosen after "what is next". Looked at on the
  live report of the team's test project first: section 5's conclusion called the most named tracked brand the leader
  at 2 of 15 answers while a name not tracked, in a box below, was in 7; every row repeated its tone and "no rank";
  section 9 listed 38 sites in 3,100px, most cited once, every row "not yours to change · automated", and "Are you
  there?" never said yes or no. Asked with two layouts each, the user chose "One list of all named" and "Short table,
  rest folded". Section 5 (`competitive-position.tsx`): every business AI named in one list, the most named first, the
  tracked brands with their colors and the names not tracked with a dashed square and "unverified" (spec §4.4, rule
  7); businesses named equally often share a row; no rank number (the list goes on under the table, and a place among
  names not shown would mislead); the names past the eighth (more when tied) folded with their counts; the tracked
  brands' tone, place in an answer and share of voice said once under the table, each brand's own words only where
  they differ; the conclusion says "of the tracked brands" and, when a name not tracked is named more often than every
  tracked brand, says that too (`useAreaFindings`, `competitionAhead`). Section 9 (`sources.tsx`, `fold.tsx`): one line
  a site, no row number, the control and the AI's typing said once under the table (a small ◦ marks a site the AI
  typed), "Are you there?" says No for a competitor's own site; past twelve sites the least cited are folded on the
  screen behind one line ("31 more sites, each cited in 1 answer"), every site on paper. Section 9 on the test project:
  3,135px → 907px on desktop. The page tests read a tied brand's row now (`data-tie`), not its rank, and a brand's count
  from `data-k`/`data-n` where a row draws it once (`backend/tests/pagetools.py`). Looked at with a local dev server
  reading the live backend: both sections in English on desktop and Russian and Uzbek at 390px; the fold opened and
  closed (7 → 38 → 7 sites); the Uzbek PDF 35 pages (36 before), every site in it, the fold's button not; no console
  error. `pytest` 107 pass, `-m page` 20 pass; type check and linter clean. No new variable, no backend change.

- **Done on the server, waiting for the user's look: SSH by key only (29 Nov), no code change.** Seen while
  installing Chrome: the server took root logins by password (Ubuntu's `50-cloud-init.conf` said yes), the password
  pasted in chat on 15 Nov, with bots trying passwords every few seconds. Asked, the user chose "Close password
  login". Checked first: root is the only account with a shell; its 4 keys are the user's own, GitHub Actions, the
  IELTS project's deploy and this computer's; since 1 Nov the auth logs show key logins only (this computer, and
  GitHub Actions from Azure addresses), besides our own two password logins of 15 Nov, before the key. Done:
  `/etc/ssh/sshd_config.d/00-keys-only.conf` (`PasswordAuthentication no`, `KbdInteractiveAuthentication no`,
  `PermitRootLogin prohibit-password`; read before cloud-init's file, the first value winning), checked with `sshd
  -t`, applied by a reload with an automatic undo scheduled for 10 minutes, cancelled once a new key login worked and
  a login without a key was offered "publickey" alone. A lost key: Contabo's web console (VNC) still takes the root
  password. Still owed (stage 5): the passwords themselves; the same one still opens the Supabase database.

- **Built, waiting for the user's look: the top finding kept whole on paper (29 Nov), on the branch
  `report-page-break`; merged, pushed and deployed the same day, when the user chose "commit, push, deploy" (Vercel's
  build passed).** Seen while trying Chrome on the server, and chosen by the user next ("Fix the report's page
  break"): on paper the summary's top finding ("Asosiy xulosa") left its title and its card's empty frame at the foot
  of page 2 and its content on page 3, as only its answers were kept whole. Now the block, title and card, stays on one
  page (`top-finding.tsx`, `print:break-inside-avoid`, as its "open shelf" version already did). Tried on the team's
  test project's report, read from the live backend by a local dev server and printed with Chrome on this computer:
  before, page 2 ended on the title; after, it ends on the summary's last line and page 3 opens with the whole card, in
  Uzbek (36 pages) and English (35), the page counts unchanged; the Free Snapshot, which shows the same card, stays one
  page in the three languages. Type check and linter clean; `pytest -m page` 20 pass. No new variable.

- **Parked, the user's choice: Chrome on the server for the PDF (29 Nov), on the branch `server-pdf`; merged and
  pushed the same day, the guard not deployed (it matters only once `CHROME_PATH` is set; it goes to the server with
  it).** After "what is next" the user chose "Chromium on the server"; told why it is needed (a real PDF file from the
  button on phones and in Telegram, and attached to the report's email, where today the button opens the print dialog
  and the email has the link alone) and that the link already works everywhere, they chose "Park it for now": Chrome
  stays installed and switched off until they want the PDF and add the Vercel rule. Done on the server: Google's Chrome for
  Testing 158 (a pinned build, no automatic updates) in `/opt/geo-backend/chrome/<version>`, with `current` pointing
  at it, owned by root and run by `geo`; the 40 Ubuntu libraries it lacked (graphics, fonts, print; a dry run first:
  nothing upgraded or removed) and the DejaVu font, the server having none. Found on the way and fixed: `/dev/null` had
  been mode 644 since 22 Nov 05:21 UTC, when one of our sessions, deploying `digest-material`, ran `cp -a
  app/digest.py /dev/null` (`cp -a` copies the file's mode onto the target). Programs not run as root couldn't write
  to it, so apt couldn't verify its package lists and the server's security updates stopped for a week; only apt's own
  logs show failures (66), no service of ours or the other projects. `chmod 666 /dev/null` put it back; apt updates
  again. Tried: the backend's own `delivery.pdf`, as a one-off process, printed the team's test project's report
  from the live site in English (35 pages) and Uzbek (36), 10.6 s then 4.6 s, with Onest and the Uzbek ʻ in place.
  Then, with `CHROME_PATH` set and the service restarted (`/health` `pdf: true`), a PDF downloaded through the site
  was Vercel's Security Checkpoint ("Failed to verify your browser", one page, 19 KB): Vercel's firewall had begun to
  answer every page to the server's address with 403 (the home page, `robots.txt`; this computer gets 200), whatever
  the browser says it is. So the server's `.env` was restored from `.env.bak-before-chrome` within minutes (no
  `CHROME_PATH`, `pdf: false`, the buttons open the print dialog as before; nothing was running, no visitor got it).
  Built on the branch: `delivery.pdf` refuses a print of one page (`not_the_report`; a report's first page is its
  letterhead and scope card), so a checkpoint or error page is never downloaded, kept or emailed
  (`tests/test_delivery.py`; `pytest` 107 pass). Waiting on the user: a Bypass rule for the server's address in
  Vercel's Firewall; then the guard is deployed, `CHROME_PATH` set and a PDF tried through the site. Seen on the
  way: on paper the summary's top finding left its empty frame at the foot of page 2 (fixed the same day, below).

- **Built, waiting for the user's look: `robots.txt` and a sitemap (29 Nov), on the branch `robots-sitemap`; merged,
  pushed and deployed the same day, when the user chose "commit, push, deploy" (frontend only; live within a minute:
  both files and the login's `noindex` checked on www.seenovai.com).** After
  "what is next" the user chose "robots.txt + sitemap", the live site's last small item. `/robots.txt` lets search
  engines read the public pages and keeps them off `/api/` and the pages behind the login (dashboard, onboarding,
  settings), and names the sitemap; `/sitemap.xml` lists the home page, the Terms and the Privacy policy in Uzbek,
  Russian and English, each with its other languages and English as `x-default` (`frontend/CLAUDE.md`, "Search
  engines"). The report, the snapshot and the login now say `noindex` (the pilot report and the admin login did
  already); they are not listed in robots.txt, which anyone can read and X's crawler obeys (a shared report would lose
  its card). Looked at on this computer's dev server: both files as served, `noindex` on the login (English, Uzbek), a
  local project's report and a snapshot, none on the home page and the Terms, the report's share picture still there.
  Type check and linter clean. No new variable. Once deployed: the sitemap can be given to Google Search Console and
  Yandex Webmaster (the user's accounts, not set up).

- **Built, waiting for the user's look: the first check measures the customers' market, and says when it can't read a
  website (25 Nov), on the branch `market-detect`; merged, pushed and deployed the same day, when the user chose "Deploy +
  fix 2 old reports" (the server's previous `app/` kept as `app.bak-before-market`).** The user asked why projects read "0 / 15", then:
  "what we can do if website does not include the correct answers, or it cannot find info about project, if it was in
  uzbekistan even in usa it must measure I think, just check this part". Checked on the server: step 1's "Where are
  your customers?" started on Uzbekistan and was always sent, and the backend took it as the owner's word, even telling
  the website's reader "the owner says Uzbekistan": all five recent checks were Uzbek, one of them a website for US
  trucking (ELD, HOS, IFTA), asked in Uzbek and Russian about Uzbekistan. And our reader takes a page's HTML without
  JavaScript: that website gave 7 words (its title alone), another 96, against 1,800 to 3,400 for
  the rest, so its profile was guessed from the name, its report listed 8 "failed" site checks it never read and its
  research said what the site lacks. Asked, the user chose "Detect the market" and "Handle unreadable sites" (not
  Chromium on the server). Built: step 1 leaves the country to the website unless the owner picks one; the profile also
  gives the website's own country (`siteCountry`, one call as before); step 2 opens on where the customers are, with a
  warning and "Check … instead" when the pick and the website disagree, and another market writes the draft again
  (`POST /first-runs/{id}/market`, a website read); a reading under 150 words is said so on step 2, the profile writes
  only what the name shows, the audit fails `js_only` in the place of the checks on the words (a high-impact fix with
  its texts and AI task), the research compares nothing (`site_unreadable`, no model call) and its section says why;
  the audit finds US phones ("(415) 555-0134", "+1 …") and prices ("$49"). A readable website without the answers
  needed no change: the research, the brand questions, the wrong facts and their actions already say what to add.
  Tests: `pytest` 103 pass (9 new). Looked at on this computer with stand-in drafts (removed after): step 1, step 2's
  three states in English on desktop and in Russian and Uzbek at 390px, "Check United States instead" writing the draft
  again, and a local project's report with the unread website's section 6 and fix in English and Russian at 390px (put
  back after); no console error. Type check and linter clean. No new variable. The two existing projects whose websites
  we couldn't read had their audit and research run again on the server ($0, no model call): 6 site checks each with
  `js_only` failed in the place of the checks on the words, their false fixes gone (25 → 22 and 18 → 15 actions), and
  their research saying nothing about what their sites lack (8 of 10 and 2 of 3 questions `site_unreadable`, the rest
  with no page cited). Their market stays Uzbekistan until a new check. On 26 Nov their two owners were emailed that
  their report was updated, each in the language they used (English, Uzbek), with a button to the report; the text was
  shown to the user first ("Send both as written"), and one email asks the owner to reply if their customers are in
  another country (a new check for that market would be the user's call, about $0.6). Found right after: one of the two
  projects' new fix was tenth in its plan (sorted by impact, then date, behind older listings), past the eight a report lists, so its
  report didn't show what its email said; asked, the user chose "Put them first": a fix that lets AI read the website at
  all (`js_only`, `ai_bots_blocked`) now comes first in every plan (`fixes.plan_order`), deployed the same day (the
  server's previous `app/` kept as `app.bak-before-plan-order`).

- **Built, waiting for the user's look: the team's admin page (25 Nov), on the branch `admin-page`; merged, pushed and
  deployed the same day, when the user chose "Commit, push, deploy" (the server's previous `app/` kept as
  `app.bak-before-admin`, its `.env` as `.env.bak-before-admin`; the admin login answers there). Found on the live site
  the same hour and fixed: after a right password the page stayed on "Logging in…" (a refresh beside the move to the
  overview; now only the move, as the accounts' login does), and the admin calls took 2 to 4 s (each statement a round
  trip to Mumbai, and whole rows with their raw answers read for a status); now fewer statements, the overview's three
  groups at once, only the columns needed: overview 3.8 s → 1.0 s, projects, users and the waiting list about 1 s (the
  server's previous `app/` kept as `app.bak-before-admin-speed`).**
  After the check that every report works, the user asked for a super-admin login with a name and password of their
  own, and a dashboard of the users, the brands registered and the waiting list, approving a waiting check there and
  reading their reports. Asked, they kept their own short password (told that guessing tools try such patterns early
  and that the page shows every user's email), chose Approve as "Run now, rest automatic", and "different menu page
  for each". The name and the password are kept out of the repository, which is public: the server's `.env` holds the
  name and only the password's hash. `/[locale]/admin` (`features/admin`, `app/superadmin.py`): its own login (5 wrong
  an hour from a connection, then 20 from everyone, shut it for the hour and email the team; `python -m app.admin
  unlock`), a 12-hour signed cookie (`geo_admin`), and a menu of four pages: Overview (accounts and projects with the
  last 7 days', the day's free checks, the free checks by state, what checks cost, the newest five of each), Waiting
  list (the queue in order with Approve, which starts a check at once past the day's limit, counted among the day's
  checks and emailed when done; the checks being asked, asked again every 10 s), Projects (owner, plan, checks, the
  latest check's buyer answers naming it of all of them, the report and snapshot by their links) and Users (joined,
  last login, projects, the free check's state). Read-only but Approve. The queue now takes a waiting check in one
  statement (`queue.claim`), so the timer and Approve never both ask it. Tests: `pytest` 94 pass (7 new: the hash, the
  cookie, the lock, the counts against the report's own headline, a check taken once, Approve once with its email).
  Looked at on this computer with a local backend of its own (a test password, email off) and two stand-in checks in
  the queue (removed after): the login refusing a wrong password, the four pages in English on desktop, Approve moving
  a check to "Running now" (replayed, done in 20 s, its email not sent), the overview in Uzbek, the waiting list in
  Russian and the projects in Uzbek at 390px (the tables scroll inside their cards), Log out; no console error. Type
  check and linter clean. New variables `ADMIN_USERNAME`, `ADMIN_PASSWORD_HASH` (`ENVIRONMENT.md`): set in the
  server's `.env` on 25 Nov.

- **Built, waiting for the user's look: the queue's page moves on by itself (25 Nov), on the branch `queue-page-poll`;
  merged, pushed and deployed the same day, when the user chose "Yes, update by itself".** The user sent the queue's
  page of a visitor's check, still "in the queue, place 1" after the check was done (the page wasn't asked again).
  Now a check in the queue is looked up every 30 seconds while its page is open (`QUEUE_POLL_MS`), so the page moves
  on to the check's progress and then the project; its note says so in the three languages. Looked at on this
  computer with a stand-in check in the queue whose status was changed underneath (removed after): the page moved on
  without a reload, no console error. Type check and linter clean. No new variable.

- **Built, waiting for the user's look: 10 free checks a day, and the queue asked by the server itself (25 Nov), on the
  branch `queue-auto`; deployed on the server the same day (the previous `app/` kept as `app.bak-before-autoqueue`, the
  previous `.env` as `.env.bak-before-cap10`).** The user: "need to make daily check 10 not 2", then "some projects are
  in the waiting list". `FREE_CHECKS_A_DAY=10` on the server. Found: two visitors' checks of 24 Nov had filled the old
  limit, so a third waited from 07:29 UTC; asked, the user chose to run it (done in 578 s with its research and briefs,
  emailed) and then "Run it by itself": `python -m app.queue --auto` every 15 minutes (`deploy/geo-queue.timer`) asks
  the waiting checks the day's limit has room for, each counted among the day's checks and emailed when done, after
  a request of a few tokens shows OpenAI takes requests; while the balance is empty nothing is asked and the alert
  goes out. Tests: `pytest` 87 pass (3 new). No new variable (`FREE_CHECKS_A_DAY` is 10 on the server).

- **Built, waiting for the user's look: the Terms of use, the Privacy policy and a contact (24 Nov), on the branch
  `legal-pages`.** After "what is next" the user chose "Terms, privacy, contacts"; asked, they chose their Seenova
  login's Gmail as the public contact (`CONTACT_EMAIL`), "Seenova AI, Tashkent" with no person's or company's name, and
  email only. `/[locale]/terms` and `/[locale]/privacy` (`features/marketing/pages`, `LegalDocument`), plain words in the
  three languages (`Legal` in messages), each section saying what the product does today: the free check and the
  queue, the plans through Stripe, what the numbers mean, the report's link; what is collected, what goes to the AI
  services (never the account's email), where it is kept (Supabase in Mumbai, the server and the backups at Contabo in
  Germany, Vercel in Frankfurt, Google for email, Stripe), for how long (codes 10 minutes, sessions 30 days, addresses for
  limits 2 days, backups 7 days), the cookies. The footer's "soon" became the two pages and "Contact us" with the
  address; the login's first step says continuing accepts both (links open beside the form). Found on the way and
  fixed: the footer's logo was navy on the navy footer, invisible. Looked at on this computer: the Terms in English and
  the Privacy policy in Russian on desktop, both in Uzbek at 390px, the footer, the login in Russian and Uzbek; nothing
  wider than the screen, no console error. Type check and linter clean. Drafts in plain words, not read by a lawyer;
  open: Uzbekistan's law on personal data asks for its citizens' data to be kept in Uzbekistan, and ours is in India
  and Germany (`PLAN.md`, stage 5). No new variable.

- **Built, waiting for the user's look: nightly backups and failure alerts (24 Nov), on the branch `backups-alerts`;
  deployed on the server the same day, when the user chose "Backups + failure alerts" (the server's previous `app/`
  kept as `app.bak-before-alerts`).** Before a post to many people, the two risks were losing the data (the free
  Supabase plan keeps no copy that can be restored, and a project deleted is gone, as the user's own was that morning,
  on purpose) and not knowing when something breaks for a visitor. Backups: the timer `geo-backup` copies the
  database every night at 02:30 UTC with Postgres 17's `pg_dump` from Docker into `/opt/geo-backend/backups`, the last
  7 kept, readable by root alone (`backend/deploy/`, `backend/README.md`, "Backups", with how to restore). The first
  copy (460 KB) was restored into a throwaway Postgres on the server: 17 tables, 513 rows, the same as the live
  database. Alerts (`app/alerts.py`): an email to the team's address when a visitor's free check fails (at most one an
  hour), a project's check by its plan fails, the OpenAI balance runs out (the check goes back to the queue, and the
  email says how to run it), or the night's copy fails (each at most once a day); a test alert was sent. Tests: `pytest`
  84 pass (3 new: a failed check emails once in the hour, an empty balance emails and the check waits, an alert never
  breaks the check). No new variable (`TEAM_EMAILS` is now also where the alerts go). Not covered: a copy kept off the
  server (it guards against Supabase, not against losing this server).

- **Built, waiting for the user's look: the Answers page by language, a loader while a choice loads, every page brief
  for a new project (24 Nov), on the branch `answers-tabs`; merged, pushed and deployed the same day, when the user
  chose "Both: tabs + all briefs".** The user: "in Answers the Russian prompts and Uzbek prompts are mixed up, maybe
  just make it tab version" and "when switching from All to any ChatGPT or Gemini there must be a modal loader at least
  at the center of the page". The Answers page has the questions' languages as tabs (All languages, Oʻzbekcha,
  Русский; `?lang=`, in the place of the language chip), and under All languages each language's questions come under
  its name and count. While the page loads again for a new choice (the assistant switcher, the language and topic
  chips, any page's tabs) a loader stands in the middle of the screen saying what loads (`PendingOverlay`). Before it,
  the user's live test on the server (24 Nov, a new project from the dashboard after deleting their site's old one on
  purpose): the check asked and read 15 answers (Gemini 10, ChatGPT 5) in 4½ minutes, saved itself as the project the
  moment it ended, the research followed 1½ minutes later (10 questions, 7 compared, $0.09), 9 actions (7 pages, 2
  site fixes), 6 pages with the rivals' facts, and briefs for 5 of the 7 pages (a check writes five); Gemini's writing
  model answered "too many requests" (429) 9 times and its reading model timed out 5 times, each retried or read by
  the stand-in, nothing lost. So a new project now gets a brief for every page (`fixes.after_creation`), and
  `python -m app.admin briefs <project>` writes a project's missing ones. Tests: `pytest` 81 pass (one new); type
  check and linter clean. Looked at on this computer with a local project's answers marked as two assistants for the
  look (put back after): the tabs, the language headings and the loader in English on desktop and Uzbek at 390px. No
  new variable.

- **Built, waiting for the user's look: the picture a shared link shows (23 Nov), on the branch `share-preview`;
  merged, pushed and deployed the same day, when the user said "push, deploy everything".** Until then a link to the
  site in Telegram showed its title and description and no picture. Every page now names a 1200×630 picture in its
  language (`frontend/public/og/uz.jpg`, `ru.jpg`, `en.jpg`, about 115 KB each): the login panel's navy gradient
  with the two rounds faint, the mark and Seenova AI, ChatGPT and Gemini, the hero's headline with its last words in
  the serif italic, the free check's button with "No card needed", and seenovai.com. `frontend/scripts/share-images.mjs`
  draws them with Chrome from the landing page's own texts: run it again after changing the headline, the button or
  the assistants asked. The layout sets `metadataBase` to the public site (`SITE_URL`) and the Open Graph and X
  cards (`shared/helpers/share.ts`); each page keeps its own title and description on its card (the landing page's
  question, a report's or a snapshot's name). Looked at: the three pictures, and the tags on this computer's dev
  server (the home page in English and Uzbek, the login in Russian). Type check and linter clean. No new variable.

- **Done on the server, waiting for the user's look: the site public at its own domain (23 Nov), no code change.**
  Asked whether everything was ready, then "yes make it public now". Found: the user's own domain already served
  the site on Vercel to everyone (https://www.seenovai.com; seenovai.com sends to it), since Vercel's own login
  covers only the vercel.app addresses, and it reaches the backend through `/api/backend`. Done on the server:
  `FRONTEND_ORIGIN=https://www.seenovai.com` (its `.env` kept as `.env.bak-before-public`; no check was running;
  restarted, `/health` answers), so the queue's emails, the report's link and email, the snapshots' links and
  Stripe's return pages use it, and the backend's CORS allows it. Opened without a login: the home page in the three
  languages, the login, the first check (it sends to the login), both live projects' report and snapshot links.
  Confirmed from the three logins of 23 Nov through the site: Vercel passes the visitor's own address as
  `x-vercel-forwarded-for`, so the limits count each visitor apart (`app/limits.py`). Left: Chromium on the server
  (the PDF), a share picture (`og:image`; a link in Telegram shows the title and description), `robots.txt` and a
  sitemap, contacts. `FRONTEND_ORIGIN` changed on the server (`ENVIRONMENT.md`); no new variable.

- **Built, waiting for the user's look: each page's tour once per account, on any device (23 Nov), on the branch
  `tours-once`; merged, pushed and deployed the same day, when the user chose "Commit, push, deploy" (Vercel's build
  passed; the server's previous `app/` kept as `app.bak-before-tours`; `POST /auth/me/tours` answers 401 without a
  login).** The user: "the Touring must be showed only once, so after user has been once in the
  page it must not show anywhere even in different devices, maybe we need to save it somewhere as an object". It was
  once per browser (`localStorage`). Now the account keeps the tours it has seen (`users.seen_tours`, a column added at
  start; `GET /auth/me` returns `seenTours`; `POST /auth/me/tours`), the workspace reads them (`useTourMemory`), and a
  tour that starts by itself is marked at once; one seen in a browser before is passed to the account; the book
  button still opens any tour. Tried on this computer in two fresh browsers on one account: the first showed the
  Overview's tour and saved it, the second didn't show it. `pytest` 80 pass; type check and linter clean. No new
  variable.

- **Built, waiting for the user's look: Gemini back on (23 Nov), on the branch `gemini-back`; merged, pushed and
  deployed the same day (Vercel's build passed; the server's `.env` kept as `.env.bak-before-gemini`; `/health` lists
  `chatgpt` and `gemini`).** Asked why the Gemini
  tab was greyed out, then told what Gemini with Google Search breaks, the user chose "Turn it on now", on the same
  Google Cloud account and credits as EngProgress (the letter to Google drafted, not sent: "leave it for now").
  `ANSWER_ENGINES=chatgpt,gemini` on the server: a free check asks Gemini its 10 questions and ChatGPT 5 of them (half
  the OpenAI money of a check on ChatGPT alone), the competitor search goes to Gemini. The site's texts the pause had
  changed are back to naming both, each one only where nothing had changed it since 21 Nov (14 a language: the
  landing page's hero, steps, assistants, FAQ, plans, closing band, footer and metadata, the login panel, the
  snapshot's call to action), the plan table's assistants and answer counts (15, 200, 800, 4800), the landing
  preview's "ChatGPT · Gemini", the sample's Gemini answer, Gemini "live" in the switchers. No new variable.

- **Built, waiting for the user's look: the research and the decision page (23 Nov), on the branch `research-layer`;
  merged, pushed and deployed the same day, when the user chose "Commit, push, deploy + research my test project"
  (Vercel's build passed; the server's previous `app/` kept as `app.bak-before-research`; `app.admin research` on the
  test project: 10 questions, 8 compared, 21 facts, $0.11; 6 of its 7 page actions carry facts).** The user: "why it does not do research and proper report?". Found on the server: nothing broke; a
  free check is 10 answers on ChatGPT alone, so the spec's rules hold back most sections; the 5 confirmed competitors
  were named once while the answers named others more often (4 and 3 of 10), and the full report listed tracked brands
  only; and the win–loss research (spec §4.5) was Phase 1, never built. Asked, the user chose "Build research +
  decision page", Phase 1 parts brought forward. Built: `app/research.py`: for each question whose answers name some
  business and never the client, the page an answer cited for that business is read beside the client's site
  (the first check's reading) and the reading model (Gemini, no Google Search) says what that page states and the
  client's doesn't, with both pages' words, the client's closest page and a section to add; every quote is checked
  word for word against its page, a fact with a figure is dropped, a number in the section that isn't on the client's
  site becomes a blank "[…]", an address not read is dropped; the answer's sentence about the business is cut by code;
  every finding `automated`. Kept on the run (`runs.research`, a new column added at start), served with the report,
  run after a project is saved and after every weekly check, and by `python -m app.admin research <project>`. The
  report: section 6 "Why AI names them, not you" (each question: who AI named and what it said, their cited page and
  your closest page with their passages, what theirs states and yours doesn't, the section to add); the summary is the
  decision brief (spec §4.1: the headline count, who holds each question, who AI named in your place, why with a link
  to section 6, the top finding, the first three actions and the decision for the week); the competitors section
  lists the businesses named that aren't tracked ("unverified"); a page action lists the facts its questions' rival
  pages state and the client's site doesn't, in the panel and in its task for AI. A trial on the test project on the
  server (nothing saved): 10 lost questions in 62 s, 8 compared, $0.11 on Gemini. Tests: `pytest` 79 pass (3 new,
  stand-in pages and model), `-m page` 20 pass; type check and linter clean. Looked at on this computer with sample
  findings on the local project (removed after): the decision brief and section 6 in English on desktop, section 6 in
  Uzbek at 390px, a page action's missing facts in Russian. No new variable.

- **Built, waiting for the user's look: the user's test of 23 Nov, on the branch `feedback-23-nov`; merged, pushed and
  deployed the same day, when the user chose "Commit, push, deploy + update my test project" (Vercel's build passed;
  the server's previous `app/` kept as `app.bak-before-feedback`; `app.admin audit` on the test project: 0 actions →
  10, seven pages with five briefs, two sites to get onto, one fix, the site in one language).**
  The user tried a new project on the live site: (1) the login and the pages are slow; (2) the results after the
  check are thin, and the project should save itself and open the dashboard; (3) the result isn't what it was, the
  actions must come from research, SEO and GEO; (4) the project's pages, its menu, the opened panels and the cards
  open and close with no transition. Measured on the server: the check was real (10 ChatGPT answers, $0.62); every
  backend call takes 0.6–2 s, since the database is in Mumbai; the project had 0 actions (4 site checks, all passed;
  7 topics over 10 questions, none with the 3 answers the 21 Nov rule needs; the cited sites competitors' own), and
  its 5 confirmed competitors were named once in 10 answers while the answers named 27 others. Asked, the user chose
  the Frankfurt database (theirs to create: `NEW_DATABASE_URL` in `backend/.env.server`), "Save and open dashboard",
  "Build the full plan" and all four parts of (4). Built: the login code is answered at once and emailed after (one
  that couldn't be sent is dropped); a check that ends is saved as the account's project in the same transaction
  and its page opens the dashboard (when it can't be, it is only done, and its page saves it as before; the queue's
  email links to the dashboard); the website audit has six more checks by rule (prices in the text, a FAQ, a
  sitemap, llms.txt, the home page's title, description and H1, both of Uzbekistan's languages), each an action
  with its texts in the three languages; a page about every topic where the answers name other businesses and
  never the client (no minimum of answers; each says how many it stands on); a "get listed" action for any
  directory, media, UGC or Telegram site the answers cite and the client isn't on, a route shown only when our list
  or a review has one; briefs written right after a project is saved, with who the answers named and the pages
  they cited; the Overview names the businesses AI names more than any tracked competitor and opens the
  competitors' suggestions; every project page has a loading screen, so a click shows the next page's outline at
  once, and the page fades in; the opened action slides in and out, the assistant panel slides in, the menus open
  softer, the project cards lift. `python -m app.admin audit <project>` checks an existing project's website again
  and brings its actions in line (no assistant asked). Tests: `pytest` 76 pass (the auto-save, the login code, the
  audit's checks; the 0.4 and 0.9 tests changed to the new rules). Looked at on this computer: the redirect from a
  finished check to its project, Harakatlar on the user's own local project after the audit (4 actions → 9: 7
  pages, no prices, no FAQ) in English on desktop and Uzbek at 390px, the action panel opened and closed, a
  sidebar click showing the skeleton within 0.4 s. No new variable. The Frankfurt database: the user declined it the
  same day ("no need for this one"), so the database stays in Mumbai.

- **Built, waiting for the user's look: English as the default language, and the landing page's timing (22 Nov), on
  the branch `default-english`; merged, pushed and deployed the same day, when the user said "commit push and deploy"
  (frontend only).** The user: "can you make the default language english". `defaultLocale` is `en` (it was `uz`),
  the browser's language still not followed: `/`, `/login` and "Check for free" open in English, `/uz` and `/ru` as
  before. Then ("fix it too"): the landing page said a check takes 2–3 minutes where the first check's own screens say
  4–5; the line under the website field, the steps, the FAQ and the closing band now say about 5 (4–5, the reading
  1–2), in the three languages. Looked at on this computer: `/` and `/login` redirect to `/en`, the home page in
  English. Type check and linter clean. No new variable; a project's report language stays Uzbek by default.

- **Built, waiting for the user's look: the free checks' queue (22 Nov), on the branch `free-check-queue`; merged,
  pushed and deployed the same day, when the user said "commit push and deploy" (Vercel's build passed; the server's
  previous `app/` kept as `app.bak-before-queue`; live, `/health` answers and `python -m app.queue` says the queue is
  empty).** The user: the OpenAI balance is about $2 and can't be topped up for now, Gemini's isn't usable for the
  answers (its terms), so a post that goes viral "won't be successful"; asked, they chose "Cap at 2 a day + queue" with
  queued checks run "by hand", and to skip the paid project's Monday check. Done on the server the same day:
  `FREE_CHECKS_A_DAY=2` in its `.env` (the backend restarted, `/health` answers) and the paid project back to a trial.
  Found while planning: every website read ran a ChatGPT web search for competitors (about $0.075) before the cap,
  which counts only confirmed checks, so readings alone could empty the balance. Built: past the day's free checks a
  website read skips that search (the profile's own competitors, step 3 saying so), step 4 says the check will join
  the queue and its button reads "Join the queue", a confirmed check waits (`waiting`, one an account, 2 a day a
  connection) and its screen shows its place and the address the report goes to; `python -m app.queue` lists the
  queue with its cost and `--run N` asks the first N and emails each a link to its results in its language (refused
  while `FRONTEND_ORIGIN` is localhost); a check whose call found the OpenAI balance empty goes back to its place
  instead of failing, from the queue or from the site (`backend/README.md`). Tests: `pytest` 70 pass (5 new, stand-in
  assistants, emails kept in a list); type check and linter clean. Looked at in headless Chrome on this computer with
  throwaway accounts (removed after), the draft's and the start's answers swapped in the browser since this computer
  replays: steps 3 and 4 and the queue's screen in Uzbek on desktop, the queue's screen in Russian at 390px and in
  English on desktop, step 4 in English at 390px; nothing wider than the screen, no console error. Then, asked what a
  new user sees while waiting, the user chose "Queue on the dashboard": an account with no project and a check in the
  queue sees it on the dashboard (its place, where the report goes, a link to it) in the place of "No projects yet";
  looked at in Uzbek and English on desktop and Russian at 390px. No new variable
  (`FREE_CHECKS_A_DAY` is 2 on the server), no new table or column. Not tried: a real email (the tests keep them), a
  queued check on the server. Before a post: Vercel's login off and `FRONTEND_ORIGIN` the site's address, or nobody
  can open the site or the emails' links.

- **Built, waiting for the user's look: Vercel's Web Analytics (22 Nov), on the branch `vercel-analytics`; merged,
  pushed and deployed the same day, when the user said "commit push and deploy" (frontend only).** The user: "I need to enable the vercel analytics", with Vercel's own steps. `@vercel/analytics` 2.0.1
  (pinned) and `<Analytics />` in the root layout (`app/[locale]/layout.tsx`), so every page counts its visitors and
  views, without cookies; it sends only from the deployed site. Looked at on this computer's dev server: the landing
  page and the login load Vercel's debug script and log a page view, no error. Type check and linter clean. No
  variable; Analytics is switched on in the Vercel project's dashboard.

- **Built, waiting for the user's look: new prices (22 Nov), on the branch `free-check-login`; merged, pushed and deployed
  the same day (Vercel's build passed; the server's previous `app/` kept as `app.bak-before-prices`; no Stripe key on
  it yet, so its webhook answers 503 and plans are still switched on by hand).** The
  user: "prices change oto 34.99, 79.99 and Custom". Standard $34.99 a month ($349.90 a year), Pro $79.99 ($799.90),
  Enterprise "Custom" (uz "Individual", ru "Индивидуально"), which Managed GEO's price reads too, as it shared the "By
  agreement" label. One constant on the frontend (`PLAN_PRICES`: the landing page's cards, its plan table, "why us",
  Tarif) and Stripe's amounts (`PLANS` in `backend/app/billing.py`); Stripe was never set up, so no price exists there
  to change, and its setup now says when a price it finds differs. Docs brought to the new prices; the dated history
  keeps the old ones. Looked at in headless Chrome: the landing page's prices and Tarif's cards. `pytest` 65 pass; type
  check and linter clean. No new variable. Then the user made Standard's and Pro's monthly prices by hand in Stripe's
  dashboard ("from stripe you need price id, take it yourself"; products "Seenovai standard" and "Seenovai pro"): the
  setup takes them (`--use start:month=price_… --use business:month=price_…`), checks each against `PLANS`, gives it
  our lookup key and makes the yearly prices on the same products; waiting for `STRIPE_SECRET_KEY` in
  `backend/.env.server`. Nothing of Stripe goes to Vercel (`ENVIRONMENT.md`).

- **Built, waiting for the user's look: "Check for free" goes to the login first (22 Nov), on the branch `free-check-login`; merged,
  pushed and deployed the same day with the new prices, when the user said "commit push and deploy" (Vercel's build
  passed).** The user: "At the beginning check free need to immediately navigate to login first login then run the
  check." Every "Check for free" button on the landing page (the navbar, the phone menu, how it works, the free,
  Standard and Pro cards, the business card, the closing band) scrolled back to the hero's website field; now each
  opens the login (`/login?start=check`), and the website field opens it too, with the website carried to the first
  check's step 1 (it went through `/check` and two redirects). The login page says the free check starts right after
  login (three languages); its "Start with a free check" link, which led back to the login, is gone. After the code a
  new account starts its first check and one with projects opens its dashboard (unchanged); already logged in,
  "Check for free" opens the first check for an account without a project, the dashboard otherwise. Looked at in
  headless Chrome on this computer: each button clicked, logged out (Uzbek, Russian, English; desktop and 390px), and
  logged in with a throwaway local account with no project and an account with projects (removed after). Type check
  and linter clean. No new variable, no backend change.

- **Built, waiting for the user's look: paying with Stripe (22 Nov), on the branch `stripe-billing`; merged and pushed
  the same day, and on the server with the new prices' deploy; no Stripe key yet.** The user: "I have a stripe account … every company will have 7 days free trial"; asked, they chose
  one free report with 7 days to look (no card), the report staying after them with the tracking stopped, and the
  checks paused while a payment fails. `backend/app/billing.py`: Standard and Pro (monthly, or a year for 10 months)
  through Stripe's checkout; the plan paid for, the card, cancelling and invoices on Stripe's billing page; the webhook
  keeps each project's plan, status and "paid until" (new nullable columns on `projects`), reading the subscription
  again from Stripe on every event; the weekly timer reads it again before a check. Enterprise and Managed GEO stay
  by agreement. Tarif: "Choose" opens Stripe, the plan paid for "Manage billing", the billing card "Open billing"; the
  plan's line and the Overview's strip say the trial's days left, its end, a failed payment or an ended subscription
  (three languages). Set up by `python -m app.billing setup` in test mode first, which writes the webhook's secret
  into the server's `.env`. Tests: `pytest` 64 pass (the trial, checkout, signed webhook events, the timer's re-read),
  `-m page` 20 pass; type check and linter clean. Looked at in headless Chrome on the baseline with a placeholder key:
  Tarif in English and Russian on desktop and Uzbek at 390px, the Overview's strip in English and Uzbek at 390px. New
  variables `STRIPE_SECRET_KEY`, `STRIPE_WEBHOOK_SECRET` (`ENVIRONMENT.md`); new requirement `stripe`. Seen, not
  changed: other pages still offer Telegram (Hisobotlar's "Connect Telegram"); the plan cards' "reports in Telegram" now
  reads "Email and PDF reports" (the user's choice).

- **Built, waiting for the user's look: limits against abuse (22 Nov), on the branch `abuse-limits`; merged and pushed the
  same day, and on the server with the new prices' deploy.**
  The user asked for "limits, and stripe integration"; asked, they chose the free checks, login codes and forms, with
  the numbers proposed: per connection 2 free checks, 6 websites read, 5 login codes an hour and 20 a day, 3 request
  forms a day (one a phone a day); for everyone 20 free checks a day (`FREE_CHECKS_A_DAY`, new) and 300 login codes,
  with one email to the team when one is reached. Team accounts aren't counted. The login form says when too many
  codes were asked for (three languages); a refused check reads "No checks left for today"; a form past its limit is
  answered as sent and dropped. Not yet known: which header carries the visitor's address through Vercel (its docs
  don't say for an outside server); the login-code route logs them until the user's own login through the site shows
  it, before Vercel's login is turned off (answered on 23 Nov: Vercel passes `x-vercel-forwarded-for`). Tests: `pytest` 60 pass, `-m page` 20 pass; type check and linter clean.
  New table `limit_hits` (locked like the others), new variable `FREE_CHECKS_A_DAY` (default 20). Decided at the same
  time, for Stripe (the user has an account): a 7-day trial with one free report and no card; the weekly checks start
  only with a subscription (Standard or Pro through Stripe, Enterprise by agreement); after the 7 days the report
  stays and the tracking stops.

- **Built, waiting for the user's look: Free Snapshots for a list of prospects (22 Nov), on the branch
  `prospect-snapshots`; merged and pushed the same day, and on the server with the new prices' deploy.** After "what is next" the user chose "Prospect snapshot command" for the
  demand test, and, asked, "Straight away": no review of the draft, as spec §8 sets for the snapshot. `python -m
  app.prospects <websites.txt>` (on the server) makes for each website the free first check without its screens,
  saves it as a trial project on the team's account, and prints and writes to a CSV each snapshot's link, the
  digest, the cost, the questions and the competitors; a website that has a project is skipped; `--dry-run` prints
  the cost and asks nobody (`backend/README.md`). About $0.6 and five minutes a site on ChatGPT alone. The links are
  usable once Vercel's login is off and `FRONTEND_ORIGIN` is the site's address. Tests: `pytest` 56 pass (a list of
  two made by stand-in assistants, then skipped on a second run), `-m page` 20 pass. No new variable, no new table,
  no paid request.

- **Tried, waiting for the user's look: the first real First Audit check, 3 runs (22 Nov), on the paid project on the
  server; no code change.** After "what is next" the user chose "Real First Audit, ~$2": `python -m app.weekly
  --project <id> --runs 3` asked ChatGPT alone (Gemini paused) its 10 questions 3 times: 30 of 30 answers, each run in
  its own slot, every call told Tashkent as ChatGPT's `user_location` (0.7's first real check), all 30 with a web
  search; 6 of 6 brand questions; $1.42 (the estimate said $2.47, at the last check's price an answer with Gemini),
  306 seconds. On it: the client 1 of 30; a top finding where competitors are named in all 3 runs and the client in
  none; the topics ranked (3 runs give them enough answers). Found: Gemini's writing model refused 5 calls with 429
  (Google's rate limit on the IELTS project's Google Cloud project), the fallback read them; the AI's typing of new
  sites timed out on Gemini and OpenAI's model answered in its place, typing 8 and leaving 5 "unclassified" with its
  reasons (spec §8: the founder types those for a First Audit; each row names `READ_MODEL`, not the model that
  answered); the digest's "biggest change" took one answer either way ("1/30, was 1/10") for a change, as nothing
  said what is material (fixed on the branch `digest-material`, 22 Nov, the user's "Fix both": a change counts at 2
  answers and 10 points; the retry the user also chose was not built, as the typing had not given up); the next 1-run check will say "asked another
  way" against it (the settings include the runs); the report wasn't emailed (no address in Hisobotlar). The
  founder's review, as the user chose: the 5 sites typed by hand (four competitors' sites, one reference), and the
  competitors swapped (BandUp, IELTSbiz and IELTS-CBT, named in none of the 30 answers, out; Axiom, IELTS Ready and
  Sinav Multilevel, 6 of 30 each, in, with their sites where the answers cited them), so the three lead tied at 6/30.
  Left to the user: up to 3 actions (one is generated, a page on a topic), the top question's page against the
  leaders' (no tool), the 7 statements not on the website, and the time the review takes (spec §8: 3 hours at most).

- **Built, waiting for the user's look: the Phase 0 close-out (21 Nov), on the branch `phase0-closeout`; merged, pushed
  and deployed the same day, when the user chose "Commit, push, deploy" (Vercel's build passed; the switch went to
  the server first, before the paid project's Monday check, then `digest.py`; the server's previous `app/` is kept
  as `app.bak-before-closeout`; live, `/health` lists ChatGPT alone and both projects' digests answer, the paid
  project's saying its first check was asked another way).** After the review of Phase 0 the user asked "what is next";
  of the plan they chose the close-out of the three gaps the review found before the demand test, then "Pause it in
  new checks" for Gemini and "Yes, build it" for the evidence cards. (1) Google's terms for Gemini with Google Search
  (Service Specific Terms 20(k); spec §9.3 question 2) allow its answers to be shown only to the person who asked
  and forbid storing, analysing or reselling them: `ANSWER_ENGINES` (new, default `chatgpt,gemini`) is `chatgpt` on
  the server since 21 Nov (deployed alone before the paid project's Monday check; `/health` lists `["chatgpt"]`; the
  previous `app/` kept as `app.bak-before-closeout`); with ChatGPT alone the free check asks it all 10 questions and
  both brand questions, and the competitor search goes to it; Gemini still reads and writes, without Google Search.
  The first check's screens show the assistants `/health` lists; the landing page (hero's pill now "questions asked
  from your customer's city", the sentence, the assistants with Gemini "soon", the steps, the FAQ, the closing
  band, the footer, the plans and their answer counts, the sample brand answers), the login panel, the plan pages
  and the snapshot's call to action name ChatGPT alone. (2) Every evidence card names its channel ("web search on",
  "Google Search on") and its place in the scope card's words, and the answers' CSV has both as columns. (3) The
  digest's biggest change is counted over the questions asked on the same assistant in both checks, and its
  visibility line says when the check before was asked another way. (4) The links prospects open wait for the user
  to turn off Vercel's login, then `FRONTEND_ORIGIN` on the server. Tests: `pytest` 55 pass (the switch, a first
  check on ChatGPT alone, the digest on hand-made checks), `-m page` 20 pass (every evidence card's channel and
  place); the type check and the linter are clean. Looked at in headless Chrome on the baseline: evidence cards in
  English and Russian on desktop and Uzbek at 390px, the landing's top and assistants in English on desktop and
  Uzbek at 390px; nothing wider than the screen, no console error. New variable `ANSWER_ENGINES` (`ENVIRONMENT.md`).
  No new table, no paid request.

- **Built, waiting for the user's look: Phase 0 item 0.9 of the report spec, the template clean-up (21 Nov), on the
  branch `phase0-template`; merged, pushed and deployed the same day, when the user chose "Ship 0.9": the last item
  of Phase 0 (Vercel's build passed; the server's previous `app/` is kept as `app.bak-before-template`; live, the
  paid project's 6 topics are ranked, 4 with enough answers, and its page action still qualifies; the baseline's 10
  are not).** The user: "Ship 0.8, then plan 0.9"; after
  the plan they chose, when asked, the same rule for page actions as for topics. Spec §6.3's topic ranking
  (`metrics.topic_ranking`): a topic gets a standing only with 3 answers, and the topics are counted and ordered worst
  first only when 3 of them qualify, else a line says why (the baseline: 10 topics of 1 or 2 answers, unranked, and
  its "never named in a topic" risk from one answer gone, defect 11); a page about a topic only for a topic of 3
  answers with competitors named and the client never (the baseline's stored one no longer shows). Explicit empty
  states: Sources says "No data: no answer in this check cited a site." in the place of an empty table, and drops the
  sites to get onto (defect 13's other half). The test reader learned the parts React streams inside tables (a row
  of the competitors' table read empty without them). Tests: `pytest` 53 pass, `-m page` 19 pass with two new ones (a
  made-up check with nothing to show says why in each place, and the printed PDF numbers its sections 1 to 14 without
  a gap); no expected failure left; the type check and the linter are clean. Looked at in headless Chrome: Topics and
  the risks register on the baseline in English on desktop and Uzbek at 390px, the empty check's competitors, Sources
  and Topics. New on this computer only: `pypdf` (`requirements-dev.txt`). No new variable, no new table, no paid request.

- **Built, waiting for the user's look: Phase 0 item 0.8 of the report spec, the Free Snapshot and the Telegram
  digest (21 Nov), on the branch `phase0-snapshot`; merged, pushed and deployed the same day, when the user chose
  "Ship 0.8, then plan 0.9" (Vercel's build passed; the server's previous `app/` is kept as `app.bak-before-snapshot`;
  `demo_requests.about` added at start; both live projects' digests and snapshots answer).** The user: "Ship 0.7, then plan 0.8"; after the
  plan they chose, when asked, a request button with no price, today's free check as it is asked, and the digest in
  Hisobotlar, on the snapshot and in the report's email. The snapshot, `/<lang>/snapshot/<first check's id>` (no
  login): what was asked ("10 buyer questions · ChatGPT 5 + Gemini 10 · 1 run") and the single-run note, who holds
  each question (`metrics.shelf`: on the baseline competitors 1, nobody 9), who appeared (`metrics.providers`: every
  tracked brand with its count, then the most named others, "unverified"), the top finding, the First Audit's parts
  locked, and "Ask for the First Audit" (a name and phone, emailed to the team as a demo request with `about`, a new
  nullable column). One A4 page in print. The digest (`app/digest.py`): six lines in the client's language, every
  number from the data object, the check before for the change, the plan's first open action with its owner; in
  Hisobotlar with Copy, under the snapshot, and opening the report's email. Found and fixed on the way: `main.py`
  already had a function called `digest` (a hash), which hid the new module. Tests: `pytest` 51 pass, `-m page` 17
  pass: no expected failure is left. Looked at in headless Chrome on the baseline: the snapshot in English and
  Russian on desktop, in Uzbek at 390px and printed (one page), Hisobotlar in Uzbek on desktop and Russian at 390px;
  nothing wider than the screen, no console error. No new variable; one new column, no paid request.

- **Built, waiting for the user's look: Phase 0 item 0.7 of the report spec, the customer's location on every
  assistant call (21 Nov), on the branch `phase0-location`; merged, pushed and deployed the same day, when the user
  chose "Ship 0.7, then plan 0.8" (the server's previous `app/` is kept as `app.bak-before-location`; the paid
  project's next weekly check is the first asked this way).** The user: "Ship 0.6, then plan 0.7";
  after the plan they chose, when asked, the market's main city for a project without one, and one test call to
  Gemini. `app/places.py`: every call is told a city (the project's, else Tashkent, Almaty or Bishkek) and the
  time zone; ChatGPT as its `user_location`, Gemini on Vertex as its grounding's latitude and longitude besides the
  sentence it had. The test call, from a copy on the server away from the live service: accepted, 12 cited pages,
  searches about Tashkent, $0.035. The slot log records how each call was located (`lat_lng` for Gemini now); a
  check made before keeps what it was told. Tests: `pytest` 46 pass and 1 expected failure (0.8); `-m page` 16
  pass and 1 expected failure (0.8). Not looked at in a browser: no check has been made with it yet, and the scope
  card's wording for it is the one ChatGPT's location already used ("asked as from Tashkent, Uzbekistan"). No new
  variable, no new table; one paid request ($0.035).

- **Built, waiting for the user's look: Phase 0 item 0.6 of the report spec, several runs of each question
  (21 Nov), on the branch `phase0-runs`; merged, pushed and deployed the same day, when the user chose "Ship 0.6,
  then plan 0.7" (Vercel redeploys on the push; the server's previous `app/` is kept as `app.bak-before-runs`; the
  daily timer still runs one run a question).** The user: "Ship 0.5, then plan 0.6"; after the plan they
  chose, when asked, three runs for the First Audit only, by hand, and on paper the key questions in full when a
  check has several runs. `python -m app.weekly --project <id> --runs 3` asks each question 3 times on each
  assistant (1 to 5), after printing the planned answers and their likely cost at the last check's price an answer;
  each run is planned and closed in its own slot, and the report counts over every run (the scope card's "× 3 runs",
  the headline, coverage from one run, the top finding's answers across runs, "run 2 of 3" on each answer). Weekly
  checks stay at `RUN_SAMPLES` (1). Tests: `pytest` 42 pass and 1 expected failure (0.8), with a 3-run check made by
  stand-in assistants (12 slots, every count over them); `-m page` 16 pass and 1 expected failure (0.8); the type
  check and the linter are clean. Looked at in headless Chrome on the baseline copied as three runs in the look's own
  database: the scope card, the summary with its top finding of 6 answers, the evidence section in Uzbek at 390px and
  as print (the competitors' question in full for every run, the others by their beginning); the PDF stays at 26
  pages with 45 answers. Not done: a real 3-run check (about $5 on the paid project, the user's choice). No new
  variable (`RUN_SAMPLES` now says how runs are asked for a First Audit), no new table, no paid request.

- **Built, waiting for the user's look: Phase 0 item 0.5 of the report spec, evidence for every finding and the
  answers as a CSV (21 Nov), on the branch `phase0-evidence`; merged, pushed and deployed the same day, when the
  user chose "Ship 0.5, then plan 0.6" (Vercel's build passed; the server's previous `app/` is kept as
  `app.bak-before-evidence`; both live projects' reports open with a top finding of 2 answers where competitors
  appear and the client doesn't).** The user: "Ship 0.4, then plan 0.5";
  after the plan they chose, when asked, every answer in full in the PDF too. `metrics.top_finding` picks the
  report's top finding (spec §4.1, §4.14): the buyer question where tracked competitors are named in the most
  answers and the client in none (else beside it, else the client alone, else the open shelf). On the baseline:
  one Russian question with 2 answers, the two tied rivals named, the client absent. Every
  buyer answer is numbered (A1…); the summary's top finding shows each answer's passage and opens the whole answers;
  each entry of the risks register names its answers as links; a new section 14, "Evidence", has every answer in
  full, word for word, with its cited pages and the assistant, model, date and web search, and "Answers as CSV".
  Paper: the answers print in a smaller type and two columns; the PDF of the baseline is 26 pages (17 after 0.2;
  41 with the answers in the screen's type, more than the 5 extra pages first estimated). The test harness learned
  two things (`backend/tests/README.md`): it places the parts React streams late, as a browser does, and its
  percentage check leaves out quoted answers. Tests: `pytest` 40 pass and 1 expected failure (0.8); `-m page` 16
  pass and 1 expected failure (0.8); the report's own 49 percentages stand beside their count (3 more are inside
  quoted answers); the type check and the linter are clean. Looked at in headless Chrome on the baseline: the
  summary in English and Russian on desktop, opened and closed, and as print; the risks register; the evidence
  section in English on desktop and as print, in Uzbek and Russian at 390px; two printed PDF pages; nothing wider
  than the screen, no console error. No new variable, no new table, no paid request.

- **Built, waiting for the user's look: Phase 0 item 0.4 of the report spec, a type for every cited site and
  the actions a type allows (21 Nov), on the branch `phase0-domain-types`; merged, pushed and deployed the same day,
  when the user chose "Ship 0.4, then plan 0.5" (Vercel redeploys on the push; the server's previous `app/` is kept
  as `app.bak-before-domains`).** The user: "commit, push,
  then plan 0.4"; after the plan they chose, when asked, the AI's typing in every new check plus once now on the two
  live projects, and routes only from our checked list or their review. `app/domains.py` (a new table
  `domain_types`) gives each cited site the spec's type (§4.6), its control, the route onto it and who typed it:
  the project's own sites, a review by hand (`python -m app.admin domain`), the seed list (spec §9's sites, the
  platforms' help pages, social networks, Telegram, search engines; every route opened and its page read: 2GIS's
  forms for Uzbekistan and Kazakhstan, Golden Pages, Uzum, Kaspi, lalafo, Google's business profile, two editors'
  contacts), the AI's answer (`automated`, once a site and project at the end of a live check, never a route),
  else `unclassified`. Actions follow §7: "get listed" only on a directory, media, UGC or Telegram site with a
  route, a competitor beside it and the client not there; an untouched one that no longer qualifies stops showing
  at once. The report's Sources: the sites by type, "Sites you can get onto" with each route, every cited site
  with its type, control and the competitors beside it; the risks register's listings read the targets at their
  action's impact (defect 4's other half); the method and the glossary explain the types; the other pages keep six
  kinds worked out from the types, so support.google.com is no longer a directory anywhere. On the baseline
  without the AI: the two help pages are platform docs, the two tracked rivals' sites competitors' sites, 22
  unclassified, no site to get onto, and its support.google.com action gone. Found on the way and fixed: on a
  phone the sources table's last column ran off its card (it did in 0.3 too); its columns are fixed now. Tests:
  `pytest` 37 pass and 1 expected failure (0.8); `-m page` 15 pass and 2 expected failures (0.5, 0.8); all 49
  percentages on the baseline report stand beside their count; the type check and the linter are clean. Looked at
  in headless Chrome on the baseline (with one site typed by hand and one by a stand-in AI, in the look's own
  database): the Sources in English on desktop and as print, Russian on desktop and phone, Uzbek on phone, and
  Hisobotlar's copy in Uzbek on desktop and phone; nothing wider than the screen, no console error. Deployed: the
  server made `domain_types` at start, locked like the others; then the AI typed the two live projects' latest
  checks once, as approved ($0.018 in all, more than the "under a cent" first said: $0.0135 for the paid project's
  48 unknown sites, $0.0046 for the baseline's 22). The paid project: 45 competitors' sites (its category's other
  preparation platforms and the test administrators' portals), 2 media, 3 reference, 2 platform docs, 1 social, 1
  unclassified, its own site; the baseline: 24 competitors' sites and 2 platform docs. Neither has a site to get
  onto (the AI's media sites have no checked route). No new variable; one new table.

- **Finished, confirmed by the user on 21 Nov: Phase 0 item 0.3 of the report spec, every percentage beside its
  count (21 Nov); merged, pushed and deployed with step 1, 0.1 and 0.2 (the branch `phase0-wave-object`) the same
  day, when the user chose "commit, push" and then to deploy the backend with it, since a push to `main` redeploys
  the site on Vercel (its build passed; the server's previous `app/` is kept as `app.bak-before-phase0`).** The user: "start 0.3";
  after the plan they chose, when asked, to move the sections it touches to the data object. One rounding rule,
  `metrics.share` (a whole percent, half up), mirrored by the frontend's `shareOf`; every percentage in the report
  goes through `Share` ("2/7 · 29%", with its count marked). The data object now carries each cited site's kind
  (`domains`, today's typing until 0.4), and the metrics count each assistant, each topic and question language
  (the competitors named most with ties), each cited site (once an answer, over the answers that cite any site,
  spec §6.3: the most cited site is 2 of 7, it read 13% of all 15) with the sites split in sites (24 of 26 don't list the
  client, 92%: it read "24 sites · 91%", a share of citations beside a count of sites, defect 7), and the
  brand-question check's verdicts. Each AI assistant, Topics, Sources and the risks register read them (the register
  speaks in counts, never a percentage); a done action's "what it changed" shows its counts (`proof.counts`).
  Accuracy's part B is the brand facts block, labelled as a separate check not counted among the buyers' answers,
  with verified 10, contradicted 0, unverified 8 (defect 8); "outdated" is said not to be checked yet. Defect 10
  went with 0.2. Tests: `pytest` 31 pass and 1 expected failure (0.8); `-m page` 14 pass and 3 expected failures
  (0.4, 0.5, 0.8); every one of the baseline report's 30 percentages stands beside its count; the type check and
  the linter are clean. Looked at in headless Chrome on the baseline: the changed sections in English on desktop
  and as print, in Russian on desktop and in Uzbek at 390px (nothing wider than the screen, no console error).
  Seen and left: a topic counts as lost when a competitor is in half its answers, so a topic of 2 answers with one
  rival mention is a high risk from one answer; the topic rules are 0.9's. Not changed: the visibility chart over checks (from a second
  check; Phase 1's change log), the app pages outside the report. No new variable, no new table.

- **Finished, confirmed by the user on 21 Nov: Phase 0 item 0.2 of the report spec, counts in the place of the
  0–100 score (21 Nov); merged, pushed and deployed with step 1, 0.1 and 0.3 (`phase0-wave-object`).** The user: "start 0.2";
  after the plan they chose, when asked, counts with no status for the five areas, and the client's citation rate
  over the answers that cite a site (spec §6.3). `app/metrics.py` adds `visibility` (the headline: 0 of 15 buyer
  answers on the baseline, "small sample" under 20, 0 of 10 questions, 0 of 7 answers citing a site) and `brands`
  (every tracked brand's count; ties share a rank, so the two rivals named once are "tied 1st" and nobody leads; tone
  per mention, a word only from 3 mentions, N/A at none; a place only from a numbered list, so both rivals, named in
  a bulleted list of 30, have none; share of voice only from 10 mentions, 2 on the baseline). The score is gone
  from the report's API (`conditionHistory`), the report (the gauge, the area bars and statuses, the section tags,
  the contents' dots), Hisobotlar ("Why 40?", the register's score and marks), the project cards, the landing page's
  sample report and the email. The summary is now `HeadlineSummary` (the count beside the five areas by their
  counts), the key figures and the competitors' table read the metrics, tone is never a number, the risks follow
  the tie and tone rules, the method states the thresholds, the definitions were rewritten without the score.
  The report's `history` carries each check's answers and those naming the client (the register, the cards).
  Tests: `pytest` 25 pass and 2 expected failures (0.3, 0.8); `-m page` 12 pass and 5 expected failures (0.3, 0.4,
  0.5, 0.8); 0.3's "every brand with its count" and 0.9's glossary test now pass too and lost their marks; the type
  check and the linter are clean. Looked at in headless Chrome on the baseline: the report in the three languages on
  desktop and at 390px (nothing wider than the screen), the PDF's first two pages (17 pages; the summary opens page
  2 whole), Hisobotlar and a report's page in Uzbek on desktop and phone, the dashboard's card, the landing page's
  sample report; no console error. Found and fixed: Chrome has no Uzbek list rules, so names joined in the browser
  read "и" and broke hydration; names are joined with our own "va", "и", "and". Found, not fixed: the landing
  page's top bar in Russian is 429px wide on a 390px phone (before this work). Not changed: the Overview and the
  other pages keep share of voice, tone out of 100 and place until they move to the object; "what changed" from a
  second check (the change log, Phase 1); the topic ranking rule (0.9); the platform-docs action (0.4). No new
  variable, no new table.

- **Finished, confirmed by the user on 21 Nov: Phase 0 item 0.1 of the report spec, the slot log, the data object
  and the scope card (21 Nov); merged, pushed and deployed with step 1, 0.2 and 0.3 (`phase0-wave-object`).** Built in a session
  that ran out before writing it up; looked at and recorded the same day, when the user chose "Finish 0.1". The
  slot log (`app/slots.py`, a new table `slots`) writes every call a check plans to an assistant before anything
  is asked and closes it as completed, failed or excluded with why; a check made before the log has its slots
  rebuilt when read (`reconstructed`), so the baseline shows 20 slots, 15 completed and 5 excluded with no write
  to the live database. The data object (`app/wave.py`) and its metrics (`app/metrics.py`) are served by
  `GET /projects/{id}/waves/{runId}` (`backend/README.md`, "The slot log and the data object"). Under the
  report's title the scope card (`scope-card.tsx`, spec §4.0) takes the place of the four-fact table: the check,
  each assistant with its model, its surface, the place it was told and how many answers searched the web, what
  isn't checked yet, the questions, the answers planned against completed, excluded and failed with why, the
  answers by language, the brand questions apart, the brands; the method section reads the same numbers. It
  names each model, as spec §4.0 asks (point 14 of 17 Nov had taken model names out of the report). Tests:
  `pytest` 17 pass and 2 expected failures (0.3, 0.8); `-m page` 6 pass and 11 expected failures (0.2–0.9);
  the type check and the linter are clean. Looked at in headless Chrome on the baseline (the tests' own servers
  and database): the shared report in Uzbek, Russian and English on desktop and at a true 390px (nothing wider
  than the screen), the PDF's first page (16 pages), the method section, and Hisobotlar's copy in Uzbek on
  desktop and at 390px. The rest of the report still has the 0–100 score and the 50s: item 0.2. Deployed on
  21 Nov: the server made the `slots` table at start, locked on Supabase like the others (row level security on,
  no rights for `anon` and `authenticated`), and both live projects' checks read as rebuilt slots (the paid
  project's weekly check 20 of 20 completed, the baseline 15 completed and 5 excluded). No new variable.

- **Built, waiting for the user's look: Phase 0 step 1 of the report spec, the test harness (21 Nov); merged,
  pushed and deployed with items 0.1–0.3 (`phase0-wave-object`; the branch `phase0-harness` holds no commit of its own).** The user: "start step 1", after the plan for spec §2's Phase 0 (ten
  steps, this one without a product change). `backend/tests/` (`backend/tests/README.md`): the baseline client's
  first check exported read-only from the server into `backend/tests/fixtures/` (ignored by git, as are the spec
  and its go-to-market companion: they name a client), loaded into a fresh SQLite database with every key
  blanked, so no test reaches the server, an assistant or an inbox. `.venv/bin/python -m pytest` checks the data
  and the backend (12 pass: the fixture is the panel of spec §3.3, and today's code still shows what the audit
  found; 3 of §11.1 are expected to fail); `-m page` starts a backend and a frontend dev server of its own on the
  fixture and reads the English report (1 passes: the page shows the audited defects; 13 of §11.1 are expected
  to fail; 2 pass and stay as guards, since today's page numbers its sections without gaps and has no empty
  heading, so the audit's defect 13 doesn't come from it). Each expected failure names the Phase 0 item that
  makes it pass. Found on the way: the audit's failed ChatGPT slots were never planned (the free check asks
  ChatGPT half the questions), most of the baseline's Gemini answers ran no web search, and a project without a
  city was asked from its country alone. New: pytest (`backend/requirements-dev.txt`, this computer only). No new
  variable.

- **Built, waiting for the user's look: Savollar made simple (18 Nov), on the branch `savollar-simple`; merged,
  pushed and deployed on 19 Nov with `full-screens`, when the user said "commit, push and deploy" (Vercel's
  build passed).** The user, with a screenshot of the page on a real project: "is somehow messy and UI design is not
  structurally correct". What was wrong: three rows of tools and a notice before the first question, a topics
  column for seven topics of one or two questions, and a table of fourteen columns that scrolled sideways, mostly
  dashes and "0%", the businesses named as initials ("B", "I") and the leader cut ("British Coun…"), "Archive
  all" always at the foot. Asked with two pictures, the user chose "simple, like Harakatlar". Now: one row of tabs
  and buttons (the rare ones in a ⋯), one row of tools with the topic as a filter, one sentence on where the
  client stands, and four columns (the question with its language, topic, wrong facts and tags under it; "Sizni
  tilga oldi" as "0 / 1"; "Kimni tilga oldi" with the names written out; a ⋯ for edit, tags, fact-checking and
  archive); the rest is on the question's page and in the CSV; the footer only with rows picked
  (`frontend/CLAUDE.md`, prompts). The page's tour follows the new order. The topics column
  (`topics-column.tsx`) and its cookie are removed. Looked at in a browser on this computer in Uzbek on desktop
  and phone width and in Russian on desktop, with both menus opened. Not tried: the Suggested and Archive tabs on
  a project that has some, adding a tag from the ⋯, English. No new variable.

- **Built, waiting for the user's look: full-height screens for the first check and the login, and the
  dashboard's buttons filled (18 Nov), on the branch `full-screens`; merged, pushed and deployed on 19 Nov, when the
  user said "commit, push and deploy" (Vercel's build passed).** The user: "The page must
  be made full page not scrolling" (the setup's step 2 and a check's page, `?run=`), "login all of them must be
  done full page so buttons must be always visible", and "Inside of Dashboard the buttons must be background
  colored, green chosen or black … cancel buttons must be appropriately colored background". Asked, they chose
  black, in the dashboard only. Now every screen of the first check and the login is exactly the window's
  height, with its buttons in a bar at the foot that never leaves the view and only the content scrolling;
  the statistics' two save buttons became one in that bar. In the workspace the main buttons are black and
  Cancel, Back, Decline and the other secondary ones a filled warm gray, its windows included; the public pages,
  the login and the first check keep navy (`frontend/CLAUDE.md`, "Our look", "Buttons"). Looked at in a browser
  in Uzbek on this computer: the login on desktop, a 620px-high window and a phone; the first step and the
  statistics on desktop and phone; Harakatlar and Savollar. Not looked at: the live results (no check running),
  a setup step past the first, Russian and English. No new variable.

- **Built, waiting for the user's look: the landing page's indicator and the sentence with chips (18 Nov), on
  the branch `hero-indicator`; merged, pushed and deployed the same day, when the user said "commit, push and
  deploy" (Vercel's build passed), after the docs brought up to date (`docs-current`).** The user, with two other products' heroes and an indicator as
  the pictures: "Put the Indicator for the top of main text", "Sub text make as in the screenshot, but
  appropriately of our, but not many text, and style make the same". Over the headline, in the place of the
  small mono label, a pill: a dark badge "Jonli" (ru "Новое", en "New") with the live green dot (it rings four
  times and rests), a sparkle, "Gemini kuzatuvi qoʻshildi" and an arrow; it opens the assistants' section. The
  picture's text, Google AI Overviews tracking added, would be untrue: Google's AI answers are "tez orada". The
  sentence is now one short line with three chips (our own icon and the app's name: Tilga olinish, Oʻrni,
  Manbalar), in the three languages (`frontend/CLAUDE.md`, "Our look"). Looked at in a browser in Uzbek and
  Russian on desktop and in Uzbek and English at 390px. Then ("main text make it less"): the headline is
  smaller, 64px on a wide screen (was 84), 48 from `sm` (was 60), 32 on a phone (was 36). No new variable.

- **Built, waiting for the user's look: a real PDF download for reports (18 Nov), on the branch `report-pdf`;
  merged, pushed and deployed the same day, when the user said "push deploy everything in main branch" (Vercel's
  build passed; the server's previous `app/` is kept as `app.bak-before-pdf`; its `/health` says `"pdf": false`
  until Chromium is installed).** The user: "pdf download is not working, there are no pdf download button". Every PDF button
  opened the browser's print dialog, which phones and Telegram's browser often can't use. Now "PDF yuklab olish"
  on the shared report, Hisobotlar's latest report, a report's page and each row of the register downloads a PDF
  file the backend makes (Chrome prints the report page; by the report's link; kept until the project changes),
  and falls back to the print dialog wherever the backend can't (`/health` `pdf`). Tried on this computer: the
  file downloads (8 A4 pages, 6.5 s the first time), the fallback shows when the server can't. **On the live site
  it can't work yet**: the server has no Chrome, its `FRONTEND_ORIGIN` is `localhost`, and every Vercel address
  of the site asks for a Vercel login, so the server can't open the report page (nor can a client who gets a
  report's link). Asked, the user chose: turn off Vercel's login (theirs to do in Vercel), and not yet to
  Chromium on the server; until it is installed the buttons open the print dialog. No new variable.
- **Built, waiting for the user's look: the report without the reader's signature (18 Nov), on the branch
  `report-pdf` (it was `report-no-signature`); merged, pushed and deployed with the PDF download.** The user: "from report need to remove the signature for bosses
  part". The sign-off keeps who prepared the report and when; the lines for the reader to sign (signature,
  name and date) are gone, in the shared report, a report's page in Hisobotlar and the PDF alike.

- **Built, waiting for the user's look: Notoʻgʻri faktlar rebuilt (18 Nov), on the branch `wrong-facts-rebuild`;
  merged, pushed and deployed the same day, when the user said "commit, push and deploy" (Vercel's build passed).** After "what is next" the user chose it of four (their list of 17 Nov: "wrong facts … must be
  analyzed carefully"). Analyzed on the live paid project: its latest check held about 70 statements from the
  brand answers (about 49 matching the website, 20 not on it, 1 against it), and the page showed the one wrong
  fact as a table under three numbers, and "not checked yet" for any project without typed facts though its
  brand answers had been checked against the website. Now: a summary (one sentence, the three as a bar, how
  each assistant knows the business, what it was checked against), the wrong ones as cards with the truth, the
  assistant, the question and "How to fix" opening their action, then what AI says that the site doesn't, by
  topic, and what it gets right, folded (`frontend/CLAUDE.md`, wrong-facts). Looked at in a browser in Uzbek on
  desktop and phone width with made-up brand answers on the local sample project, removed after. Not tried:
  Russian and English, the live project's own data in the page. No new variable.

- **Built, waiting for the user's look: the logo as two rounds (18 Nov), on the branch `logo-rounds`; merged,
  pushed and deployed the same day, when the user said "commit, push and deploy" (Vercel's build passed; the
  server's previous `app/` is kept as `app.bak-before-rounds`).** The user: "I don't like the brand logo, eye, I need the same as in the screenshot but rounds
  instead", with Peec's mark (two stacked bars and "Peec AI") as the picture. The mark is now two solid rounds,
  a small one rising above and to the right of a large one, flat, in the text's color; the name beside it in
  one color, semibold (it had "AI" in blue). Our own shape and colors: the project's rule is never to copy
  Peec's logo. The favicon, `icon.svg` and the phone's icon are the rounds in white on the navy tile; the
  login panel draws them huge and faint; the emails' header writes the name in one color. No new variable.

- **Built, waiting for the user's look: Harakatlar made simple (17 Nov), on the branch `actions-simpler`;
  merged, pushed and deployed the same day, when the user said "commit, push and deploy" (Vercel's build passed).** After "what is next" the user chose Harakatlar of four ("logic is good, but UI is not very
  understandable"). Same logic, a plainer screen: the statuses as tabs with their counts, how far the plan has
  come, the three most effective actions to do first as cards with the evidence behind each and Start, then
  the rest as a flat list narrowed by goal; every row carries its one next step (start, done, reopen, restore)
  and a done one what it changed; the opened action is as before, without the line that said "ChatGPT" (an
  action serves every assistant). Gone: the status, filter and grouping menus, the goal tiles, the tree and the
  boxes to pick rows. Looked at in a browser in Uzbek on desktop and phone width on this computer, Start tried
  (the toast, the tab, the action opened beside the list). Not tried: Russian and English. Also that day, asked:
  the paid project's six brand questions on the server rewritten in the one-question style (the trial project
  on the server keeps the old ones). Then, the user: "make a prompt for the user that can be collapsed or copied and
  put into their Claude or coding AI … or the post can be just recommended": every opened action has "AI bilan
  bajaring", the task for the owner's own AI written for its kind of work (a site fix for a coding AI or a
  developer, a page, a correction, a listing's profile, letter or post), with the business's facts and its
  customers' questions, folded with Copy; the top "Copy for AI" copies the same. Written by the frontend from
  the data, no paid request; the post itself is written by the owner's AI, not by us. Looked at in a browser in
  Uzbek for a post and a page. No new variable.

- **Built, waiting for the user's look: the name Seenova AI and its logo (17 Nov), on the branch
  `feedback-17-nov`; merged, pushed and deployed the same day, when the user said "commit, push and deploy".** The user: "change the logo, Seenova AI the branding, and make the logo
  appropriately". Every text that named the product says Seenova AI in the three languages (titles, the
  report's letterhead and sign-off, the assistant panel, support, the footer, the emails' sender, subjects and
  headers); "GEO" stays as the practice's name ("What is GEO?", "Managed GEO"). The mark is an eye whose pupil
  is a gold star (`frontend/CLAUDE.md`, "Our look"), in the app's header, sidebar, login, first check, report
  and pilot report, and as the favicon (Next's default one until now), `icon.svg` and the phone's home-screen
  icon. The login panel became the brand's navy with the eye drawn faint behind it, and its claims were made
  true (ChatGPT and Gemini, a report after every check by email; it said ChatGPT alone, three answers a
  question and reports in Telegram). Two other directions were drawn for the user to compare (the answer's
  lines with a star; a star rising over an arc). No new variable: emails come from "Seenova AI <SMTP_USER>".

- **Built, waiting for the user's look: the first part of the user's list of 17 Nov (sixteen points), on the
  branch `feedback-17-nov`; merged, pushed and deployed the same day, when the user said "commit, push and
  deploy" (a production build passed first; the server's previous `app/` is kept as `app.bak-before-speed`;
  measured on the live service after: the report 2.06 s the first time, then 0.13 s; the actions and the
  session check 0.13 s).** Done from the list: (6) the login page no longer stands empty
  for seconds: with a session cookie `proxy.ts` sends `/login` straight on, an ended session comes back as
  `/login?expired=1` with a line saying so, and without a cookie the backend isn't asked; (8) speed: measured
  on the server, one database statement costs 0.12 s (Supabase is in Mumbai, the server in Germany) and
  opening a connection 2 s; the backend now skips BEGIN/ROLLBACK on reads, checks a pooled connection only
  after it rested two minutes, keeps a session a minute and a report or the actions until the project
  changes (`app/cache.py`): the report 3.4 s → 0.14 s, actions 2.0 s → 0.14 s, the session check 0.56 s → 0.14 s
  (tried on the server as a second instance, the live service untouched); the workspace layout asks for the
  user and the projects together; `frontend/vercel.json` puts Vercel's server in Frankfurt (it was
  Washington); (13) one field style (`ui/field-style`) for inputs, text areas, the filter chips and a new
  `Select` (Base UI) in the place of all eight browser selects; there is no date field in the app; (14) no
  model name in the method line, the report or the pilot report, and no "API"; (9) the general brand
  question is one plain question ("… haqida nima bilasiz?") and the writing rules ask for one thing per
  question, short, naming businesses, with good and bad examples (not tried: a paid request); (1) loading:
  skeletons shaped like a data page with a light passing over, a bar across the panel from a click until
  the page is there, the check's navy screen in motion (an orbit, questions running to the assistants,
  ripples, the stage under way turning), the live results with a bar, the website's reading with outlines
  of what comes; (7) in the chart's large window (Dinamika), the client's dot and line are drawn on top,
  dots of equal value side by side, each end number with its color, and "since last week" became "since the
  previous check" (two checks a day were called a week); (2) Hisobotlar has "Why 40?": the five areas as
  points out of 20, then what costs points, the costliest first, each with its fact and the open actions
  that raise it; the project cards name the two lowest areas; report (1–2): a new section 4 "Each AI
  assistant": each assistant's share over its own answers beside whom it names most, a line that Google's
  AI Overview isn't checked yet, and what each says about the business, every statement against the
  website. Then, asked with three choices, the user chose: the database to a Supabase project in Frankfurt
  (theirs to create), Manbalar first, and one paid request. The request: the new rules on the user's own
  site, $0.009, 27 seconds: ten customers' questions and four brand questions, each asking one thing. (10)
  Manbalar now opens on where the client is missing ("AI keltirgan havolalarning 82% qismi — siz yoʻq
  saytlar"), the citations as one bar by whom they work for, and the three sites to get onto first with the
  way onto each; the table has "are you there?" as a filter and a column with "Qoʻshilish"; the chart and
  what changed come last, from the second week and the second check (`frontend/CLAUDE.md`, sources). Looked
  at in a browser in Uzbek on desktop and phone width on this computer. Not done, waiting for the user: report
  (3–4) and the pages Savollar (5), Notoʻgʻri faktlar (11), Harakatlar (12); the Supabase project in
  Frankfurt; deploying. No new variable.

- **Built, waiting for the user's look: the new screens gone through in Russian and English and at phone
  width (17 Nov), on the branch `languages-and-phone`; merged and pushed the same day, when the user said "commit, push and
  deploy" (no backend change to deploy).** After "what is next" the
  user chose "languages and phone" of four. The whole flow was walked in a browser twice on a replayed check:
  in Russian at phone width and in English on desktop, from the first step to the saved project's questions
  and plan pages, with every screen measured against the window (none is wider than it). Corrected: numbers
  now take their word's right form in Russian and English ("in 1 answer", "в 1 ответе", "2 ответа"); an
  assistant we ask that didn't answer a check no longer reads "soon" in the pages' switcher (it was Gemini
  on a project checked on ChatGPT alone); the plan page and the cancel message said "write to us in
  Telegram", which we have no account for, and now say email; "other spellings" spoke of ChatGPT alone.
  Seen and left: the business's own texts (description, services, topics) stay in the language of its
  country, so an English page shows Russian ones for a business in Uzbekistan; on a phone the statistics'
  businesses table scrolls sideways inside its card for its last column, and the questions page's foot
  button is cut ("archive all"); the old setup wizard, which only sample data opens, still says ChatGPT.
  Not walked: Uzbek at phone width past the questions step, a real check. No new variable.

- **Built, waiting for the user's look: results that fill in while the check runs (17 Nov), on the branch
  `live-results`; merged, pushed and deployed the same day, when the user said "commit, push and deploy".** After "what is next" the user chose "live results" of four:
  the one part of their pictures left unbuilt. A running check now publishes what it has after every answer
  (`firstrun.partial_of`, `GET /first-runs/{id}/partial`): who the answers in hand name, the cited sites and
  pages, the answers' beginnings. The page shows the navy screen until the first answer, then the headline,
  "still collecting · 4/15 answers" and the four tabs filling in; the finished statistics take its place
  (`frontend/CLAUDE.md`, "The first check's screens"). Looked at in a browser in Uzbek on desktop and phone
  width on a replayed check, which now hands its saved answers out one by one. Compared on a saved check:
  the live count and the final one agree for the client and the leader (6 and 6); a competitor the answers
  write another way than its name was 0 live and 4 at the end. Not tried: a real check, Russian and
  English. No new variable; the table gains a column (`first_runs.partial`), added at start.

- **Built, waiting for the user's look: the first check's screens laid out as the user's pictures (16 Nov),
  on the branch `setup-like-screens`; merged, pushed and deployed the same day, when the user said "commit,
  push and deploy".** The user sent the same pictures again:
  "why you have not made our first setup as attached images". The honest answer: the first time only their
  order was taken (confirm, then check) and our old two-column wizard was kept. Now each screen follows
  its picture, in our navy and words (`frontend/CLAUDE.md`, "The first check's screens"): the navy panel
  with our name at the left and the step at the right; step 1 with the company's name, website, country
  and the questions' language; step 2 short, the rest folded; the competitor rows; the questions as
  numbered cards with a pencil and a bin; the check on a navy screen with the assistants on a ring; the
  statistics under a headline with four tabs. The backend takes the company's name with the website
  (`POST /first-runs` `name`). Looked at in a browser in Uzbek on desktop, the questions step at phone
  width, in replay mode. Not tried: a real check through these screens, Russian and English, the tabs at
  phone width. Not built: results that fill in while the check runs (the pictures' "still collecting").
  No new variable.

- **Tried, waiting for the user's look: the first real weekly check (16 Nov); its corrections on the
  branch `first-weekly-check`; merged, pushed and deployed the same day, when the user said "commit, push and
  deploy".** After "what is next" the user chose "first paid weekly
  check" of four. The server had no project, so one was made the real way under the user's account: their
  own site through the new four-step flow on the live backend (the first time ChatGPT and Gemini answered
  together in it, and the first competitor search on Gemini), saved as a project, switched to paid Standard
  by hand (`app.admin`), then `python -m app.weekly --project`. It worked: 20 answers of 20, a second point
  on the charts, a wrong fact, two fixes, the next check's date. The numbers and what they do to the prices
  are in `backend/PLAN.md`, change log: $0.84 the first check, $1.63 the weekly one, about seven minutes.
  Corrected from it: the competitors' icons were lost between the check and the project (this one is on the
  server already, copied there before the weekly check); a site sharing one word with a competitor's name
  was counted as that competitor's, and the pages said "2–3 minutes" for a check that takes four to five
  (these two went out with the push). Not looked at: the project's pages in a browser on the live site (the
  user's to open). Found and not done: AI assistants named among the untracked brands; a paid project's
  report is emailed to nobody until an address is set in Hisobotlar, and has no PDF until the server has a
  browser. That project stays on the server, paid: the timer will check it every Monday at about $1.63
  until it is switched back (`python -m app.admin plan <id> start --trial`).

- **Built, waiting for the user's look: the review's four fixes (16 Nov), on the branch `searched-competitors`
  with the competitor search; merged, pushed and deployed the same day (the user said "yes" to "shall I do
  these four? The competitor search would go out with them in the same push and deploy").** The user asked
  for the whole flow reviewed: "login, projects, each project competitors, prompts used, gemini and chatgpt
  as initial responses then it is paid plan available". Walked in a browser on this computer; what was wrong
  and is now changed: (1) every new project got a free check, against the rule of 15 Nov: now one free check
  an account, a second website answers "your free check has been used" (not bound: an account paying for
  Enterprise, our own in the new variable `TEAM_EMAILS`, replay mode); (2) a plan request only reached the
  server's log: it is now emailed to us with the command that switches the plan on, and the page says we
  answer by email (it said Telegram or phone); (3) the plan page said one assistant and Savollar told a free
  project to add 20 questions: now two assistants, and a note that added questions are asked once a plan is
  on; (4) the first check's competitor step follows the user's screenshots: a row each with the site's icon,
  the name and website to correct, ✕ to remove. Tried: the free-check rule and the plan email by script (the
  email caught, not sent), the competitor step in a browser in Uzbek on desktop and phone width, the icon
  finder on real sites. Not tried: the icons in a browser (replay has none), a real plan request's email, a
  second website refused on the live site, Russian and English. Still true: there is no payment; a plan is
  switched on by hand (`python -m app.admin plan`). New variable: `TEAM_EMAILS` (`ENVIRONMENT.md`).

- **Built, waiting for the user's look: competitors found by a web search (16 Nov), on the branch
  `searched-competitors`; merged, pushed and deployed the same day with the review's fixes above.** After "what is next" the user chose "better
  competitors" of four. Step 3 of the first check listed what the writing model recalled, which could be
  wrong. Now, while the website is read, one assistant with web search (Gemini when it can be asked, else
  ChatGPT) is asked who the business competes with in its country; the answer is read into names and
  websites, a website is kept only when it opens, and the recalled list fills in only when the search finds
  fewer than three (`backend/README.md`). Tried once for real on this computer on ChatGPT with the user's
  own site: five local competitors, each with a website that opens, where the recalled list had been five
  international names; the reading took 66 seconds and cost $0.075 (it was about a cent). Not tried: on
  Gemini, in a browser, another country. The steps' texts say the search and "a minute or two". No new variable.

- **Built, waiting for the user's look: the first check confirms first and checks after (16 Nov), on the
  branch `landing-redesign` with the landing page's rebuild; merged, pushed and deployed the same day, when the
  user said "push, replay, and deploy".** The user typed their own site on
  this computer and got a school: "I don't understand the flow we have, it is not working correctly", with
  vizibleai.com's setup as "more structured". Two causes. This computer replayed a saved check for any
  website (`FIRST_RUN_REPLAY=true`): asked, the user chose real checks here too, and after the
  real try said "replay": the line is back in `backend/.env`, and the steps now say so in a banner. And our order checked first and asked after; asked, the user chose **confirm, then
  check**. Now `/onboarding/first-run` is four numbered steps: 1 website and country, 2 the business as we
  read it, 3 competitors (up to five suggested from the website's reading, each to untick, more to add),
  4 the questions (ten at most) and the brand questions; only then the check, on exactly what was confirmed;
  then the statistics, whose button saves the project and opens the dashboard, with no setup after
  (`backend/README.md`, `frontend/CLAUDE.md`). Found on the way: a website that sends "example.com" to
  "www.example.com" with a 308, as Vercel does, read as unreadable on Python before 3.11; fixed
  (`pilot/web.py`). Tried on this computer in a browser in Uzbek, desktop and the last step at phone width,
  with one real check of that site on ChatGPT alone ($0.47, about two minutes), saved as a project and
  opened; the test project and account's session removed after. Not tried: Russian and English, Gemini with
  ChatGPT, replay mode's banner, a failed check, on the server. Not built: the suggested competitors are the
  writing model's own knowledge, not a search, so a wrong one is possible and the step says to check them;
  editing the profile does not rewrite the questions. No new variable.

- **Built, waiting for the user's look: the landing page rebuilt (16 Nov), on the branch `landing-redesign`;
  merged and pushed the same day with the first check's new order ("push, replay, and deploy").** The user: "for landing page our is not accurate and not structured correctly", with vizibleai.com
  as the picture. Its structure, in our look and words (`frontend/CLAUDE.md`, "Landing page"): the website field
  in the hero; the assistants we ask with StatCounter's figures; how it works; then a section per thing the
  product shows, each with a real piece of the app on the sample clinic (the numbers, competitors and the cited
  sites, what AI says about the business against its website, the fixes and the site checks, the report's first
  page); why us; who it is for; prices; questions; the demo form; the closing band. Every claim was made true:
  ChatGPT and Gemini (not ChatGPT alone), one answer a question (not three), the free check after an email login
  (not "no sign-up"), the report by email with Telegram "tez orada", ten questions written from the site (not
  twenty suggested), no team members or agency logo claimed, the plan table as the product works (the free
  check is a whole project for one check), no placeholder contacts, no chart the app doesn't have. The demo form
  now reaches the backend (`POST /demo-requests`: kept, logged, emailed to the team's own inbox); it went nowhere
  before. Looked at in a browser in Uzbek on desktop and phone width, the Russian and English tops and the
  product menu; every text scanned in the three languages. Not looked at one by one: the Russian and English
  sections below the top. No new variable.

- **Built, waiting for the user's look: questions by country (16 Nov), on the branch `questions-by-country`;
  merged, pushed and the backend deployed the same day, when the user said "yes, commit, push and deploy".** The user chose it as the next step. The questions (customers' and brand
  ones), their topics and the profile's texts are written in the country's languages: Uzbek and Russian in
  Uzbekistan, Russian in Kazakhstan, Kyrgyzstan, Tajikistan, Turkmenistan, Russia and Belarus, English
  everywhere else (`firstrun.languages_for`; only these three, the ones the interface knows: no Kazakh,
  Turkish and so on). A question's language may be English through the pages (filters, labels, the add
  window, the report's method line and question chips); a typed question's language is guessed as Uzbek,
  Russian or English. Sozlamalar › Profil has the country, with the city typed for a country other than
  Uzbekistan (the list and the map are Uzbekistan's); changing it does not rewrite the questions a project
  has. Tried: the helpers by script, the profile page in a browser in Uzbek for a project abroad and one in
  Uzbekistan, the type check and the linter. **Not tried: the writing itself with a model (a paid request),
  so no English question has been generated yet.** No new variable.

- **Built, waiting for the user's look: fifteen corrections from the first real use (16 Nov), on the branch
  `fixes-from-first-real-use`; merged, pushed and the backend deployed to the server the same day, when the user
  said "yes" to "commit, push and deploy?".** The user tried the Vercel site with a chatbot
  company and sent fifteen points. The cause of six of them: Vercel had `NEXT_PUBLIC_LIVE=auth,first-run`, so
  projects were sample data (the server's log has no project request from the site): a saved project was the
  sample dental clinic, kept in one server instance's memory (clinic facts and sources, a project in the
  sidebar and not in the list, the report's link "not found", the old "asking ChatGPT" screen). Now a live
  first run implies live projects, the old setup without a first run and the landing page's free check both
  go to the real first check, and the setup ends on the project, not on the waiting screen. Also: a logged-in
  visitor of the login page goes to the dashboard; one website, one project, for all accounts (409
  `domain_taken`, asked before the check is paid for); the country is asked with the website; the project
  cards have edit and delete (`DELETE /projects/{id}`) and a colored score with the condition beside it; the
  language is a dropdown on every page; the report has every question right after Topics and the definitions
  last, Topics and Accuracy rebuilt to explain themselves, and every answer's beginning printed in the PDF;
  the app's texts no longer say "clinic". Tried on this computer in a browser (Uzbek; the report also at
  phone width in Russian and as a 13-page PDF) and by request (the domain rule, delete). Not tried: on
  Vercel; English. Not done: the server's own PDF (no Chrome there, and `FRONTEND_ORIGIN` on the server is
  still `http://localhost:3000`: it needs the site's public address), which the emailed report needs; the
  landing page's sample texts still speak of a clinic (a labelled sample). No new variable.

- **Built, waiting for the user's look: the pages show every assistant, or one (16 Nov), on the branch
  `both-assistants`; merged, pushed and deployed the same day, when the user said "yes".** The user said "yes" to it as the next step. On a real project the
  switcher at a page's top offers "Barchasi" and each assistant that answered (ChatGPT, Gemini; Yandex stays
  "tez orada"); the choice is in the address (`?engine=`), follows the links like the language and topic
  filters, and the report is counted over that assistant's answers alone (`GET /projects/{id}/report?engine=`,
  `Report.engines`). Overview, Savollar, Javoblar, Raqobatchilar, Manbalar, a site's page and Notoʻgʻri
  faktlar follow it; Harakatlar, Hisobotlar and a question's page show the whole check and have no switcher
  on a real project. The Overview's sentence names the assistant chosen ("AI" for all), and the dashboard's
  texts say "AI" where they said "ChatGPT" (about 178 a language; the landing page, the free check and the
  login keep ChatGPT). Looked at in a browser in Uzbek on desktop and phone width with a made-up sample
  project answered by both, removed after: the numbers change with the assistant. Not read one by one: the
  reworded texts in Russian and English. Sample data keeps the old switcher. No new variable.

- **Built, waiting for the user's look: Notoʻgʻri faktlar fed from the brand answers (16 Nov), on the branch
  `wrong-facts-from-brand-answers`; merged, pushed and deployed the same day, when the user said "yes".** The user: "do what is next"; this was the piece named as
  missing after the brand questions. A statement of a brand answer that the website contradicts becomes a
  wrong fact from the first check on, with no facts typed in: the page lists it with what the website says,
  the assistant and the brand question, in the interface's language; the Overview's alert counts it; Harakatlar
  gets its fix. The page's and the alert's texts say "AI" where they said "ChatGPT". Looked at in a browser
  in Uzbek (desktop and phone width) and Russian with a made-up sample project, removed after. Not tried: with
  real assistants; English. No new variable.

- **Built, waiting for the user's look: a project's brand answers on the Overview, and Sozlamalar › Brend
  savollari (16 Nov), on the branch `brand-answers-and-settings`; merged, pushed and deployed the same day, when the
  user said "yes" to "commit, push and deploy?".** The user: "yes, build the
  dashboard block and Sozlamalar editing". The Overview shows "AI <brand> haqida nima deydi" over the latest
  answers (the first check's block, now `shared/components/brand-view.tsx`, texts under `BrandView`), with a
  link to edit the questions. The settings' menu has "Brend savollari" after Faktlar: the questions one a
  row, each with its language, editable and removable, a new one typed under the list, six at most, saved
  with the page's Save. Looked at in a browser in Uzbek on desktop and phone width with a made-up sample
  project (removed after): the Overview's block, the settings page, the setup's brand questions. Saving was
  tried through the API, not by clicking Save. Found on the way and fixed: the setup's profile step failed to
  hydrate in Uzbek, because the server and the browser sorted the countries differently. Not tried: Russian
  and English. Not built: Notoʻgʻri faktlar fed from the brand answers; a tour for the new settings page.
  No new variable.

- **Built, waiting for the user's look: brand questions in the setup (15 Nov), on the branch
  `brand-questions-in-setup`; merged, pushed and deployed on 16 Nov, when the user said "yes, commit, push and
  deploy".** The user: "project setup, everything brand questions must be
  generated, brand prompts must be generated, but it must given option to add for the user manually". The
  customers' questions and competitors were already generated with a way to add by hand. New: the first check
  writes four brand questions for the business; the setup's last step shows them with the two general ones
  under the customers' questions, all ticked, with a field for one's own (six at most); the project keeps them
  and every weekly check asks them (`backend/README.md`). Tried offline with stand-in answers, the generation
  once for real, the type check and the linter; not looked at in a browser. Not built: showing a project's
  brand answers in the dashboard, editing the list in Sozlamalar. No new variable.

- **Built, waiting for the user's look: the brand questions in the first check (15 Nov), on the branch
  `brand-questions`; merged, pushed and deployed the same day, when the user said "yes, start brand questions,
  then push and deploy".** The user asked whether our checks show how an AI really knows a brand; they did
  not: no question named the business. A first check now asks each assistant about the business by name and
  shows, under the conclusion, "AI <brand> haqida nima deydi": whether the assistant knows it, and its
  statements, each marked against the website (the same, against it with what the website says, not on the
  website). Not counted in any score. Tried on the server on Gemini alone (`backend/README.md`); the page's
  block passed the type check and the linter and was not looked at in a browser. Not built: the same in the
  weekly check, feeding Notoʻgʻri faktlar. No new variable.

- **Built, waiting for the user's look: Gemini reads and writes, and the first check has a conclusion (15 Nov),
  on the branch `setup-any-business`; merged, pushed and deployed to the server the same day, when the user said
  "push and deploy everything".** The user asked for Gemini 4 Hydrogen "or better model" for the first
  check's own work (competitors, questions, the website, the first data), to "check whether it fits", and for
  the questions and a conclusion from the better-fitting Gemini model. Measured on the server (the user's
  words allowed these Gemini requests; about $1.50 in all): Hydrogen, Argon and 3.6 Flash read ten saved
  answers as OpenAI's model had, but the Gemini 4 models sometimes hold a call for 70 to 130 seconds. So
  reading is on `gemini-3.6-flash` (`READ_MODEL`) and writing (profile, questions, conclusion, briefs) on
  `gemini-4-hydrogen` (`WRITE_MODEL`, new), each with a time limit and a stand-in (`backend/README.md`). Gemini
  answered customers' questions from GEO for the first time: a first check on Gemini alone took 153 seconds
  and cost $0.53. The result page shows the conclusion ("Xulosa") under the numbers. Not tried: the
  conclusion on the page with a live run from the site, and ChatGPT with Gemini in one check. Then ("use the
  flash 3.8 latest"): `gemini-3.8-flash` answers the questions, reads the answers and stands in; an answer
  that came without a Google search is asked once more. Merged, pushed and deployed (`gemini-38-flash`). Then
  ("yes, do 1 and 2, then push and deploy"): Gemini is told the customer's city and country, and ChatGPT's
  search is mandatory (`location-and-forced-search`, merged, pushed, deployed). Asked by the user and not
  built: Google's AI answers in Search as a third assistant, which needs a provider that reads the real page.

- **Built, waiting for the user's look: the setup fits any business (15 Nov), on the branch
  `setup-any-business`; merged and pushed the same day ("push and deploy everything").** The user tried a new account with a chatbot company and found the
  old "new project" form: six fields of business, six Uzbek cities, a competitor required. Their correction:
  the field must fit any business; every country, chosen as a country, with the city optional; competitors
  optional, more addable. Built: "new project" (`/projects/new`, the dashboard's and the switcher's buttons)
  now starts the first check, and the old form is deleted; in the setup the field is typed freely with our
  list offered under it, the country is picked from all countries (names written out in the three languages,
  `shared/constants/country-names.ts`: browsers have no Uzbek ones), the city is optional, and competitors
  can be none or several typed in by hand. A project has a `country` (the first check reads it from the
  website; Uzbekistan where none), which is told to the assistants with the city when there is one; where a
  project has no city the pages show its country. From a first run the setup keeps the run's own competitors
  and questions when the profile is edited (it asked the sample data again). Tried in a browser in Uzbek
  through to a saved project with a free field, another country, no city and no competitor. Not done:
  Sozlamalar › Profil still picks a city from the list and the map of Uzbekistan and has no country; the
  questions are still written in Uzbek and Russian whatever the country. No paid request, no new variable.

- **Built, waiting for the user's look: prices, free then paid, Gemini through Vertex, a full profile at
  setup (15 Nov), on the branch `plans-and-gemini`; merged and pushed the same day, when the user said "push
  everything".** The user: the first check on Gemini (as
  their IELTS project on the server reaches it, through Vertex) and ChatGPT with fewer questions; the first
  check free and every next one only on a paid account; Standard $39.99 weekly, Pro $89.99 "every 2 or 3
  days", Enterprise by contact for several projects; "if I'm going wrong, correct"; every piece of
  information filled in at setup. Built as the table in `PLAN.md` ("Prices and the free first check"), with
  one correction, which the user confirmed the same day ("yes agree with your questions count"): Pro twice
  a week with 50 questions. The pages show dollars and
  the names Standard, Pro, Enterprise; a trial project says so on the Overview and on Tarif; the setup's
  profile step requires the name, description, field, services and city. Gemini has never answered a question from GEO. Since
  15 Nov ("do it") the server has Google credentials for it: the IELTS project's Google Cloud project and a
  copy of its credentials file in GEO's own folder, for now; a login token is made and `/health` lists
  `gemini`. The IELTS project itself was not changed. A Google Cloud project of GEO's own is still owed.
  Tried in a browser in Uzbek: the Overview's notice, Tarif, the landing page's prices. No paid request.

- **Built, waiting for the user's look (not yet "done"): fixes and wrong facts, stage 4 of `PLAN.md` (15 Nov),
  on the branch `real-projects`; merged into `main` with stages 1–4 on 15 Nov, deployed on 16 Nov.** The user said "yes, start stage 4" (whether "yes" also
  confirmed stages 1–3 was asked and not answered: they stay "waiting"). `backend/app/fixes.py`: the most
  cited pages are read, the actions are made by rule (listings, pages to write, site fixes, wrong facts) and
  keep the client's status from check to check, a done action gets its proof after the next check, and
  Harakatlar works on a real project. Wrong facts and the briefs of pages use a model inside a live check:
  written, never run. `Report.factsChecked` tells the pages when wrong facts were not checked. No paid request.
  Tried by script and in a browser (Harakatlar, Notoʻgʻri faktlar) in Uzbek. No new variable.

- **Built, waiting for the user's look (not yet "done"): the report's delivery, stage 3 of `PLAN.md` (15 Nov),
  on the branch `real-projects`; merged into `main` with stages 1–4 on 15 Nov, deployed on 16 Nov.** The user said "start stage 3". A real project's report opens
  by its link without login; the backend prints that page as a PDF with a headless Chrome and, after a weekly
  check, emails the summary, the link and the PDF to the address set in Hisobotlar (`backend/app/delivery.py`).
  On a real project the report and the pages say "not checked yet" where they said no wrong fact was found.
  Tried on this computer: the link, a 10-page PDF in Russian, the email into a local test mail server. No
  paid request, no real email. New variable `CHROME_PATH`; `FRONTEND_ORIGIN` must become the site's public
  address. Not done: Chrome on the server, an email to a real inbox, the report in Telegram.

- **Built, waiting for the user's look (not yet "done"): the pages' buttons and the weekly check, stage 2 of
  `PLAN.md` (15 Nov), on the branch `real-projects`; merged into `main` with stages 1–4 on 15 Nov, deployed on 16 Nov.** The user said "do next stage". On a real
  project the buttons now reach the backend: questions (add, edit, archive, topics, tags, fact-checking),
  competitors (add from the untracked brands, edit, stop tracking, hide), the brand profile, facts, where the
  report goes, a plan request. `backend/app/weekly.py` is the weekly check; it has never asked an assistant
  and was tried as a replay, which gave the charts their second point. No paid request was made. New
  variables: `RUN_SAMPLES`, `WEEKLY_RUNS` (`ENVIRONMENT.md`). Not built: suggested questions, connecting
  Telegram, inviting members, the timer on the server. Tried by script and, for adding a question, in a browser.

- **Built, waiting for the user's look (not yet "done"): real projects, stage 1 of `PLAN.md` (15 Nov), on the
  branch `real-projects`; merged into `main` with stages 1–4 on 15 Nov, deployed on 16 Nov.** The user asked "so what is next" after the plan; stage 1 needs
  nothing from them and no paid request. The setup's last button saves a real project from the first run
  (`POST /projects` with `firstRunId`), and the project list, Overview, Savollar, Javoblar, Raqobatchilar,
  Manbalar, Hisobotlar and Sozlamalar read it from the backend (`backend/app/projects.py`; the slice
  `projects` in `NEXT_PUBLIC_LIVE`). Harakatlar and Notoʻgʻri faktlar say "not checked yet" on a real project.
  Read only: the pages' buttons fail until stage 2. Tried in a browser in Uzbek on desktop and phone width, on
  the replayed run. Not tried: Russian and English, the buttons, a second account. Not deployed. On the same
  branch, the user's two rules (6 and 7 below), `ENVIRONMENT.md` and `PLAN.md`.

- **The backend is on the Contabo server (15 Nov), reachable only from the server itself.** The user gave the
  server and chose, when asked: deploy now beside the other projects, log in by an SSH key. The server already
  runs two other projects of the user's (nginx on 80/443, a Docker container); nothing of theirs was changed.
  GEO has its own folder, user, service and local port (`backend/README.md`, "On the server"). Deployed from
  the working folder of the branch `first-run-page`, not from `main`. Login was tried on the server; no key is
  there, so no first run can be made. Not done: an nginx site and HTTPS (waiting for a subdomain), Supabase,
  the keys. The server's address and access are kept out of the repository (it is public).

- **The first-run page (15 Nov), on the branch `first-run-page`; merged and pushed the same day, when the user
  said "commit, push".** The user asked "what is next"
  three times after the proposal, so it was built with the proposal's default: no paid request.
  `/onboarding/first-run` (`features/projects`: FirstRunFlow, FirstRunForm, FirstRunProgress, FirstRunResultView):
  the website; then the run's three stages with the answers counted as the backend reports them, asked for
  every second (`?run=` keeps the run in the address); then the first statistics, numbers first: one sentence,
  three figures (named, recommended, place), every business side by side, each assistant apart when two were
  asked, the questions without the client, the site checks, and "Continue to setup". Counts of answers, never
  percentages ("3 / 10"): a first run has ten. After login an account that has never run one lands there.
  `NEXT_PUBLIC_LIVE=auth,first-run` sends its calls to the backend; the mocks have a version too. Backend:
  `FIRST_RUN_REPLAY=true` (in `backend/.env`, this computer only) replays the latest saved run at a watchable
  pace and asks nobody, marking the result `replayed`, which the page says in a banner; `GET /first-runs` lists
  the account's runs. Tried in a browser in Uzbek on desktop: form, progress, result. Not tried: Russian and
  English, phone width, a failed run, a live run. "Continue to setup" opens the old wizard, which doesn't yet
  take the first run's data: that is the next step (saving a first run as a project). `SiteAudit` moved to
  `shared/components`. Then, the same day ("what you recommend"): "Continue to setup" opens the wizard on its
  second step with everything filled in from the run (`draftsFromFirstRun`: the profile, the businesses named
  beside the client as competitors, the ten questions with their topics; `?firstRun=`); the field and the city
  show as the run wrote them. Tried in a browser through to the last step, not submitted. The project the
  wizard then creates is still a mock one: real projects in the backend are the next step.

- **Login by email, wired to the backend (14 Nov), on the branch `email-login`; merged and pushed the same day,
  when the user said "commit, push".** The first page
  that talks to the real backend. The login page asks for an email, then the six-digit code sent to it
  (`features/auth`: EmailLogin, EmailForm, CodeForm); the phone form and the Telegram button are gone. The
  account's settings show the email in the place of phone and Telegram. `NEXT_PUBLIC_LIVE=auth` sends the login
  calls (`sendCode`, `verifyCode`, `getMe`, `logout`, `updateMe`) to the backend while the other calls stay on
  mocks; the mocks then ask the backend who a session belongs to, and give every such account the sample
  project. The backend gained `PATCH /auth/me` (the user's name). Tried in a browser against the local backend:
  email, the code from the log, the dashboard, the account page; a wrong code and a bad address are refused. No
  paid request was made. Left for later: Sozlamalar › Aʼzolar still invites by phone and SMS (mocks); the login
  page's dark panel still has the old magnifier drawing.

- **A look of our own, step 1: colors, typeface and the landing page (14 Nov), on the branch `restyle`; merged and
  pushed the same day, when the user said "everything is good, commit and push".** The user: "refactoring of UI, landing page, dashboard styles,
  icons make as ours, do not make huge changes, just styling … so it does not look like 100% as Peec AI". Asked
  with three choices, they chose: **navy and paper** (the pilot report's look), **our own key icons plus another
  ready-made set** for the rest (Phosphor, in the place of Lucide), and **the landing page first**. Done so far:
  the app's colors (navy ink and navy buttons, warm grays, white cards; the charts' colors untouched), the
  typeface (Onest, JetBrains Mono for small labels), a smaller corner radius, a new logo mark, and the landing
  page's own signatures (numbered section labels in the place of pills, no dotted texture, glows or side
  hairlines, flat cards, a navy closing band). The user's first correction the same day, with another product's
  page as the picture: the headline as a heavy sans line with its last words in a serif italic; the sentence
  under it rewritten for AI in general and without "Koʻrinish, Oʻrin, Ohang", which the user finds hard to
  understand even in Uzbek (the terms are still used across the app: to decide); a taller header; the languages
  as a dropdown with their full names; icons in filled colored tiles. The structure is unchanged. Then, the same day ("any recommendation? what is
  next"): the Uzbek metric names became **Tilga olinish, Oʻrni, Baho** (the user's choice of three), and the
  icons were replaced everywhere: our own for the sidebar's pages, the metrics and the action goals, Phosphor for
  the rest; `lucide-react` is removed. The user looked and confirmed it. Still to do: the
  landing's claims that run ahead of the product (the Telegram report, "no sign-up needed").
  The rules are in `frontend/CLAUDE.md`, "Our look".

- **The pilot report as a product, and its generator (14 Nov), on the branch `pilot-report`; merged and pushed the same day, when
  the user said "commit, push" and then "merge".** The
  user sent a report made by hand for a first client (a private school: five questions, ten pages) and asked
  for honest feedback and the next move. The feedback, which the user accepted ("yes"): the hand-made report
  is a better product than the Peec-style app, so the next move is to make that report repeatable before any
  backend for the dashboard. Built: `/pilots/<slug>` in the frontend draws the report from one file
  (`frontend/pilots/<slug>.json`; that client's report is the sample and prints as the same ten pages. Clients'
  files stay on this computer: the GitHub repository is public, so `frontend/pilots/*.json` is not in git), and
  `backend/pilot/` is a Python script that makes that file from a brief (ask ChatGPT with web search, read who
  is named and who is **recommended**, check the cited pages and the client's site, draft the analysis, print
  the cost). The script's counting is tested offline; **it has not been run against OpenAI** (no key on this
  computer), so the first real run is also step 0 of `backend/PLAN.md`. What the report has that the app's
  data doesn't yet: recommended apart from named, what ChatGPT states about each business, the facts check,
  decisions with options and risk. The rules are in `frontend/CLAUDE.md`, "The pilot report", and
  `backend/pilot/README.md`. Then ("start 4", the same day): a client's second report compares with the one
  before. A brief names the earlier report (`previous`), the script counts what changed (`steps.compare`) and
  the report opens with a "what changed" section; looked at with a temporary made-up file, since no second
  measurement exists yet.
- **The first real run (14 Nov), with the user's OpenAI key; not committed.** `backend/pilot` ran end to end
  for the first client: 27 answers, a 15-page draft report at `/ru/pilots/<its slug>` (the file,
  the brief and the key stay on this computer: `backend/pilot/.env` and `briefs/*` are ignored by git). An
  answer costs about $0.077, far above the plan's budget, and the API's answers differ from the ChatGPT
  app's: both are in `backend/PLAN.md`, change log. The prompts were corrected twice from what the run showed
  (what counts as a recommendation, values in the report's language, short names, competitors' own sites,
  short sentences). The draft still needs a person's read before it is sent.
- **Cheaper models, the client's real site, and the same questions on several models (14 Nov), on the branch
  `models-and-site`; merged and pushed the same day, when the user said "commit, push".** The same nine
  questions on two cheaper models: about $0.044 and $0.024 an answer against $0.077, with the same leaders
  and the client as absent, so the default asking model is now `gpt-6.1-terra`. The user asked whether
  answers differ between models: they do, and between two runs of one model too (about half the businesses
  in common), while the pattern over many answers holds. So a report may ask the same questions to other
  models (`--also-model`) and shows the client's place on each in a table under the questions. The site
  reader follows redirects and reads the inner pages; the first client's school turned out to live on another
  domain than the one given, and to share its abbreviation with a leading competitor. Details in
  `backend/PLAN.md`, change log.

- **Every page exists on mock data:** landing page, free check, login (phone and code, Telegram; by email since
  14 Nov),
  onboarding in five steps, the first check's progress screen, project list, Overview, Savollar (questions),
  Javoblar (answers), Raqobatchilar (competitors), Manbalar (sources), Notoʻgʻri faktlar (wrong facts),
  Harakatlar (actions), Hisobotlar (reports), Sozlamalar (settings), and the public report.
- **Overview, finished with the user's corrections (5–6 Oct).** In order: one sentence on where the client
  stands, five numbers with their weekly change, the chart card laid out like Peec's (four metrics, a day /
  week / month switch), brand ranking, cited sites and their kinds, visibility by topic and by question
  language, recommended actions, latest answers. Each card of numbers opens large with a takeaway sentence
  and how to read it.
- **Savollar, built from Peec's Prompts screenshots, with the user's first correction (6 Oct).** The list: the
  question limit from the project's plan (25, 75, 300); Tracked, Suggested and Archive tabs (an archived
  question isn't asked, keeps its answers and frees a place in the plan); search, a "named / not named"
  filter and sorting, with the client's numbers following the rows shown. A page per question, opened from
  the list: its facts, a sentence on its latest answers counted in answers, the Overview's charts for that
  question alone, the fixes that list it, its answers. The correction: every heading, figure and mark
  explains itself on hover. Left out of Peec's page on purpose: volume (no data), branded and intent
  tags (need the backend), free tags, location, bulk select.
- **Savollar, second correction (7 Oct).** After the user sent
  Peec's full table and prompt page again: a click anywhere on a row opens the question's page; the table
  scrolls sideways under the pinned question, like Peec's, and gained share of voice, web search, wrong
  facts and date added; the question's page gained "what ChatGPT searched for" (Peec's query fanouts), fed
  by the new `Answer.searches`.
- **Savollar in Peec's layout with all of its features (8 Oct; merged on 10 Oct, when the user chose
  "commit, push").** The user sent Peec's Prompts screenshots again ("not all
  features are available, add prompt is a modal … suggest more and add prompt, design and logic the same")
  and chose all four extra features when asked. The page now spans the whole panel like Peec's: the topics
  column ("New topic +", a ⋯ on each topic to rename or delete it; deleting archives its questions), the
  tabs with the plan's ring and the page's buttons, and a footer that stays in view. Add is a window (one
  question per line, or a CSV/TXT file; the language guessed from the letters); boxes pick rows to move to a
  topic, archive, track or reject, plus "Archive all", "Track all" and "Reject all"; the Suggested tab is
  Peec's table with why and when each was suggested, ✕ / ✓ per row, "Suggest more" (for the topic picked or
  for all), "Import keywords" and the topics only the suggestions have; "Find questions" opens Discovery
  (`/prompts/discovery`: services, customer types, extra context, languages → new suggestions with new
  topics). New for the backend: batches, topics, three ways to suggest, `SuggestedPrompt.source`,
  `Project.customers` (see `backend/PLAN.md`, change log).
- **Harakatlar in Peec's layout with all of its Actions page (10 Oct), with the user's first correction the
  same day; merged and pushed that day, when the user said "push everything".** The user's correction, with Peec's opened action as the
  picture: "text clearly seen and color more visible, only design". The opened action now has Peec's type
  sizes (a 22px title, 15px body text in the body's color, gray labels at the same size), the topic and the
  assistant one under the other, steps in full-gray rows with larger boxes that stay clearly ticked once done,
  and larger cards. The user also asked not to make test builds: a change is checked with the type check
  and the linter, and a look on the running dev server. The user sent 18 screenshots of Peec's Actions ("every element
  and page"). The page now spans the whole panel: a strip of tools (statuses; all filters: topic, where the
  work is, kind of site, kind of work; group by goal, kind of work, impact, where, topic; a guided tour of
  seven steps that starts by itself once per browser; export as CSV or JSON; "Add a page"; "Accept all"), a
  heading, the four goal tiles with a ring and the open count, then the list by status, goal and kind of work
  (sub-groups when a goal has two or more), five rows and "Show all", boxes to pick rows and a footer with the
  open count and "Decline all" (or what to do with the rows picked). An action opens beside the list (over
  the screen on a phone): "Copy for ChatGPT", summary, topic, assistant, why it matters, the brief for a page
  (headlines, meta title and description against their length, what it must prove, evidence, "Write with GEO
  AI"), the steps to tick, the pages ChatGPT reads, the questions it should move with how the client does on
  each, the expected effect or fix → proof; Decline / Accept, then Cancel / Done, and a toast with a link to
  the group it went to. "Add a page" takes a page's address or a Markdown file, its type and topic, and makes
  an action with a brief to rework it. Left out of Peec's: models, platforms and page types as filters, XLSX
  export, Peec Agent (GEO AI takes its place). Also fixed for every page: a hint's bubble no longer blocks
  clicks on what is under it. New for the backend: briefs, `PATCH` and `POST /projects/{id}/actions` (see
  `backend/PLAN.md`, change log).
- **Guided tours on every page, Harakatlar's second correction (10 Oct); merged and pushed that day, with
  the Savollar corrections below, when the user chose "commit, push".** The user sent Peec's tour again: "it must show with border the section, and every page must
  have the tour … with pointer as in screenshot". Our frame did not show (the shadow that fades the page
  covered its ring). Now each step frames a whole section in a dark border while the rest of the page
  fades, and a dark bubble with a pointer sits under, over or beside it, as on Peec. Every workspace page
  has its own tour: Overview, Savollar, a question's page, Find questions, Javoblar, Raqobatchilar,
  Manbalar, a site's page, Notoʻgʻri faktlar, Harakatlar and Sozlamalar. It starts by itself on the first
  visit, and the book button in the page's top bar shows it again. Harakatlar's tour gained Peec's
  status-filter step and frames the heading with the goals. Also: "In progress" is now Peec's amber ring
  with its right half filled, and the "Add a page" window has a close cross. The rule is in
  `frontend/CLAUDE.md`, "Guided tours".
- **Savollar's topics column in Peec's design (10 Oct), on the branch `guided-tours`; merged and pushed that day.**
  The user sent Peec's topics column ("make the same UI design"). The title has Peec's ⌃⌄, which sorts the
  topics as added, by name or by number of questions (Peec's switches to tags, which we leave out). "New
  topic +" and "All topics" with its count sit in rows of their own. The topics are compact rows with
  their counts in gray, and the one picked sits on a gray rounded ground. « at the column's foot, level
  with the list's footer, folds it to a rail. The page remembers that in a cookie, and the topics are then
  a button in the tools row. Then, with Peec's "Edit topic" window as the picture ("will open a modal, not
  Enter and Esc"): a topic's pencil opens it in a window with its name, its tracked questions and "Delete
  topic" in red at the foot, with Cancel and Save; "New topic" opens the same window empty. Nothing is
  typed in place any more. Peec's location and language per topic are left out: the city is the
  project's, and each question keeps its own language. Then Peec's closed column and full table ("closed version of prompts
  and full table design"): folded, the column is Peec's rail (⌃⌄, the count of all, +, each topic as its
  count with its name on hover, » at the foot). The table has Peec's look: gray headings in the body's
  size, the numbers at the right under theirs, the question sorting A to Z, tone as a dot and a score out
  of 100, web search in percent, and the question's edge shadowed once the table scrolls sideways. It
  gained Peec's "Branding" (worked out from whether the question names the client's brand) and the
  question's language in the place of Peec's "Location" (UZ / RU). Then, when the user asked for
  "tag adding, fact checking, location": each question has its own tags ("+ Add tags" in the row opens a
  small window to find or type a tag; a "Tag" filter over the list), Peec's fact-checking switch (on by
  default; the wrong facts found show beside it) and a location, the city it is asked from (a round flag
  and the city; picked in the question's window, the project's city by default). Volume and intent stay
  out of the table: the user chose that when asked.
- **Hisobotlar built (10 Oct) and reworked the same day for the first look; merged and pushed that day,
  when the user chose "commit, push".** The user asked for a "professional, sections separated accurately,
  and advanced reports page, and inside detail, that must be easy for project to make a decisions" (no Peec
  screens: Peec has no such page). The page has three parts: this week's report (the five numbers with their
  change, where the client stands, the findings and the three things to do first, then its page, its
  link, Telegram and PDF), every weekly report as a table of how the numbers moved (each row opens that
  week's report; CSV), and where the report goes (Telegram through our bot, email, the report's language,
  the agency's name on the Agency plan). A report's own page has numbered contents beside it that mark
  the section being read, and the report's sections, the same as the shared report's. Both gained "what
  changed since the report before": the client's place and who passed whom, competitors that moved a lot,
  sites cited for the first time, more or less, new wrong facts, actions done that week. The shared report
  opens a past week (`?run=`) and goes straight to the print window for the PDF (`?print=1`). Also fixed
  for every page: a new page opens at its top (the panel kept the last page's scroll). New for the backend:
  a report per run, the report settings, the Telegram bot (see `backend/PLAN.md`, change log). Then the
  user asked to review it for the first look ("make it first look impressive ... data structure
  attractive"): it now opens with a dark cover (the week's message as a headline, visibility large with its
  change and an eight-week line, "Open the full report", link, Telegram, PDF); the summary became three
  cards (what went well, what needs attention, what to do first) in every report; the history's rows say
  what happened that week; the delivery settings moved into a window behind one line; the five numbers
  that repeated the Overview are gone from the page. The report's own page opens with the same cover.
- **Hisobotlar and the report rebuilt as a status report (10 Oct), with the user's three corrections the
  same day; merged and pushed that day, when the user chose "commit and push".** The user's correction after the merge:
  "Reports page and detail page … is not what I expected to see, I want professional business report about
  condition, and advanced report structure". What was wrong: the pages never rated the client's condition,
  looked like an app screen under a banner, and ran as tables one after another. Asked with two pictures,
  the user chose a status document with an overall score, and for the list the latest condition first, then
  every report. The report now opens with a **condition score** out of 100 (the mean of five areas:
  visibility, competitive position, question coverage, presence in sources, accuracy and tone; good from 70,
  fair from 40, weak under), and runs in four parts and twelve numbered sections: the
  condition (summary, key figures with their lines over the checks, what changed), the analysis (a section
  per area, each opening with its status and conclusion and closing with the action that answers it), the
  decisions (a register of risks and opportunities, the action plan with its progress and the area each
  action improves), the reference (method, definitions, every question). Hisobotlar opens with the latest
  report's condition (the gauge and the five areas), then every report as a register with its score, the
  areas as marks, the week's events and its PDF. A report's page has its contents beside it by part, with
  each area's status. The dark cover is gone. Checked as a PDF, on a phone and in the three
  languages. The user's first correction to it, the same day ("Mundarija must be somehow designed, too many
  spacing, and no separation"): the contents are now a white panel of their own, with the report's overall
  status in its heading, a line between the parts, tight rows and a bar on the section being read. The
  second ("overall reports page is too many spacing"): both pages were tightened to the app's own density
  (narrower margins around the sheets, less padding in them, closer blocks and table rows, the title block
  as one band). The third ("inside of report make as official report page"): the report is now one
  official paper, not app cards: a letterhead over a double rule, the title in capitals in the middle, a
  ruled table of its facts, each part on a gray band, section headings in capitals over a rule, ruled
  square tables, a sign-off (who prepared it, lines to sign that it was read) and page numbers in the PDF
  (13 pages, the first holding the letterhead and the whole condition). After the merge, a fourth with a
  screenshot of the user's wide screen ("Report detail page make little bit fuller for the page, too many
  spacing"): the contents and the paper now take the panel's whole width (the paper had stood in the middle
  at the width of a sheet, with gray beside it and between it and the contents); merged and pushed the
  same day, when the user chose "commit and push". New for the backend: `Report.conditionHistory` and the score's formula (see `backend/PLAN.md`,
  "The condition score"). The rules are in `frontend/CLAUDE.md`, "The report" and "Scores".
- **Sozlamalar in Peec's layout, and the Overview tightened (10 Oct), on the branch `settings-and-overview`;
  merged and pushed that day with the entry below, when the user chose "commit and push".** The user sent Peec's Settings screenshots (Profile,
  Brands, Tags, Company, Projects, API keys, Members, Billing) with "take what we need, and for overview make the
  full page, not too many spacing", and chose, when asked, our Overview page and Peec's own settings menu. On a
  settings page the sidebar becomes the settings' menu ("‹ Umumiy koʻrinish" back; Loyiha: Profil, Faktlar,
  Brendlar, Teglar; Hisob: Umumiy, Aʼzolar, Tarif), and every section is editable: the brand profile in rows
  across the page with a save bar at the foot; brand facts, one a row, against the plan (Biznes 20, Agentlik 50;
  Start checks no wrong facts, so it keeps none), filled from the website; Peec's brands table (edit, stop tracking, add a brand) with the brand suggestions beside it; the
  questions' tags (create, rename, delete; a row opens Savollar on that tag); the account's name and logins with
  the interface language; members (invite by phone, remove); the plan with what the project uses of it and every
  plan to switch to (a request reaches us; payment and invoices "tez orada"). Left out of Peec's: social channels,
  brand colors to pick, source tags, Projects, API keys, early access. The
  Overview: every page's padding is a step smaller, the chart stands over the kinds of sites and the brands table
  over the sites, two columns that end level, the topics card runs in two columns on a wide screen with its
  sentence under the languages, and the lists under it show a row more. Also fixed for every page: a click in a
  row's ⋯ menu no longer opens the row's page. New for the backend: see `backend/PLAN.md`, change log.
  The user's first correction, with Peec's Billing and Profile pages ("Billing make the same, and Profile page
  make the same as screenshot"): Profil is now Peec's brand profile in the middle of the page (a gray banner with
  the brand's initial, its name, site and other spellings with a button to edit them; description, field, brand
  identity, services and customer types, each with its ⓘ; "Target market": the city picked from a list or on a
  map of Uzbekistan with its neighbours, which opens large). Tarif is Peec's Plans: the plan with "Joriy", its
  price, how it is paid, when it renews, what the project uses, and the assistants it asks (Gemini and Yandex
  "tez orada"); then "Base plan" with Monthly / Yearly and the four cards side by side (price, numbers with
  their marks, the button: the current plan's cancels it, the others switch, Managed GEO talks to us; the
  assistants; what each includes, ✓ or a dash); then payment and invoices, "tez orada". A year paid ahead costs
  10 months, "2 months free" (`YEARLY_MONTHS_PAID`; the user's decision, 10 Oct). After the merge, a second
  correction with Peec's Plans & Billing again ("pricing, design must be the same"), on the branch
  `plan-billing-correction`, merged and pushed the same day when the user said "push everything": the plans stand four in a row and level with each other, as Peec's (they
  were two by two on a laptop); the plan's card keeps Peec's two facts (how it is paid, when it renews) and the
  number of assistants; each card has Peec's three limits (questions, brands, competitors; the facts limit stays
  on Faktlar), no line on whom it is for, Peec's chips and smaller assistant tiles; Managed GEO reads
  "3 000 000+ soʻm / oy"; the payment and invoice cards are Peec's size.
- **Savollar and a question's page in Peec's design, and brands' logos (10 Oct), on the same branch; merged
  and pushed that day; corrections may still come.** The user sent Peec's prompts list, a prompt's page and its chart's tooltip ("make the prompts
  design the same, spacing, and colors … inside Prompt make the design the same, and add some filters that do
  not exist in ours, and hover of statistics show the companies' logos"). Every tracked brand has a logo
  (`Brand.logo`; the initial where there is none): in the chart's tooltip with the brand's full name, the brands
  table, Savollar's "named" and "leader" columns. Savollar: the language filter moved into the tools' row, which
  holds the search, the filters and the client's numbers in one line on a wide screen; the table in the body's
  size and weight. A question's page: its filters in the strip under the title, as Peec's (the checks shown: all,
  the last 8 or 4 weeks; "Barcha filtrlar": the competitors to compare with and the kinds of sites to count; kept
  in the address), its facts in a strip across the panel (the city with its flag, the status as a green chip),
  then "Umumiy koʻrinish" (the sentence, the chart, the brands) and "Manbalar taqsimoti" (the sites and their
  kinds) as headed sections. Also fixed: an answer's brands wrap on a phone (they ran past the card's edge).
- **Javoblar (7 Oct), built from Peec's Chats screenshots of 4 Oct; the user has not sent corrections for
  it yet.** Added to the page that existed: CSV export of the answers with their full text, a filter by
  cited site (`?source=` lets other pages link to "the answers citing this site"), hover explanations on the
  table and in the opened answer, and the searches behind each answer in its details. Left out: Peec's
  web-search share, "most common feature" and features filter.
- **Raqobatchilar (8 Oct), built from Peec's Ranking and Settings › Brands screenshots of 4 Oct; the user has
  not sent corrections for it yet.** Added to the page that existed: a row of five numbers (your place, the
  leader, topics you lead, questions without you, new brands); the brands ChatGPT names that aren't tracked
  can be tracked (while the plan has room) or hidden, like Peec's brand suggestions; a competitor's card
  stops tracking it and its questions open the question's page; a topic opens its questions; hover
  explanations.
- **Review for repeats and three smaller corrections (8 Oct).** The user found some information repetitive and chose all four fixes offered: on Javoblar
  each question is written once over its three answers and the date column is gone; Javoblar's top row
  keeps numbers about the answers only; Raqobatchilar's top row lost "leader" and "new brands" (the blocks
  below say them) and gained the gap to the leader; Manbalar lost the kinds chart and the "your site as a
  source" card added the same day. The rule is in `frontend/CLAUDE.md`, "One place for each number". Also:
  clickable things show the hand cursor and whole rows open on a click ("Clickable rows"), and the up and
  down changes are colored for every brand.
- **Manbalar rebuilt after Peec's Sources › Domains screenshots (8 Oct); the user has not sent corrections
  for it yet.** The page: four numbers, the five most cited sites over the checks beside
  "what changed" (sites used more, less, for the first time), then the Sites / Pages / Gaps card. A site
  anywhere (a table row, the chart's legend, a change, the Overview's and a question's list of sites) opens
  the site's own page, `/sources/[domain]`: its facts, a sentence on what it means for the client with a
  link to the fix that gets it listed, the site and its pages over the checks beside who ChatGPT names when
  it cites the site, then Pages and Answers tabs. An answer opens the chat window, which now follows Peec's
  (two cards in a frame, the assistant's name as a chip on top, sources by page title over address), and
  its bar links to the question's page. Left out of Peec's pages on purpose: "Top" among the movers and the
  kinds chart (the table and the Overview already are those), "retrieved" apart from "cited", hosts, tags,
  URL movers and URL types, and the "Links" list of the chat window (our answers carry citations only). New
  for the backend: page titles on citations and `sourceHistory` in the report.
- **The report rewritten as a standard business report (8 Oct); the user has not sent corrections for it
  yet.** They asked for "a standard, internationally accepted format, very clear, that helps a
  business decide". The public report is now a numbered document: title block, executive summary (where
  the client stands, four findings, three things to do first), key figures against the previous check and
  the strongest competitor, position among the brands, topics won and lost, sources, wrong facts,
  recommendations in order of effect with what is done, method with its limits, definitions, and every
  question as an appendix. It is laid out for A4: "Print or save as PDF" is the browser's print dialog. The
  format's rules are in `frontend/CLAUDE.md`, "The report". Since 10 Oct Hisobotlar lists every week's
  report (see the Hisobotlar entry above).
- **Manbalar laid out like Peec's, with the breadcrumb on every page (8 Oct); the user confirmed it
  ("manbalar is correct").** The user sent Peec's Sources › Domains and a domain's page again:
  "it does not look like ours … page top breadcrumb must also be the same". Every workspace page's top is now
  Peec's: a breadcrumb in plain weight ("Manbalar › Saytlar › 2gis.uz"), the filters in a strip under it, the
  views as tabs in a strip of their own (the rules are in `frontend/CLAUDE.md`, "Page layout"). Manbalar has
  Sites and Pages as its tabs, each with "Overview" (the chart, its legend in a strip), "What changed" (new,
  rising, falling as tabs beside "are you on them?", how the citations split by whether they work for the
  client) and the table with Peec's gap switch; its four numbers are gone (they were on the Overview or belong
  on a site's page). A site's page: Pages and Answers tabs, the facts in a strip across the panel, the chart,
  its pages' movers beside who ChatGPT names there, its pages. In the place of Peec's domain types stands "are
  you on them?": the kinds of sites stay on the Overview (the user chose to keep it that way when asked).
- **Decisions the user made (6 Oct):** visibility is shown in percent, as Peec shows it; a change is green
  when better and red when worse; daily checks are not offered for now, so the day and week views of the
  chart show the same points. Changed on 8 Oct: the up and down changes are colored for every brand, not
  only for the client (competitors' used to stay gray).
- **Landing page speed (6 Oct).** The page went from 501 KB to 347 KB, from 62 graphics layers to 8, and from
  redrawing 60 times a second while idle to resting. The rules that keep it that way are in
  `frontend/CLAUDE.md`, "Keeping the landing page fast". The user looked at the page and confirmed it is fast.
- **Peec pages we leave out for now (6 Oct).**
  - "My website" gets no menu item (the user left the decision to Claude). Most of it (bot visits, sessions,
    conversions, the traffic chart, why bots visit, the responses they got) needs server logs or Google
    Analytics: all of it said "not connected" in our own trial, and a local business can't set that up. The
    rest we already show: "used as a source" on the Overview and Manbalar, the client's cited pages on
    Manbalar, the site checks in the free check and as fixes in Harakatlar. It becomes a page ("Saytim") when
    the full site audit exists.
  - "Brand" (Insights, Perception) is skipped. Insights is already our Overview (the sentence, the numbers,
    the chart, by topic), and what remains compares AI engines, of which we have one. Perception (how ChatGPT
    describes the brand) is on the "Later" list.
- **Backend plan (5–6 Oct):** `backend/PLAN.md`, with the build order, tables, the weekly check step by step,
  how each number is calculated, cost per plan and the open questions.
- **Git:** `main` is on GitHub (Baxa1997/geo-uz) and holds everything above: the Overview branch was merged
  and pushed on 6 Oct, Savollar on 7 Oct, and on 8 Oct Javoblar with the second Savollar correction, then
  Raqobatchilar, then `manbalar-page` (the review for repeats, Manbalar with a page per cited site, the
  report), then `manbalar-correction` (Manbalar and every page's top in Peec's layout); on 10 Oct
  `savollar-correction` (Savollar with all of Peec's Prompts features), then `harakatlar-page` (Harakatlar
  in Peec's Actions layout with its first correction), then `guided-tours` (a tour on every page,
  Harakatlar's second correction, and Savollar's topics column, folded rail and table in Peec's design with
  tags, fact-checking and location), then `hisobotlar-page` (Hisobotlar: this week's report as a cover with
  three decision cards, every week's report with a page of its own and what changed, where the report goes),
  then `hisobotlar-correction` (the report as an official status document with a condition score, Hisobotlar
  opening on the latest condition), then `report-detail-width` (the report fills the panel's width), then
  `settings-and-overview` (Sozlamalar in Peec's layout, the Overview tightened, Savollar and a question's page in
  Peec's design, brands' logos), then `plan-billing-correction` (Tarif's plans four in a row, as Peec's); on 14 Nov `pilot-report`, `pilot-first-run`, `models-and-site`, `backend-first-slice`, then `restyle` (the look of our own, the Uzbek metric names, the icons), then `email-login` (the login by email, wired to the backend); on 15 Nov `own-login-email` (the backend sends the login code itself; Supabase's tables locked) after `first-run-page` (the first run's page, the setup filled in from it, the backend on the server, API calls through the frontend); on 17 Nov `feedback-17-nov` (the user's list of 17 Nov, Manbalar rebuilt, the name Seenova AI and its logo), then `actions-simpler` (Harakatlar made simple, a task for the owner's own AI on every action); on 18 Nov `logo-rounds` (the logo as two rounds), then `wrong-facts-rebuild` (Notoʻgʻri faktlar rebuilt), then `report-pdf` (a real PDF download, no signature lines), then `docs-current` (the docs brought up to date with each other and the code), then `hero-indicator` (the landing page's indicator, the sentence with chips, a smaller headline); on 19 Nov `full-screens` (full-height screens for the first check and the login, the dashboard's buttons filled), then `savollar-simple` (Savollar made simple); on 21 Nov `phase0-wave-object` (Phase 0 of the report spec: the test harness, items 0.1–0.3). Each time the user chose "commit, push" when asked (for Harakatlar: "push everything"). Each page gets its
  own branch, merged when the user says so.

## To do, in order

0. **The platform's first flow (the user's decision, 14 Nov).** It works end to end on the live server since
   16 Nov: login → the website → the business, competitors and questions confirmed → the check on ChatGPT and
   Gemini → the statistics → the project, then checks by plan, the report and the fixes (stages 1–4 of
   `PLAN.md`: built, waiting for the user's look). What is left of the MVP: stage 5 of `PLAN.md`, and on the
   live site the report's PDF (Chromium on the server; the links open at www.seenovai.com since 23 Nov).

1. **Pilots (the user's decision of 14 Nov, put after the platform's flow the same day).** The first real run
   is done, and the prices were set against the measured cost on 15 Nov. Before the first client's report is
   sent: read and correct its draft and fill the contacts. Still unmeasured: the ChatGPT app against the API
   on the same day (the user pastes three answers from the app). Whether to sell 5–10 pilots by hand while the
   platform is built is the user's to decide (`PLAN.md`). Ideas agreed as direction, not built: the app opening
   on "how AI sees you" beside the leader, counts instead of percentages while samples are small, the report's
   look in the app, a category ranking (one measurement serves every business in it), Kazakhstan by hand-made
   Russian pilots.

2. **The other pages, the same way, in the sidebar's order.** Each also gets hover explanations on its table
   headings, figures and marks (`Hint`; done on most data pages, `frontend/CLAUDE.md`, "Explanations on hover"):
   - Javoblar: built and merged (see "Done"); corrections may still come.
   - Raqobatchilar: built and merged (see "Done"); corrections may still come.
   - Manbalar: rebuilt after Peec's Domains screenshots, laid out like Peec's on 8 Oct, confirmed by the
     user and merged (see "Done"). Peec's URLs page was not among the screenshots; our Pages tab stands in.
   - The report: rewritten and merged (see "Done"); corrections may still come.
   - Savollar: laid out like Peec's with all of its Prompts features on 8 Oct and merged on 10 Oct, then its
     topics column, folded rail and table in Peec's design with tags, fact-checking and location, merged the
     same day (see "Done"), then made simple on 18 Nov (see "Done"); corrections may still come.
   - Harakatlar: laid out like Peec's Actions on 10 Oct, corrected twice and merged the same day, then made
     simple on 17 Nov (see "Done"); more corrections may still come. Still to come on it: marks on the chart
     where a fix started and was done (Peec's Impact as a block), once Impact's screenshots arrive.
   - Asked for on 10 Oct, before the Peec trial ends about 11 Oct, in one go: Impact, Settings › Facts (the
     other Settings tabs came the same day and are built). Settings › Company showed Peec's email report: a
     switch per project and "every 2 weeks"; ours stays in Hisobotlar's delivery window. The Fanouts screenshots of 8 Oct need nothing: the question's page already lists the
     searches (decided 6 Oct).
   - Hisobotlar: built and merged on 10 Oct, then rebuilt the same day as a status report with a condition
     score and an official document's look, corrected four times and merged (see "Done"); corrections may
     still come. Peec's Settings › Company (its email report) may still come and change the delivery part.
   - Sozlamalar: built from Peec's Settings screenshots on 10 Oct, on the branch `settings-and-overview`, with the
     Overview tightened, Profil and Tarif then made Peec's, and Savollar with a question's page in Peec's design;
     merged and pushed on 10 Oct (see "Done"); corrections may still come.
   - Notoʻgʻri faktlar: rebuilt on 18 Nov from what AI says about the business, each wrong claim beside the
     truth (see "Done"); corrections may still come. Peec's Settings › Facts screens never came; ours is built
     from the teardown.

   Peec pages that get no page of ours (the user agreed on 6 Oct; Discovery left this list on 8 Oct, when the
   user asked for all of Peec's Prompts features: it is "Find questions" on Savollar):
   - Impact: not a page, a block on Harakatlar (the chart with marks, above).
   - Fanouts: no page of its own; since 7 Oct each question's page lists the searches behind its answers.
   - Ads: no. ChatGPT ads aren't sold here, and Peec has paused the page itself.

3. **Parts that are design only:** the Seenova AI side panel answers every question with a demo reply; Yandex
   and Google's AI answers are marked "tez orada" (Gemini is real since 15 Nov). There is no Telegram bot: the
   backend answers 501 to connecting one, and only the mocks tie a chat at once. Stripe's checkout is live since 7 Dec
   (no real payment yet); Enterprise is switched on by hand (`python -m app.admin plan`),
   and a new project is a trial with Standard's limits. The backend
   doesn't serve suggested questions, Discovery, keywords or members yet (empty answers). On sample data only:
   a past week's report shows the latest answers (the mocks keep one run), and every mock project is on Biznes.
4. **Backend.** Step 0 of `backend/PLAN.md` is done (14 Nov), and stages 1–4 of `PLAN.md` are built (15–16 Nov,
   see "Done"); stage 5 is next. `backend/PLAN.md` keeps nineteen open questions; the cost of an answer (1),
   daily checks (14) and the searches (16) are decided, plan limits (8) mostly, and wrong facts before the
   owner's facts (13) answered by the build of 16 Nov.
5. **Noted during the dashboard review, not scheduled:** saving a chart as a picture (owners forward
   pictures in Telegram), a date-range filter once a client has four or more weeks, an export menu on each
   card, and a "write to us in Telegram" banner for new clients. Also a "Saytim" (my website) page once the
   full site audit exists: every site check with passed and failed (a client sees only the failed ones today,
   as fixes in Harakatlar) and the client's own pages that ChatGPT cites.

## Commands

All from `frontend/`: `npm run dev` (development), `npm run build` then `npm run start` (the real build),
`npm run lint`, `npx tsc --noEmit` (type check).

## Seenova report: source of truth

- The report is built from `seenova-report-spec.md` (at the repository's root; it names a client, so git ignores it and it stays on this computer). If code, old docs or comments conflict with it, the spec wins.
- Current scope is **Phase 0 only** (spec §2). Do not build Phase 1 or Phase 2 features unless I ask. **Asked on 23 Nov 2026** ("Build research + decision page"): the win–loss research (§4.5, `app/research.py`, automated), the decision brief (§4.1) and the newly observed providers in the report (rule 7) were brought forward from Phase 1; the rest of Phase 1 still waits.
- Every number shown in the UI, PDF or Telegram digest must be computed in code from the single data object (spec §10). The LLM must never write a number.
- Never default a missing score to 50. Use N/A (spec §6.3).
- Use the baseline client's first check (spec §3.3) as the test fixture. Acceptance tests are in spec §11.1; they run in `backend/tests/` on that check's data, which stays on this computer (`backend/tests/README.md`). Never write the client's name, its competitors' names or its project's id into a committed file.
- Work on one Phase 0 item at a time. Show me a plan before writing code.
- Decided with the user on 21 Nov 2026, while planning Phase 0: the baseline's scope card shows 20 slots, 15 completed and 5 excluded, with the reason that the free check asks ChatGPT 5 of the 10 questions (nothing failed: only 15 were planned); a Gemini answer that ran no web search counts as completed and says so ("Gemini searched in k of n"); the report surfaces (the report, its Hisobotlar copy, the PDF, the snapshot, the digest, the email) read the single data object in Phase 0, and the 0–100 score goes from everywhere (Hisobotlar's register, the dashboard's project cards, the landing page's sample report, the email too), while the other pages move to the object later.
- Decided with the user on 21 Nov 2026, for item 0.9: a page about a topic is suggested only for a topic with at least 3 answers where competitors are named and the client never (the same 3 answers as spec §6.3's topic ranking). **Changed on 23 Nov 2026** (the user's "Build the full plan", after a free check gave 0 actions): a page is suggested for every topic where the answers name other businesses (tracked or not) and never the client, whatever its number of answers, each action saying how many it stands on; the topic ranking keeps the 3. The 0.4 rule changed the same day: a "get listed" action needs neither a checked route nor a tracked competitor beside the site; a route is still only ever ours or a review's, never the AI's.
- Decided with the user on 21 Nov 2026, after the Phase 0 review (spec §9.3 question 2, the Google Search grounding terms): Google Cloud's Service Specific Terms 20(k) say Grounded Results are shown "only … to the End User who submitted the prompt" and may not be cached, syndicated, resold or analysed (the Gemini API's own terms say the same), so Gemini is paused as an assistant that answers in new checks (`ANSWER_ENGINES=chatgpt` on the server; the free check then asks ChatGPT all 10 questions); past checks stay as they are; the landing page and the plans say Gemini is coming. **Changed on 23 Nov 2026** (the user's "Turn it on now"): Gemini answers again (`ANSWER_ENGINES=chatgpt,gemini`), on EngProgress's Google Cloud account, until Google answers the letter; the free check asks Gemini 10 and ChatGPT 5, and the landing page and the plans name both. Spec §9.3 question 1: Vertex takes the city's coordinates (`latLng`), but its effect was never measured. Also for the close-out: each evidence card says its channel and its place (spec rule 3, §4.13, in the scope card's words, never the word "API"), and the digest's biggest change is counted over the questions asked on the same assistant in both checks, its visibility line saying when the check before was asked another way (spec §4.15, §9.2).
- Decided with the user on 21 Nov 2026, for item 0.8: the Free Snapshot reports today's free check as it is asked (10 questions, Gemini 10 and ChatGPT 5); its call to action is a request button with no price (the price and contacts when the user gives them); the digest is copied by hand from Hisobotlar and the snapshot, and opens the report's email.
- Decided with the user on 21 Nov 2026, for item 0.7: a project without a city is asked from its market's main city (Uzbekistan Tashkent, Kazakhstan Almaty, Kyrgyzstan Bishkek); a project's own city wins; other countries are told the country alone. Gemini on Vertex gets the city's coordinates as its grounding's location (one test call approved and made).
- Decided with the user on 21 Nov 2026, for item 0.6: three runs of each question only for the paid First Audit, started by hand (`--runs 3`); weekly checks stay at one run until prices are set for more (three would cost Standard more than its $39.99). With several runs the PDF prints in full only the questions where the client or a tracked competitor is named, the others by their beginning.
- Decided with the user on 21 Nov 2026, for item 0.5: every buyer answer is printed in full, word for word, in the report's PDF too (its evidence section), not by its beginning.
- Decided with the user on 21 Nov 2026, for item 0.4: a cited site our list, the project and a review don't type is typed by the AI (`automated`) at the end of every live check, and once on the two live projects' latest checks; a route onto a site (which a "get listed" action needs) comes only from our checked seed list or a review by hand, never from the AI.
- Decided with the user on 21 Nov 2026, for item 0.2: with the score gone, each of the report's five areas shows its count and no status (no Weak/Fair/Good, no coloured dot); the client's "used as a source" is spec §6.3's, answers citing its site over answers that cite any site (0 of 7 on the baseline), not over every answer.
