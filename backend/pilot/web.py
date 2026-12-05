"""Reading a web page as text: the pages ChatGPT cites, and the client's own website."""

from __future__ import annotations

import http.client
import re
import urllib.error
import urllib.request
from html.parser import HTMLParser
from typing import Dict, List, Optional, Tuple
from urllib.parse import urljoin, urlparse

MAX_BYTES = 2_000_000
# A plain browser's name: some sites answer nothing to an unknown client. No contact details in it.
USER_AGENT = "Mozilla/5.0 (compatible; visibility-report/1.0)"


class _Text(HTMLParser):
    """Keeps the words a visitor reads and the links, drops scripts and styles."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.chunks: List[str] = []
        self.links: List[Tuple[str, str]] = []
        self._skip = 0
        self._href: Optional[str] = None
        self._label: List[str] = []

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "noscript", "svg"):
            self._skip += 1
        elif tag == "a":
            self._href, self._label = dict(attrs).get("href"), []

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript", "svg"):
            self._skip = max(0, self._skip - 1)
        elif tag == "a" and self._href:
            self.links.append((self._href, " ".join(self._label).strip()))
            self._href = None

    def handle_data(self, data):
        if self._skip:
            return
        self.chunks.append(data)
        if self._href:
            self._label.append(data)


def domain_of(url: str) -> str:
    parsed = urlparse(url if "//" in url else f"https://{url}")
    host = parsed.netloc.lower()
    host = host[4:] if host.startswith("www.") else host
    # Google's own pages about a business: its panel (`/searchviewer`, a Google Knowledge Graph id, which Google's AI
    # Overview cites; seen 5 Dec 2026) and Google Maps (`/maps`) are its Google Business Profile, a listing on Google
    # Maps, not Google's search
    if host == "google.com" and parsed.path.startswith(("/searchviewer", "/maps")):
        return "maps.google.com"
    return host


class _Redirects(urllib.request.HTTPRedirectHandler):
    """Python before 3.11 doesn't follow a 308, which is how Vercel sends "example.com" on to "www.example.com":
    such a site read as unreadable (seen 16 Nov 2026). Followed here like a 307."""

    def http_error_308(self, req, fp, code, msg, headers):  # type: ignore[no-untyped-def]
        return self.http_error_302(req, fp, 307, msg, headers)


opener = urllib.request.build_opener(_Redirects())


def fetch(url: str, timeout: int = 20) -> Optional[Tuple[str, List[Tuple[str, str]], str]]:
    """The page's text, its links (address, label) and the address it was finally served from. None when it can't be read."""
    got = fetch_pieces(url, timeout)
    if got is None:
        return None
    pieces, links, final = got
    return " ".join(pieces), links, final


def read_body(reply, limit: int) -> bytes:  # type: ignore[no-untyped-def]
    """A reply's body, at most `limit` bytes. A page the site breaks off before its end is read as far as it came
    (5 Dec 2026: 747 KB of a page cited by AI, which stopped a check's research, website reading and plan)."""
    try:
        return reply.read(limit)
    except http.client.IncompleteRead as error:
        return error.partial[:limit]


def fetch_pieces(url: str, timeout: int = 20) -> Optional[Tuple[List[str], List[Tuple[str, str]], str]]:
    """As `fetch`, the page's text as its pieces: each run of words between two tags, in the page's order, its spaces
    made single (a menu item, a heading, a paragraph's sentence), so a site's repeated pieces can be found
    (`common_text`)."""
    if "//" not in url:
        url = f"https://{url}"
    if urlparse(url).scheme not in ("http", "https"):
        return None
    try:
        request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept-Language": "ru,uz;q=0.9,en;q=0.8"})
        with opener.open(request, timeout=timeout) as reply:
            if "html" not in reply.headers.get("Content-Type", "html"):
                return None
            raw = read_body(reply, MAX_BYTES)
            charset = reply.headers.get_content_charset() or "utf-8"
            final = reply.geturl()
    except (urllib.error.URLError, TimeoutError, ValueError, OSError, http.client.HTTPException):
        return None
    parser = _Text()
    try:
        parser.feed(raw.decode(charset, "replace"))
    except Exception:  # a page broken enough to stop the parser counts as unreadable
        return None
    pieces = [" ".join(chunk.split()) for chunk in parser.chunks if chunk.strip()]
    links = [(urljoin(final, href), label) for href, label in parser.links if href and not href.startswith(("#", "mailto:", "tel:", "javascript:"))]
    return pieces, links, final


# A site's menu, header and footer stand on every page (5 Dec 2026: on a clinic's website each page began with the same
# 4,500 characters of menu, the clinic's own words further down, so a model given each page's beginning read the menu 38
# times and found none of them). Taken out of each page and kept once (`common_text`, `site_wide`)
COMMON_LEAST = 3
COMMON_RUN_PIECES = 3
COMMON_RUN_CHARS = 60
COMMON_CHARS = 4_000
COMMON_HEAD = 1_500


def _repeated(pages: List[List[str]]) -> set:
    """The pieces that stand on at least half these pages, and on 3 at least."""
    if len(pages) < COMMON_LEAST:
        return set()
    on: Dict[str, int] = {}
    for page in pages:
        for piece in set(page):
            on[piece] = on.get(piece, 0) + 1
    least = max(COMMON_LEAST, (len(pages) + 1) // 2)
    return {piece for piece, count in on.items() if count >= least}


def common_text(pages: List[List[str]], groups: Optional[List[str]] = None) -> Tuple[List[str], List[List[str]]]:
    """A site's repeated text taken out of its pages: the first page's repeated text (its menu, header and footer), once,
    and each page's own pieces. A piece repeats when it stands on at least half the pages, and on 3 at least, or on half
    the pages of its own group (`groups`, each page's language: a site in Russian, Uzbek and English has a menu in each,
    every one on a third of the pages). It goes from a page only in a run of repeated pieces (3 pieces, or 60
    characters), so a word that is also a menu item stays in the page's own text. Under 3 pages nothing is taken out."""
    everywhere = _repeated(pages)
    in_group: Dict[str, set] = {}
    for group in set(groups or []):
        in_group[group] = _repeated([page for page, its in zip(pages, groups or []) if its == group])
    first: List[str] = []
    own_pages: List[List[str]] = []
    for index, page in enumerate(pages):
        repeated = everywhere | in_group.get((groups or [""] * len(pages))[index], set())
        own: List[str] = []
        removed: List[str] = []
        run: List[str] = []
        for piece in page + [""]:
            if piece and piece in repeated:
                run.append(piece)
                continue
            if len(run) >= COMMON_RUN_PIECES or sum(len(item) for item in run) >= COMMON_RUN_CHARS:
                removed.extend(run)
            else:
                own.extend(run)
            run = []
            if piece:
                own.append(piece)
        own_pages.append(own)
        # The repeated text as the first page carries it (the home page, in its language), else the first that has any
        if not first and removed:
            first = list(dict.fromkeys(removed))
    return first, own_pages


def language_of(url: str, pieces: List[str]) -> str:
    """A page's language for `common_text`: its address's ("/ru/…"), else its script (Cyrillic or Latin)."""
    first = urlparse(url).path.strip("/").split("/")[0].lower()
    if re.fullmatch(r"[a-z]{2}", first):
        return first
    letters = [letter for letter in "".join(pieces)[:4000] if letter.isalpha()]
    return "cyrillic" if letters and sum("Ѐ" <= letter <= "ӿ" for letter in letters) / len(letters) > 0.4 else "latin"


def site_wide(pieces: List[str], limit: int = COMMON_CHARS) -> str:
    """The repeated text as one passage. When long, its beginning (the menu) and its end (the footer, where an address
    and phones stand) are kept."""
    text = " ".join(pieces)
    if len(text) <= limit:
        return text
    head = text[:COMMON_HEAD].rsplit(" ", 1)[0]
    tail = text[len(text) - (limit - COMMON_HEAD) :].split(" ", 1)[-1]
    return f"{head} … {tail}"


def names(text: str, spellings: List[str]) -> bool:
    """Whether the text names the brand by any of its spellings, as whole words.

    A spelling of three letters or fewer is not looked for: an abbreviation like "TIS" sits inside other words
    and often belongs to another business too, so a match on it proves nothing.
    """
    lowered = text.casefold()
    for spelling in spellings:
        spelling = spelling.casefold().strip()
        if len(spelling) > 3 and re.search(rf"(?<!\w){re.escape(spelling)}(?!\w)", lowered):
            return True
    return False


# The pages of a business's site that hold the facts an assistant quotes: prices, programme, contacts
FACT_PAGES = re.compile(
    r"price|narx|цен|стоим|tarif|тариф|about|о-нас|о нас|biz haqimizda|haqida|contact|контакт|aloqa|bogʻlanish|"
    r"program|программ|dastur|услуг|xizmat|service|filial|филиал|branch|admission|поступлен|qabul|faq|вопрос",
    re.IGNORECASE,
)


def read_site(domain: str, language: str = "ru", pages: int = 8, limit: int = 60_000) -> List[dict]:
    """The home page and the inner pages most likely to state the business's facts, as text.

    Follows the site to where it really lives (an address that redirects to another domain), opens its version
    in the report's language when the home page links to one ("/ru"), and reads the pages whose address or
    label speaks of prices, the programme, branches, admission or contacts. The text the pages repeat (menu, header,
    footer) stands once, at the head of the home page's text (`common_text`, 5 Dec 2026).
    """
    home = fetch_pieces(domain)
    if home is None:
        return []
    pieces, links, address = home
    site = domain_of(address)
    path = lambda url: urlparse(url).path.rstrip("/")  # noqa: E731
    if path(address) != f"/{language}":
        translated = next((href for href, _ in links if domain_of(href) == site and path(href) == f"/{language}"), None)
        version = fetch_pieces(translated) if translated else None
        if version:
            pieces, links, address = version
    read = [(address, pieces)]
    seen = {path(address)}
    for href, label in links:
        if len(read) > pages:
            break
        if domain_of(href) != site or path(href) in seen or not FACT_PAGES.search(f"{path(href)} {label}"):
            continue
        seen.add(path(href))
        page = fetch_pieces(href.split("#")[0])
        if page and page[0]:
            read.append((page[2], page[0]))
    # The menu and footer every page repeats, once, at the head of the home page's text: the address and phones stay
    common, own = common_text([found for _, found in read], [language_of(url, found) for url, found in read])
    shared = site_wide(common)
    texts = [" ".join(found) for found in own]
    texts[0] = f"{shared} {texts[0]}".strip()
    return [{"url": url, "text": text[: limit // 4 if index == 0 else limit // pages]} for index, ((url, _), text) in enumerate(zip(read, texts))]
