# Pilot report generator

Makes the file behind a pilot report (`/pilots/<slug>` in the frontend) from a brief: the questions customers
ask, asked to ChatGPT with web search, counted, and written up as a draft a person then edits.

It is also step 0 of `../PLAN.md`: every run prints what each answer cost.

## Run it

Python 3.9 or newer, no packages.

```
export OPENAI_API_KEY=...
cd backend/pilot
python3 pilot.py briefs/example.json --to ask     # only ask: see the cost first
python3 pilot.py briefs/example.json              # the rest
```

Then, with the frontend running (`npm run dev` in `frontend/`), open `http://localhost:3000/ru/pilots/<slug>`.
"Print or save as PDF" gives the PDF (Chrome; A4).

`--ask-model` picks the model the report is counted on (default `gpt-6.1-terra`: about $0.044 an answer in Nov 2026;
`gpt-6.1-sol` $0.077, `gpt-6-luna` $0.024). `--also-model <name>` asks the same questions to another model too, and the
report then shows the client's place on each: one answer differs from the next and one model from another, the
pattern over many answers is what holds.

A step whose result is saved is not run or paid for again. `--redo <step>` runs one again; `--overwrite` lets
`build` replace a report's file that exists (it may hold hand edits).

## The brief

`briefs/example.json` shows every field.

- `slug`: the report's address. `language`: the report's language (`ru`, `uz`, `en`).
- `brand`: the client's name, its other spellings (Latin, Cyrillic, short forms: a mention is found by them) and
  website (`domain`), plus `sites` for any other site of its own, such as a school's site beside its group's.
- `category`, `city` (in the report's language), `city_en` (for the search tool's location), `country`, `timezone`.
- `questions`: what customers ask, each `ru` or `uz`. **Never name the client in a question**: the point is whom
  ChatGPT names by itself. The script refuses a brief that does. It adds one direct question about the client by
  itself, kept out of the counts.
- `samples`: how many times each question is asked. Three is the least that says anything; one answer is noise.
- `attributes`: the facts this category is compared on (for a school: programme, price, district; for a clinic:
  services, price, address). Each a `key` in Latin letters and a `label` in the report's language.
- `extraSources`: pages known to mention the client (a catalog card, an article), to check beside the cited ones.
- `contact`: what the last page shows.
- `previous`: for a client's second report and later, the slug of the report before. The new report (under a
  slug of its own, such as `client-2027-02`) then opens with "what changed": the key figures before and now,
  the earlier report's goals against where they stand, who gained and lost, the facts and sources that
  changed. Ask the same questions as before, or the comparison says little.

## The steps

| Step | What it does | Result in `out/<slug>/` |
| --- | --- | --- |
| `ask` | Every question × `samples`, each in a new conversation, web search on, located in the client's city | `raw/*.json` (the full responses) |
| `extract` | A model lists who each answer names and **recommends**, and what it states about each | `answers.json` |
| `names` | One name per business the answers spell differently | `names.json` |
| `sources` | The most cited sites; each cited page is read to see whether it names the client | `sources.json` |
| `site` | The client's own website as text, for the facts check | `site.json` |
| `analyze` | A model drafts the findings, reasons, decisions, plan and limits | `analysis.json` |
| `build` | Puts it together | `frontend/pilots/<slug>.json` |

The numbers are counted by plain code (`steps.aggregate`), never by a model. The model writes sentences.

## Before a report is sent

The draft is a draft. Read every sentence against `answers.json` and fix the report's file by hand:

1. **Recommended or only named** is a judgment (`answers.json`, `recommended`). Check it for the client and the
   leader at least.
2. **Names**: look through `names.json` for two businesses merged into one, or one left in two.
3. **Sources**: `brandListed: null` means the page couldn't be read. Open it.
4. **The analysis**: reasons, decisions and the plan are a model's draft from the evidence. Anything it could not
   know (the client's budget, its real programme) is yours to correct.
5. The kinds of sites come from a short list in `steps.SITE_KINDS`; add the ones that turn up as "other".

## What it does not do yet

Gemini and Yandex; the answers as a person sees them in the
ChatGPT app (this is the API with web search, and the report says so).

## Google's AI Overview: the test of 50 questions (29 Nov 2026)

`aio.py` measures how often Google shows an AI Overview for our buyer questions, searched from Tashkent in Uzbek and
Russian through DataForSEO (report spec §9.3, question 3), before Google's AI Overview becomes an assistant (spec
Phase 2). The questions are exported read-only from the server into `out/aio-questions.json`; the answers and the
summary are written to `out/` (both stay on this computer). `python aio.py --check` checks the location and language
codes (free); `python aio.py` asks them all (live mode, at most $0.004 a question). It needs `DATAFORSEO_LOGIN` and
`DATAFORSEO_PASSWORD` (`ENVIRONMENT.md`). Run on 30 Nov 2026 ($0.166): an AI Overview for 34 of 49 answered (Uzbek 19/24,
Russian 15/25), about 280 words and 10 cited pages each, most of them `google.com/goto` links; a tracked brand named in 19,
the client in 9. A call refused as unverified (40104) or failed on Google's side (40101) is asked again: neither is
charged. The product's version is `backend/app/serp.py`.

## Google's AI Mode: the same 50 questions (5 Dec 2026)

`python aio.py --mode ai_mode` asks the same questions on DataForSEO's Google AI Mode SERP API
(`/serp/google/ai_mode/live/advanced`, $0.004 a live search, $0.0012 in its standard queue; its own language list, Uzbek
and Russian among its 98), from Tashkent, and puts beside each what the AI Overview showed for it on 30 Nov
(`out/aimode-summary.json`). Asked after the user compared us with Peec, which offers AI Mode, and chose "Test Google AI
Mode". Run on 5 Dec 2026 ($0.20): AI Mode answered all 50 (Uzbek 25/25, Russian 25/25, each in its question's
language), the 16 questions with no overview on 30 Nov among them; about 250 words and 4 cited pages an answer, 9 s a
search (an overview takes 40 to 60); a tracked brand named in 20 of 50 (the overview: 19 of its 34), the client itself
in 14 (the overview: 9), more in two of the five projects and fewer in three. The language reader (`written_in`) counts
an answer as Russian from a fifth of its letters Cyrillic: Russian answers full of Latin brand names and Google's marks
are about a third. Not known: how many people in Uzbekistan open AI Mode, a tab of its own, where the AI Overview stands
above every result.
