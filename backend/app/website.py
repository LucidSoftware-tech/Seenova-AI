"""The client's website as AI's crawlers read it, what AI looks for when it names a business in the field, and what to
change (the user, 2 Dec 2026, point 9 of their list: "super useful info for the client about clients website, what can be
done, what can be added, scrapping every page what AI models in search are seeing in websites, how it is actually
recommending their website, what is the important criteria for recommending, what pages are important"; asked, they chose
"Criteria + every page").

Three parts, kept together on the check's run (`runs.website`) and served with the report (`projects.report`):

1. The pages (by rule, no model). Up to `MAX_PAGES` of the client's own pages, the sitemap's first, then the home page's
   links, read the way most AI crawlers read them: plain HTTP, no JavaScript. Each page's title, description, first
   heading, canonical address, noindex, language, structured data (JSON-LD types), words, prices and phone numbers in its
   text, and how many of the check's buyer answers cite it. A page's problems are codes (`ISSUES`), worded by the pages.
2. What AI looks for (the reading model, two calls). From the check's buyer answers, the reasons the assistants give when
   they name a business in this field (each with the businesses it was given for and an answer's words), then, for each
   reason, whether the client's pages state it (with the page's words) and a short section to add where they don't.
   Checked in code before it is kept (report spec rule 2): a quote that isn't word for word in its answer or on its page is
   dropped, and a reason without one goes; a business not named in the answers is dropped; an address not read is dropped;
   a number in a section that isn't on the client's website becomes a blank to fill ("[…]", as `research.blanks`). Every
   reason is labelled `automated` (spec rule 10).
3. What to change, ranked by rule from the two: what stops AI reading the site at all first, then the reasons AI gives that
   the site doesn't state (the most answers first), then the pages' search basics, grouped by problem with their pages.

Run after a project is saved (`fixes.after_creation`) and after every weekly check, after the research; by hand,
`python -m app.admin website <project id>`. The crawl costs nothing; the two reading calls a few cents (Gemini on Vertex,
without Google Search). In replay (`FIRST_RUN_REPLAY`) the pages are read and the model isn't asked.
"""

from __future__ import annotations

import http.client
import json
import re
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from typing import Any, Callable, Dict, List, Optional, Tuple
from urllib.parse import urljoin, urlparse, urlunparse

from . import cache, engines, firstrun, projects
from .config import settings
from .db import Project, Run, SessionLocal, now
from .engines import web
from .firstrun import STR, UZBEK_WORDS, arr, bots_blocked, languages_for, obj
from .research import blanks, found_in

MAX_PAGES = 40
MAX_BYTES = 1_500_000
# What the model reads: each answer's beginning, each page's own text (its menu, header and footer, which every page
# repeats, given once: `web.common_text`), and the whole of either at most. Each page's first 1,600 characters until 5 Dec
# 2026, which on a site with a large menu were the menu alone
ANSWER_CHARS = 1_400
ANSWERS_CHARS = 40_000
PAGE_CHARS = 4_000
SITE_CHARS = 80_000
QUOTE_CHARS = 240
MAX_CRITERIA = 8
CALL_SECONDS = 120
# Under this many words a page shows next to nothing without JavaScript (`firstrun.THIN_WORDS` is the whole site's)
THIN_PAGE_WORDS = 60

# Files that aren't pages
NOT_PAGES = re.compile(r"\.(pdf|jpe?g|png|gif|webp|svg|ico|css|js|json|xml|txt|zip|rar|docx?|xlsx?|pptx?|mp4|mp3|webm|woff2?)$", re.IGNORECASE)
# The pages that carry the facts AI quotes: prices, services, about, contacts, delivery, questions (as `web.FACT_PAGES`)
KEY_PAGES = web.FACT_PAGES
PRICE = re.compile(r"\d[\d\s.,]*\s*(млн|тыс|ming|mln)?\.?\s*(сум|so[ʻ'‘`]?m|uzs|usd|\$|тенге|₸|руб|₽|eur|€)|(\$|€|£|\busd|\beur|\buzs)\s?\d", re.IGNORECASE)
PHONE = re.compile(r"\+?\s*(998|7)[\s(-]*\d{2,3}[\s)-]*\d{3}[\s-]*\d{2}[\s-]*\d{2}|\+\d{1,3}[\s.(-]*\d{1,4}[\s.)-]*\d{2,4}[\s.-]*\d{2,4}|\(\d{3}\)\s?\d{3}[\s.-]\d{4}")

# A page's problems, in the order the pages show them. Worded by the frontend (messages/Website.issues)
ISSUES = ("unreachable", "noindex", "nosnippet", "thin", "wrong_lang", "no_title", "weak_title", "no_description", "short_description", "no_h1", "duplicate_title", "no_schema")
# The languages a page's words are told apart in, and the ones its code may declare
LANGUAGE_CODES = ("uz", "ru", "en")
# The ones that keep AI from reading, quoting or trusting the page at all, before the search basics. `nosnippet` (5 Dec
# 2026): a page that tells Google not to quote it (`nosnippet`, `max-snippet:0`) can't be quoted in its AI Overview
BLOCKING = ("unreachable", "noindex", "nosnippet", "thin")


class _Page(HTMLParser):
    """What a crawler that runs no JavaScript gets from a page: its words, links and head."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.text: List[str] = []
        self.links: List[str] = []
        self.title: List[str] = []
        self.h1: List[List[str]] = []
        self.meta: Dict[str, str] = {}
        self.canonical = ""
        self.lang = ""
        # The page's links to its versions in other languages (`<link rel="alternate" hreflang="ru">`)
        self.hreflang: List[str] = []
        self.schema: List[str] = []
        self._skip = 0
        self._in_title = False
        self._in_h1 = False
        self._json = False
        self._json_text: List[str] = []

    def handle_starttag(self, tag, attrs):
        attributes = {key: value or "" for key, value in attrs}
        if tag == "html":
            self.lang = attributes.get("lang", "")[:12]
        elif tag == "script" and "ld+json" in attributes.get("type", ""):
            self._json, self._json_text = True, []
            self._skip += 1
        elif tag in ("script", "style", "noscript", "svg", "template"):
            self._skip += 1
        elif tag == "title":
            self._in_title = True
        elif tag == "h1":
            self._in_h1 = True
            self.h1.append([])
        elif tag == "a" and attributes.get("href"):
            self.links.append(attributes["href"])
        elif tag == "meta":
            key = (attributes.get("name") or attributes.get("property") or "").lower()
            if key in ("description", "robots", "googlebot", "og:description"):
                self.meta[key] = attributes.get("content", "")
        elif tag == "link" and "canonical" in attributes.get("rel", "").lower():
            self.canonical = attributes.get("href", "")
        elif tag == "link" and "alternate" in attributes.get("rel", "").lower() and attributes.get("hreflang"):
            self.hreflang.append(attributes["hreflang"][:12])

    def handle_endtag(self, tag):
        if tag == "script" and self._json:
            self._json = False
            self._skip = max(0, self._skip - 1)
            self.schema += _types("".join(self._json_text))
        elif tag in ("script", "style", "noscript", "svg", "template"):
            self._skip = max(0, self._skip - 1)
        elif tag == "title":
            self._in_title = False
        elif tag == "h1":
            self._in_h1 = False

    def handle_data(self, data):
        if self._json:
            self._json_text.append(data)
            return
        if self._in_title:
            self.title.append(data)
            return
        if self._skip:
            return
        self.text.append(data)
        if self._in_h1 and self.h1:
            self.h1[-1].append(data)


def _types(source: str) -> List[str]:
    """The `@type`s of a JSON-LD block, nested ones too."""
    try:
        data = json.loads(source)
    except ValueError:
        return re.findall(r'"@type"\s*:\s*"([^"]+)"', source)[:10]
    found: List[str] = []

    def walk(node: Any) -> None:
        if isinstance(node, dict):
            kind = node.get("@type")
            found.extend([kind] if isinstance(kind, str) else [item for item in kind if isinstance(item, str)] if isinstance(kind, list) else [])
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for item in node:
                walk(item)

    walk(data)
    return found[:10]


Fetch = Callable[[str], Optional[Tuple[int, str, str, str]]]


def _get(url: str) -> Optional[Tuple[int, str, str, str]]:
    """A page as a crawler gets it: (status, the address it was served from, its content type, its body). None when the
    site doesn't answer."""
    try:
        request = urllib.request.Request(url, headers={"User-Agent": web.USER_AGENT, "Accept-Language": "ru,uz;q=0.9,en;q=0.8"})
        with web.opener.open(request, timeout=15) as reply:
            body = web.read_body(reply, MAX_BYTES).decode(reply.headers.get_content_charset() or "utf-8", "replace")
            return reply.status, reply.geturl(), reply.headers.get("Content-Type", ""), body
    except urllib.error.HTTPError as error:
        return error.code, url, error.headers.get("Content-Type", "") if error.headers else "", ""
    except (urllib.error.URLError, TimeoutError, ValueError, OSError, http.client.HTTPException):
        return None


def _clean(url: str) -> str:
    """An address without its fragment, query or trailing slash, so one page is read once."""
    parts = urlparse(url)
    return urlunparse((parts.scheme or "https", parts.netloc.lower(), parts.path.rstrip("/") or "/", "", "", ""))


def _key(url: str) -> str:
    """One page whatever the address it is reached by: http or https, with "www." or without (5 Dec 2026: a page cited
    by two such addresses was read and listed twice)."""
    return f"{web.domain_of(url)}{urlparse(url).path.rstrip('/') or '/'}"


def _same_site(url: str, site: str) -> bool:
    return web.domain_of(url) == site


def _declared(page: _Page) -> str:
    """The language the page's code declares (`<html lang>`), as two letters, or ""."""
    return page.lang.split("-")[0].strip().lower()[:2]


def spoken(text: str) -> str:
    """The language a page's words are in: uz, ru, en, or "" when they are too few or too mixed to say. Uzbek by its own
    small words or letters (as many as one word in a hundred), Russian by its Cyrillic, English by neither."""
    words = text.split()
    letters = re.findall(r"[^\W\d_]", text)
    if len(words) < THIN_PAGE_WORDS or not letters:
        return ""
    uzbek = len(re.findall(UZBEK_WORDS, text, re.IGNORECASE)) + len(re.findall(r"[ўқғҳЎҚҒҲ]", text))
    cyrillic = sum(1 for letter in letters if "Ѐ" <= letter <= "ӿ") / len(letters)
    if uzbek >= max(5, len(words) // 100):
        return "uz"
    if cyrillic > 0.6:
        return "ru"
    if cyrillic < 0.1 and uzbek < 3:
        return "en"
    return ""


def _language(page: _Page, text: str) -> str:
    """The page's language: what its words show, else what its code declares (uz, ru, en, or ""). Its words first since
    6 Dec 2026: the user's own platform declares English on its Russian and Uzbek pages, and the report listed all 40
    as English."""
    found = spoken(text)
    if found:
        return found
    declared = _declared(page)
    return declared if declared in LANGUAGE_CODES else ""


def read_page(url: str, fetch: Fetch = _get) -> Dict[str, Any]:
    """One page as AI's crawlers read it, with its text (`text`, kept only while the check is analysed)."""
    got = fetch(url)
    if got is None:
        return {"url": url, "status": 0, "issues": ["unreachable"], "text": "", "links": []}
    status, final, kind, body = got
    page: Dict[str, Any] = {"url": _clean(final), "status": status}
    if status >= 400 or (kind and "html" not in kind):
        return {**page, "issues": ["unreachable"] if status >= 400 else [], "text": "", "links": [], "notHtml": status < 400}
    parser = _Page()
    try:
        parser.feed(body)
    except Exception:  # a page broken enough to stop the parser reads as nothing
        pass
    pieces = [" ".join(chunk.split()) for chunk in parser.text if chunk.strip()]
    text = " ".join(pieces)
    title = " ".join(" ".join(parser.title).split())
    description = " ".join((parser.meta.get("description") or "").split())
    headings = [" ".join(" ".join(chunks).split()) for chunks in parser.h1]
    words = len(text.split())
    # The page's rules for robots, its own and Google's (`googlebot`)
    robots_meta = f"{parser.meta.get('robots') or ''} {parser.meta.get('googlebot') or ''}".lower()
    page.update(
        {
            "title": title[:200],
            "description": description[:320],
            "h1": next((heading for heading in headings if heading), "")[:200],
            "h1Count": sum(1 for heading in headings if heading),
            "canonical": urljoin(final, parser.canonical) if parser.canonical else "",
            "noindex": "noindex" in robots_meta,
            "nosnippet": "nosnippet" in robots_meta or bool(re.search(r"max-snippet\s*:\s*0(?!\d)", robots_meta)),
            "lang": _language(parser, text),
            # What its code says it is in, and whether it links to its versions in other languages
            "declared": _declared(parser),
            "hreflang": bool(parser.hreflang),
            "schema": sorted(set(parser.schema))[:8],
            "words": words,
            "prices": bool(PRICE.search(text)),
            "phones": bool(PHONE.search(text)),
            "text": text,
            "pieces": pieces,
            "links": [urljoin(final, href) for href in parser.links if not href.startswith(("#", "mailto:", "tel:", "javascript:"))],
        }
    )
    page["issues"] = page_issues(page)
    return page


def page_issues(page: Dict[str, Any]) -> List[str]:
    """A read page's problems, by rule: the ones that keep AI from reading it, then the search basics."""
    issues: List[str] = []
    if page.get("noindex"):
        issues.append("noindex")
    if page.get("nosnippet"):
        issues.append("nosnippet")
    if page.get("words", 0) < THIN_PAGE_WORDS:
        issues.append("thin")
    # Its code declares another language than its words are in: search engines and AI take the page for that one
    if page.get("declared") in LANGUAGE_CODES and page.get("lang") in LANGUAGE_CODES and page["declared"] != page["lang"]:
        issues.append("wrong_lang")
    title = page.get("title") or ""
    if not title:
        issues.append("no_title")
    elif len(title) < 15 or len(title) > 70:
        issues.append("weak_title")
    description = page.get("description") or ""
    if not description:
        issues.append("no_description")
    elif len(description) < 50:
        issues.append("short_description")
    if not page.get("h1"):
        issues.append("no_h1")
    if not page.get("schema"):
        issues.append("no_schema")
    return issues


def _sitemap_urls(root: str, fetch: Fetch, robots: str) -> List[str]:
    """The addresses a site's sitemap lists (the one robots.txt names, else /sitemap.xml), a sitemap index's first three
    sitemaps followed."""
    named = re.findall(r"^\s*sitemap\s*:\s*(\S+)", robots or "", re.IGNORECASE | re.MULTILINE)
    found: List[str] = []
    queue = (named or [f"{root}/sitemap.xml"])[:2]
    followed = 0
    while queue and followed < 4:
        got = fetch(queue.pop(0))
        followed += 1
        if not got or got[0] >= 400:
            continue
        locations = re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", got[3], re.IGNORECASE)
        if re.search(r"<sitemapindex", got[3], re.IGNORECASE):
            queue += locations[:3]
        else:
            found += locations
    return found


def crawl(domain: str, cited: Optional[List[str]] = None, fetch: Fetch = _get, limit: int = MAX_PAGES) -> Dict[str, Any]:
    """Up to `limit` of a website's own pages, as AI's crawlers read them. The home page first, then the pages the
    check's answers cited, the pages that carry facts (prices, services, contacts), the rest of the sitemap and the
    home page's links, shortest addresses first. Returns the site's facts and its pages, each with its text."""
    root = f"https://{web.domain_of(domain)}"
    home = read_page(root, fetch)
    site = web.domain_of(home["url"]) if home.get("status") else web.domain_of(domain)
    base = f"https://{urlparse(home['url']).netloc or site}"
    robots_got = fetch(f"{base}/robots.txt")
    robots = robots_got[3] if robots_got and robots_got[0] < 400 else ""
    llms_got = fetch(f"{base}/llms.txt")
    sitemap = _sitemap_urls(base, fetch, robots)
    candidates: Dict[str, int] = {}
    keys: Dict[str, str] = {_key(home["url"]): home["url"]}

    def offer(url: str, rank: int) -> None:
        clean = _clean(url)
        if not _same_site(clean, site) or NOT_PAGES.search(urlparse(clean).path):
            return
        clean = keys.setdefault(_key(clean), clean)
        if clean != home["url"]:
            candidates[clean] = min(rank, candidates.get(clean, rank))

    for url in cited or []:
        offer(url, 0)
    for url in sitemap + home.get("links", []):
        offer(url, 1 if KEY_PAGES.search(urlparse(url).path) else 2)
    ordered = sorted(candidates, key=lambda url: (candidates[url], urlparse(url).path.count("/"), len(url)))[: max(0, limit - 1)]
    with ThreadPoolExecutor(max_workers=8) as pool:
        inner = list(pool.map(lambda url: read_page(url, fetch), ordered))
    pages, seen = [], set()
    for page in [home] + inner:
        if _key(page["url"]) in seen or page.get("notHtml"):
            continue
        seen.add(_key(page["url"]))
        pages.append(page)
    # The text every page repeats (its menu, header and footer) apart from each page's own (`web.common_text`)
    common, own = web.common_text([page.get("pieces") or [] for page in pages], [page.get("lang") or web.language_of(page["url"], page.get("pieces") or []) for page in pages])
    for page, pieces in zip(pages, own):
        page["own"] = " ".join(pieces)
    # A title shared by several pages: AI can't tell them apart from it
    titles: Dict[str, int] = {}
    for page in pages:
        if page.get("title"):
            titles[page["title"].casefold()] = titles.get(page["title"].casefold(), 0) + 1
    for page in pages:
        if page.get("title") and titles[page["title"].casefold()] > 1 and "duplicate_title" not in page["issues"]:
            page["issues"].append("duplicate_title")
        page["issues"] = [issue for issue in ISSUES if issue in page["issues"]]
    return {
        "site": site,
        "home": home["url"],
        "botsBlocked": bots_blocked(robots),
        "robots": bool(robots),
        "sitemap": len(sitemap),
        "llmsTxt": bool(llms_got and llms_got[0] < 400 and llms_got[3].strip() and not llms_got[3].lstrip().startswith("<")),
        "common": web.site_wide(common),
        "pages": pages,
    }


# A check's research and its website reading both read the client's website, one after the other: the second takes the
# first's reading (`crawl_kept`) rather than asking the site for its 40 pages again
KEPT_SECONDS = 900
_kept: Dict[str, Tuple[float, Dict[str, Any]]] = {}
_kept_lock = threading.Lock()


def crawl_kept(domain: str, cited: Optional[List[str]] = None, fetch: Fetch = _get) -> Dict[str, Any]:
    """`crawl`, or its reading of this site within the last `KEPT_SECONDS`. Each page a copy, as the callers trim them."""
    key = web.domain_of(domain)
    with _kept_lock:
        found = _kept.get(key)
    if found is None or time.monotonic() - found[0] > KEPT_SECONDS or fetch is not _get:
        audit = crawl(domain, cited, fetch)
        if fetch is _get:
            with _kept_lock:
                # Only the last quarter of an hour's readings are kept: a server reads one site after another
                for old in [site for site, (at, _) in _kept.items() if time.monotonic() - at > KEPT_SECONDS]:
                    del _kept[old]
                _kept[key] = (time.monotonic(), audit)
    else:
        audit = found[1]
    return {**audit, "pages": [dict(page) for page in audit["pages"]]}


def kept_page(url: str) -> Optional[str]:
    """A page's own words (its menu and footer apart) from a reading `crawl_kept` holds, when one has the page: a brief
    reworking the page reads them (5 Dec 2026)."""
    with _kept_lock:
        audits = [audit for at, audit in _kept.values() if time.monotonic() - at <= KEPT_SECONDS]
    key = _key(url)
    for audit in audits:
        for page in audit["pages"]:
            if _key(page["url"]) == key and (page.get("own") or page.get("text")):
                return page.get("own") or page.get("text")
    return None


# --- what AI looks for -------------------------------------------------------------------------------------

CRITERIA_RULES = """You read the answers AI assistants gave buyers who asked which business to choose in one field, and list the reasons the assistants give when they name or recommend a business: what AI looks for. Your words go into a report for the owner of one business in this field.

Give up to 8 criteria, the most common first. A criterion is a quality or a fact that answers use to pick a business (for a school: "native-speaking teachers", "IELTS results published"; for a shop: "original products with certificates", "delivery across Uzbekistan", "prices shown on the site"). For each:
- name: the criterion in at most 6 words, three times: uz in Uzbek in Latin script, ru in Russian, en in English. Never a number.
- why: one sentence on how the answers use it, three times (uz, ru, en). Never a number.
- answer: the id of one answer that uses it (such as "A3").
- quote: that answer's own words that show it, copied word for word (at most 200 characters).
- answers: the ids of every answer that uses it.
- businesses: the businesses those answers name with it, written as the answers write them.

Only criteria the answers really use, each with a quote. Copy quotes exactly. Never invent a criterion, a business or a quote."""

CRITERIA_SCHEMA = obj(criteria=arr(obj(name=obj(uz=STR, ru=STR, en=STR), why=obj(uz=STR, ru=STR, en=STR), answer=STR, quote=STR, answers=arr(STR), businesses=arr(STR))))

CHECK_RULES = """You check one business's website against the criteria AI assistants use when they pick a business in its field. The website's pages are given as text, each headed by its address in square brackets, as AI's crawlers read them (no JavaScript). The part headed [every page] is the menu, header and footer that every page shows, given once; each page after it is its own text.

For each criterion, by its number:
- status: "stated" when the website states it clearly, "missing" when it doesn't.
- url: the address (from the square brackets) of the page that states it best, or "" when missing. For a criterion stated only in [every page], the first page's address.
- quote: the page's own words that state it, copied word for word (at most 200 characters), or "" when missing.
- page: where the business should state it when missing or weak: one of the addresses in square brackets, or "" for a new page.
- fix: when missing, 2 to 4 sentences the business could put on that page, in {language}, about the criterion. Use only what the website itself shows about the business. The website doesn't say the business meets the criterion, so never claim it does: put the claim itself in square brackets for the owner to confirm or remove, such as [we use the official Cambridge practice tests] or [original products with certificates from the brands], and every fact the website doesn't give (a price, a number, a period, a name) as a blank, such as [delivery time]. "" when stated.

Copy quotes exactly as they are written. Never invent a fact, never claim something about the business its website doesn't show, never write a number that isn't on the website."""

CHECK_SCHEMA = obj(criteria=arr(obj(number=STR, status=STR, url=STR, quote=STR, page=STR, fix=STR)))
LANGUAGE_NAMES = {"uz": "Uzbek in Latin script", "ru": "Russian", "en": "English"}
LANGUAGES = ("uz", "ru", "en")
NUMBER = re.compile(r"\d")


def _answers_of(report: Dict[str, Any]) -> List[Dict[str, Any]]:
    """The check's buyer answers that name some business, numbered A1, A2… for the model, each with its question."""
    rows: List[Dict[str, Any]] = []
    for result in report["prompts"]:
        for answer in result["answers"]:
            if not answer["mentions"] and not answer.get("others"):
                continue
            rows.append({"id": f"A{len(rows) + 1}", "promptId": result["prompt"]["id"], "question": result["prompt"]["text"], "engine": answer.get("engine") or "", "text": answer["text"]})
    return rows


def _three(value: Any, limit: int) -> Optional[Dict[str, str]]:
    """A text the model wrote in uz, ru and en, each kept only without a figure; None when one is missing."""
    if not isinstance(value, dict):
        return None
    words = {language: " ".join(str(value.get(language) or "").split())[:limit] for language in LANGUAGES}
    return words if all(words.values()) and not any(NUMBER.search(word) for word in words.values()) else None


def criteria_of(answers: List[Dict[str, Any]]) -> Tuple[List[Dict[str, Any]], float]:
    """What AI looks for in the field, from the check's answers; every criterion with an answer's words, checked."""
    if not answers:
        return [], 0.0
    content, used = [], 0
    for answer in answers:
        block = f"[{answer['id']}] Question: {answer['question']}\n{answer['text'][:ANSWER_CHARS]}"
        if used + len(block) > ANSWERS_CHARS:
            break
        content.append(block)
        used += len(block)
    read, usd = engines.read(CRITERIA_RULES, "\n\n".join(content), "website_criteria", CRITERIA_SCHEMA, CALL_SECONDS)
    by_id = {answer["id"]: answer for answer in answers}
    criteria: List[Dict[str, Any]] = []
    for item in (read.get("criteria") or [])[: MAX_CRITERIA + 4]:
        name, why = _three(item.get("name"), 80), _three(item.get("why"), 240)
        answer = by_id.get(str(item.get("answer") or "").strip())
        quote = " ".join(str(item.get("quote") or "").split())[:QUOTE_CHARS]
        # No answer's own words, no criterion (spec rule 9: no evidence means no action)
        if not (name and why and answer and found_in(quote, answer["text"])):
            continue
        ids = [one for one in dict.fromkeys(str(value).strip() for value in item.get("answers") or []) if one in by_id] or [answer["id"]]
        if answer["id"] not in ids:
            ids.insert(0, answer["id"])
        texts = " ".join(by_id[one]["text"] for one in ids)
        # Each business once, however the model spelt it (in capitals or not, with brackets or without: 5 Dec 2026), as the
        # answers name it
        named: Dict[str, str] = {}
        for value in item.get("businesses") or []:
            name_ = " ".join(str(value).split())[:80]
            if name_ and name_.casefold() in texts.casefold():
                named.setdefault(re.sub(r"[\W_]", "", name_.casefold()), name_)
        businesses = list(named.values())[:6]
        criteria.append(
            {
                "name": name,
                "why": why,
                "quote": quote,
                "answer": {"promptId": answer["promptId"], "question": answer["question"], "engine": answer["engine"]},
                "answers": len(ids),
                "businesses": businesses,
                "review": "automated",
            }
        )
    return criteria[:MAX_CRITERIA], usd


EVERY_PAGE = "every page"


def check_site(criteria: List[Dict[str, Any]], pages: List[Dict[str, Any]], language: str, common: str = "") -> float:
    """Whether the client's pages state each criterion, with the page's words, and a section to add where they don't.
    `common`: the text every page repeats (`crawl`), given once before the pages' own text. Fills each criterion's
    `client`; returns the call's cost."""
    readable = [page for page in pages if page.get("text")]
    if not criteria:
        return 0.0
    if not readable:
        for criterion in criteria:
            criterion["client"] = {"status": "unread"}
        return 0.0
    site = [f"[{EVERY_PAGE}]\n{common}"] if common else []
    used = len(common)
    for page in readable:
        # A page's own text; a page whose every word is the site's menu and footer has nothing of its own to give
        own = page["own"] if "own" in page else page["text"]
        if not own:
            continue
        block = f"[{page['url']}]\n{own[:PAGE_CHARS]}"
        if used + len(block) > SITE_CHARS:
            break
        site.append(block)
        used += len(block)
    text = "\n\n".join(site)
    listed = "\n".join(f"{number}. {criterion['name']['en']}: {criterion['why']['en']}" for number, criterion in enumerate(criteria, 1))
    rules = CHECK_RULES.replace("{language}", LANGUAGE_NAMES.get(language, "Russian"))
    read, usd = engines.read(rules, f"Criteria:\n{listed}\n\nThe website:\n<<<\n{text}\n>>>", "website_check", CHECK_SCHEMA, CALL_SECONDS)
    addresses = {page["url"] for page in readable}
    pages_text = {page["url"]: page["text"] for page in readable}
    by_number = {str(item.get("number") or "").strip().rstrip("."): item for item in read.get("criteria") or []}
    for number, criterion in enumerate(criteria, 1):
        item = by_number.get(str(number)) or {}
        url, quote = str(item.get("url") or ""), " ".join(str(item.get("quote") or "").split())[:QUOTE_CHARS]
        # "Stated" only with the page's own words on a page we read; otherwise it wasn't found on the pages read
        if str(item.get("status")) == "stated" and url in addresses and found_in(quote, pages_text[url]):
            criterion["client"] = {"status": "stated", "url": url, "quote": quote}
            continue
        page = str(item.get("page") or "")
        fix = blanks(" ".join(str(item.get("fix") or "").split()), text)[:700]
        criterion["client"] = {"status": "missing", "page": page if page in addresses else None, "fix": fix or None}
    return usd


# --- what to change --------------------------------------------------------------------------------------


def changes(audit: Dict[str, Any]) -> List[Dict[str, Any]]:
    """What to change, most effect first, by rule: what stops AI reading the site at all, then the reasons AI gives that
    the site doesn't state (most answers first), then the pages' problems grouped, the key pages' first."""
    pages = audit["pages"]
    found: List[Dict[str, Any]] = []
    # Pages that opened and gave words (the text itself isn't kept after the analysis)
    readable = [page for page in pages if 0 < page.get("status", 0) < 400 and page.get("words")]
    if audit.get("botsBlocked"):
        found.append({"kind": "technical", "code": "bots_blocked", "impact": "high", "pages": []})
    if pages and sum(page.get("words", 0) for page in pages) < 150:
        found.append({"kind": "technical", "code": "js_only", "impact": "high", "pages": [page["url"] for page in pages[:5]]})
    for code in BLOCKING:
        hit = [page["url"] for page in pages if code in page["issues"]]
        # Thin pages are the whole site's problem when the site reads as empty (js_only above)
        if hit and not (code == "thin" and any(change["code"] == "js_only" for change in found)):
            found.append({"kind": "technical", "code": code, "impact": "high" if code != "thin" or len(hit) > 2 else "medium", "pages": hit})
    criteria = sorted(enumerate(audit.get("criteria") or []), key=lambda pair: -pair[1]["answers"])
    for index, criterion in criteria:
        if (criterion.get("client") or {}).get("status") == "missing":
            found.append({"kind": "content", "code": "criterion", "impact": "high" if criterion["answers"] >= 2 else "medium", "criterion": index, "pages": [criterion["client"]["page"]] if criterion["client"].get("page") else []})
    if readable and not any("price" in " ".join(page.get("schema", [])).lower() or page.get("prices") for page in readable):
        found.append({"kind": "content", "code": "no_prices", "impact": "medium", "pages": []})
    if not audit.get("sitemap"):
        found.append({"kind": "seo", "code": "no_sitemap", "impact": "medium", "pages": []})
    for code in ("wrong_lang", "no_title", "weak_title", "no_description", "short_description", "no_h1", "duplicate_title", "no_schema"):
        hit = [page for page in readable if code in page["issues"]]
        if not hit:
            continue
        # The key pages (home, prices, services, contacts) first: they are what AI cites
        hit.sort(key=lambda page: (page["url"] != audit["home"], not KEY_PAGES.search(urlparse(page["url"]).path), -page.get("cited", 0)))
        impact = "medium" if code in ("wrong_lang", "no_title", "no_schema", "no_h1") or hit[0]["url"] == audit["home"] else "low"
        found.append({"kind": "seo", "code": code, "impact": impact, "pages": [page["url"] for page in hit]})
    # Pages in two languages or more, and none links to its versions in the others (6 Dec 2026)
    if len({page.get("lang") for page in readable if page.get("lang") in LANGUAGE_CODES}) > 1 and not any(page.get("hreflang") for page in readable):
        found.append({"kind": "seo", "code": "no_hreflang", "impact": "medium", "pages": []})
    if not audit.get("llmsTxt"):
        found.append({"kind": "seo", "code": "no_llms_txt", "impact": "low", "pages": []})
    order = {"high": 0, "medium": 1, "low": 2}
    return sorted(found, key=lambda change: order[change["impact"]])


def _cited_pages(report: Dict[str, Any], site: str) -> Dict[str, int]:
    """The client's own pages the check's buyer answers cite, with how many answers cite each."""
    counted: Dict[str, int] = {}
    for result in report["prompts"]:
        for answer in result["answers"]:
            for url in {_clean(citation["url"]) for citation in answer["citations"] if web.domain_of(citation["url"]) == site}:
                counted[url] = counted.get(url, 0) + 1
    return counted


# Types of structured data that say who the business is, as the first check's site checks read them
BUSINESS_TYPES = {"LocalBusiness", "Organization", "School", "EducationalOrganization", "MedicalClinic", "Dentist", "Restaurant", "Store", "Hotel"}


def site_checks_of(audit: Dict[str, Any], languages: List[str], fetch: Fetch = _get) -> Optional[List[Dict[str, Any]]]:
    """The first check's yes-or-no site checks (`firstrun.site_checks`, the ones its actions come from) judged again on
    every page this reading read, its home page's code, robots.txt, sitemap and llms.txt fetched again, and a page's
    structured data counted on any page. 6 Dec 2026 (the user's "Make it all true"): the first check reads a few pages,
    and nothing judged its checks again, so the user's own platform kept "No prices were found on your site" and "Add a
    page of questions and answers" while its pricing page states both. None when no page gave words."""
    pages = [{"url": page["url"], "text": page.get("text") or ""} for page in audit["pages"] if page.get("text")]
    if not pages:
        return None
    root = f"https://{web.domain_of(pages[0]['url'])}"

    def body(url: str) -> Optional[str]:
        got = fetch(url)
        return got[3] if got and got[0] < 400 else None

    with ThreadPoolExecutor(max_workers=4) as pool:
        html, robots, sitemap, llms = pool.map(body, [pages[0]["url"], f"{root}/robots.txt", f"{root}/sitemap.xml", f"{root}/llms.txt"])
    checks = firstrun.site_checks(pages, html, robots, sitemap, llms, languages)
    types = {kind for page in audit["pages"] for kind in page.get("schema") or []}
    for check in checks:
        if check["check"] == "no_faq" and "FAQPage" in types:
            check["passed"] = True
        elif check["check"] == "no_business_markup" and types & BUSINESS_TYPES:
            check["passed"] = True
    return checks


def _crawled(project_id: str, run_id: str, fetch: Fetch) -> Optional[Tuple[Dict[str, Any], List[str], Dict[str, Any], str, Dict[str, Any]]]:
    """A check's report, its market's languages, the client's website read (each page with the answers citing it) with
    the text every page repeats taken apart, and what the check kept of the website before; None when it is gone."""
    with SessionLocal() as db:
        project, run = db.get(Project, project_id), db.get(Run, run_id)
        if project is None or run is None:
            return None
        own = next(brand for brand in projects.brands_of(db, project_id) if brand.own)
        report = projects.report(db, project, run_id=run_id)
        market = languages_for(project.country or "UZ")
        domain = own.domain
        before = dict(run.website or {})
    cited = _cited_pages(report, web.domain_of(domain))
    audit = crawl_kept(domain, list(cited), fetch)
    by_key: Dict[str, int] = {}
    for url, count in cited.items():
        by_key[_key(url)] = by_key.get(_key(url), 0) + count
    for page in audit["pages"]:
        page["cited"] = by_key.get(_key(page["url"]), 0)
    common = audit.pop("common", "")
    return report, market, audit, common, before


def _keep(project_id: str, run_id: str, kept: Dict[str, Any], checks: Optional[List[Dict[str, Any]]], cost: float) -> bool:
    """The website's reading on its check, and the project's site checks judged again on it; False when either is gone."""
    with SessionLocal() as db:
        project, run = db.get(Project, project_id), db.get(Run, run_id)
        if project is None or run is None:
            return False
        run.website = kept
        run.cost_usd = round((run.cost_usd or 0.0) + cost, 4)
        if checks:
            project.site_checks = checks
        db.commit()
    # The pages keep a report until the project changes: this check's report has changed
    cache.touch(project_id)
    return True


def analyse(project_id: str, run_id: str, fetch: Fetch = _get) -> Optional[Dict[str, Any]]:
    """Reads the client's website, finds what AI looks for and checks the site against it, and keeps it all on the run,
    the project's site checks judged again on every page read (`site_checks_of`). Returns what was kept; None when the
    check or the project is gone. Never raises: a background step."""
    try:
        found = _crawled(project_id, run_id, fetch)
        if found is None:
            return None
        report, market, audit, common, _ = found
        language = market[0]
        criteria, cost, status = [], 0.0, "skipped"
        if not settings.first_run_replay:
            try:
                criteria, cost = criteria_of(_answers_of(report))
                cost += check_site(criteria, audit["pages"], language, common)
                status = "done"
            except engines.EngineError as error:
                status = "failed"
                print(f"website: project {project_id}: the criteria weren't read: {error}")
        audit["criteria"] = criteria
        # done (the model was asked, whatever it found), failed, or skipped (a replay asks no model)
        audit["criteriaStatus"] = status
        audit["changes"] = changes(audit)
        checks = site_checks_of(audit, market, fetch)
        for page in audit["pages"]:
            for kept_only_here in ("text", "pieces", "own", "links", "notHtml"):
                page.pop(kept_only_here, None)
        kept = {"at": now().isoformat(), "model": engines.settings.read_model if criteria else None, "cost": round(cost, 4), **audit}
        if not _keep(project_id, run_id, kept, checks, cost):
            return None
        print(f"website: project {project_id}, {len(audit['pages'])} pages, {len(criteria)} criteria, {len(audit['changes'])} changes, ${cost:.4f}")
        return kept
    except Exception as error:  # a background step: it must not die silently, nor take the check with it
        print(f"website: project {project_id} failed: {error!r}")
        return None


def recheck(project_id: str, run_id: str, fetch: Fetch = _get) -> Optional[Dict[str, Any]]:
    """The website read again by rule alone, no model asked (6 Dec 2026, for a check read before a rule changed): its
    pages, their problems and what to change, and the project's site checks judged again on every page read. What AI
    looks for and whether the site says it, the model's reading, stays as the check kept it. Returns what was kept; None
    when the check, its project or its website reading is gone. The caller brings the plan in line (`fixes.sync`)."""
    found = _crawled(project_id, run_id, fetch)
    if found is None or not found[4]:
        return None
    _, market, audit, _, before = found
    audit["criteria"] = before.get("criteria") or []
    audit["criteriaStatus"] = before.get("criteriaStatus") or "skipped"
    audit["changes"] = changes(audit)
    checks = site_checks_of(audit, market, fetch)
    for page in audit["pages"]:
        for kept_only_here in ("text", "pieces", "own", "links", "notHtml"):
            page.pop(kept_only_here, None)
    kept = {**before, **audit, "rechecked": now().isoformat()}
    return kept if _keep(project_id, run_id, kept, checks, 0.0) else None
