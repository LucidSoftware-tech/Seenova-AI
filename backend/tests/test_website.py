"""The client's website as AI's crawlers read it (`app/website.py`, the user's point 9 of 2 Dec 2026): the pages read and
judged by rule, what AI looks for checked in code before it is kept, and the changes ranked. Nothing is fetched or asked:
the site and the model's answers are written here."""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from app import engines, website

HOME = """<html lang="ru"><head><title>Client Shop: original cosmetics in Tashkent</title>
<meta name="description" content="Original cosmetics with certificates, delivery across Tashkent in one day. Prices in sums.">
<script type="application/ld+json">{"@context": "https://schema.org", "@type": "Store", "address": {"@type": "PostalAddress"}}</script>
</head><body><h1>Client Shop</h1><p>{words}</p><p>Every product is original, with certificates from the brands.</p>
<a href="/catalog">Catalog</a> <a href="/about">About</a> <a href="/broken">Old</a> <a href="/brochure.pdf">PDF</a>
<a href="https://elsewhere.example/x">Elsewhere</a> <a href="#top">Top</a></body></html>"""
CATALOG = """<html><head><title>Catalog</title></head><body><h1>Catalog</h1><p>{words} Lipstick 120 000 so'm. Cream 90 000 so'm.</p></body></html>"""
ABOUT = """<html><head><title>About</title><meta name="robots" content="noindex"></head><body><p>Small text.</p></body></html>"""
SITEMAP = """<?xml version="1.0"?><urlset><url><loc>https://client.example/catalog</loc></url><url><loc>https://client.example/delivery/</loc></url></urlset>"""
DELIVERY = """<html><head><title>Delivery</title></head><body><script>window.app = 1</script><div id="root"></div></body></html>"""
FILLER = " ".join(["word"] * 120)
# The home page declares Russian, so its words are Russian (6 Dec 2026: a page's language is read from its words)
RU_FILLER = " ".join(["слово"] * 120)

SITE: Dict[str, Tuple[int, str, str]] = {
    "https://client.example": (200, "text/html", HOME.replace("{words}", RU_FILLER)),
    "https://client.example/robots.txt": (200, "text/plain", "User-agent: *\nAllow: /\nSitemap: https://client.example/sitemap.xml"),
    "https://client.example/sitemap.xml": (200, "application/xml", SITEMAP),
    "https://client.example/llms.txt": (404, "text/html", ""),
    "https://client.example/catalog": (200, "text/html", CATALOG.replace("{words}", FILLER)),
    "https://client.example/about": (200, "text/html", ABOUT),
    "https://client.example/delivery": (200, "text/html", DELIVERY),
    "https://client.example/broken": (404, "text/html", ""),
}


def fetch(url: str) -> Optional[Tuple[int, str, str, str]]:
    key = url.rstrip("/")
    if key not in SITE:
        return None
    status, kind, body = SITE[key]
    return status, url, kind, body


def test_the_pages_as_a_crawler_reads_them() -> None:
    audit = website.crawl("client.example", fetch=fetch)
    pages = {page["url"]: page for page in audit["pages"]}
    # The home page, the sitemap's and the home page's links on the same site; no file, fragment or other site
    assert set(pages) == {"https://client.example/", "https://client.example/catalog", "https://client.example/about", "https://client.example/delivery", "https://client.example/broken"}
    assert audit["sitemap"] == 2 and not audit["botsBlocked"] and not audit["llmsTxt"]
    home = pages["https://client.example/"]
    assert home["lang"] == "ru" and home["schema"] == ["PostalAddress", "Store"] and home["h1"] == "Client Shop" and home["issues"] == []
    catalog = pages["https://client.example/catalog"]
    assert catalog["prices"] and set(catalog["issues"]) == {"weak_title", "no_description", "no_schema"}
    assert pages["https://client.example/about"]["issues"][:2] == ["noindex", "thin"]
    # A page whose words come only with JavaScript reads as next to nothing
    assert "thin" in pages["https://client.example/delivery"]["issues"]
    assert pages["https://client.example/broken"]["issues"] == ["unreachable"]


ANSWERS = [
    {"id": "A1", "promptId": "p1", "question": "Where to buy original cosmetics?", "engine": "chatgpt", "text": "Beauty Line sells only original cosmetics with certificates. Glow Shop delivers across Uzbekistan in two days."},
    {"id": "A2", "promptId": "p2", "question": "Cosmetics with delivery?", "engine": "gemini", "text": "Glow Shop has fast delivery across Uzbekistan and shows its prices on the site."},
]


def words(english: str) -> Dict[str, str]:
    return {"uz": f"{english} (uz)", "ru": f"{english} (ru)", "en": english}


def test_only_criteria_the_answers_show_are_kept(monkeypatch: Any) -> None:
    def model(instructions: str, content: str, name: str, schema: Dict[str, Any], seconds: int = 30) -> Any:
        assert "[A1]" in content and "[A2]" in content
        return {
            "criteria": [
                {"name": words("Original products"), "why": words("Answers pick shops that sell originals"), "answer": "A1", "quote": "sells only original cosmetics with certificates", "answers": ["A1"], "businesses": ["Beauty Line", "Made Up Shop"]},
                {"name": words("Delivery across the country"), "why": words("Delivery decides"), "answer": "A2", "quote": "fast delivery across Uzbekistan", "answers": ["A2", "A1", "A9"], "businesses": ["Glow Shop"]},
                # Not the answer's own words: dropped
                {"name": words("Low prices"), "why": words("Cheap wins"), "answer": "A2", "quote": "the cheapest prices in town", "answers": ["A2"], "businesses": ["Glow Shop"]},
                # A figure in the name: dropped (the model never types a number)
                {"name": words("Delivery in 2 days"), "why": words("Fast"), "answer": "A1", "quote": "delivers across Uzbekistan in two days", "answers": ["A1"], "businesses": []},
                # No such answer: dropped
                {"name": words("Reviews"), "why": words("Reviews"), "answer": "A7", "quote": "Glow Shop", "answers": [], "businesses": []},
            ]
        }, 0.003

    monkeypatch.setattr(engines, "read", model)
    criteria, cost = website.criteria_of(ANSWERS)
    assert cost == 0.003
    assert [criterion["name"]["en"] for criterion in criteria] == ["Original products", "Delivery across the country"]
    original, delivery = criteria
    # A business the answers don't name is dropped; an answer that doesn't exist isn't counted
    assert original["businesses"] == ["Beauty Line"] and original["answers"] == 1
    assert delivery["answers"] == 2 and delivery["answer"]["engine"] == "gemini" and delivery["review"] == "automated"


def test_the_site_is_checked_with_its_own_words(monkeypatch: Any) -> None:
    pages: List[Dict[str, Any]] = [
        {"url": "https://client.example/", "text": "Every product is original, with certificates from the brands. Prices from 90 000 so'm."},
        {"url": "https://client.example/delivery", "text": ""},
    ]
    criteria = [
        {"name": words("Original products"), "why": words("x"), "answers": 1},
        {"name": words("Delivery across the country"), "why": words("x"), "answers": 2},
        {"name": words("Reviews"), "why": words("x"), "answers": 1},
    ]

    def model(instructions: str, content: str, name: str, schema: Dict[str, Any], seconds: int = 30) -> Any:
        assert "Russian" in instructions and "[https://client.example/]" in content and "client.example/delivery]" not in content
        return {
            "criteria": [
                {"number": "1", "status": "stated", "url": "https://client.example/", "quote": "Every product is original, with certificates", "page": "", "fix": ""},
                {"number": "2", "status": "missing", "url": "", "quote": "", "page": "https://client.example/", "fix": "We deliver across Uzbekistan in 3 days for 25 000 so'm, or 90 000 so'm for [region]."},
                # Said to be stated, but not in the page's words: not claimed
                {"number": "3", "status": "stated", "url": "https://client.example/", "quote": "Thousands of five-star reviews", "page": "https://nowhere.example/", "fix": ""},
            ]
        }, 0.002

    monkeypatch.setattr(engines, "read", model)
    assert website.check_site(criteria, pages, "ru") == 0.002
    original, delivery, reviews = criteria
    assert original["client"] == {"status": "stated", "url": "https://client.example/", "quote": "Every product is original, with certificates"}
    # A number not on the client's site becomes a blank; one that is stays
    assert delivery["client"]["status"] == "missing" and delivery["client"]["page"] == "https://client.example/"
    assert delivery["client"]["fix"] == "We deliver across Uzbekistan in […] days for […] so'm, or 90 000 so'm for [region]."
    assert reviews["client"]["status"] == "missing" and reviews["client"]["page"] is None


def test_the_changes_most_effect_first() -> None:
    audit = website.crawl("client.example", fetch=fetch)
    audit["criteria"] = [
        {"answers": 1, "client": {"status": "missing", "page": None}},
        {"answers": 3, "client": {"status": "missing", "page": "https://client.example/"}},
        {"answers": 2, "client": {"status": "stated", "url": "https://client.example/"}},
    ]
    found = website.changes(audit)
    codes = [(change["code"], change.get("criterion")) for change in found]
    # By effect: what stops AI reading pages, and the reason AI gives in the most answers that the site doesn't state;
    # two thin pages and a reason given once come after them
    assert codes[:5] == [("unreachable", None), ("noindex", None), ("criterion", 1), ("thin", None), ("criterion", 0)]
    assert ("criterion", 0) in codes and ("criterion", 2) not in codes
    assert [change["impact"] for change in found] == sorted((change["impact"] for change in found), key=["high", "medium", "low"].index)
    titles = next(change for change in found if change["code"] == "weak_title")
    # The key pages (about, prices, services, contacts) before the others
    assert titles["pages"] == ["https://client.example/about", "https://client.example/catalog"]
    assert any(change["code"] == "no_llms_txt" for change in found)


def test_a_site_blocking_ai_or_reading_as_empty() -> None:
    blocked = dict(SITE)
    blocked["https://client.example/robots.txt"] = (200, "text/plain", "User-agent: GPTBot\nDisallow: /")
    empty = {url: (status, kind, DELIVERY if "html" in kind and status == 200 else body) for url, (status, kind, body) in blocked.items()}

    def fetch_empty(url: str) -> Optional[Tuple[int, str, str, str]]:
        key = url.rstrip("/")
        return (empty[key][0], url, empty[key][1], empty[key][2]) if key in empty else None

    audit = website.crawl("client.example", fetch=fetch_empty)
    audit["criteria"] = []
    codes = [change["code"] for change in website.changes(audit)]
    assert codes[:2] == ["bots_blocked", "js_only"] and "thin" not in codes


def _site_fetch(site: Dict[str, Tuple[int, str, str]]) -> Any:
    def fetch_site(url: str) -> Optional[Tuple[int, str, str, str]]:
        key = url.rstrip("/")
        return (site[key][0], url, site[key][1], site[key][2]) if key in site else None

    return fetch_site


def test_a_page_declaring_another_language_and_no_links_between_versions() -> None:
    """6 Dec 2026: the user's own platform declares English on its Russian and Uzbek pages and links none of its versions
    to the others, and the report listed all 40 pages as English."""
    page = '<html lang="{lang}"><head><title>{title}</title></head><body><h1>{title}</h1><p>{words}</p>{links}</body></html>'
    site = {
        "https://two.example": (200, "text/html", page.format(lang="en", title="A shop in Tashkent with delivery", words=" ".join(["word"] * 80), links='<a href="/ru">RU</a> <a href="/uz">UZ</a>')),
        "https://two.example/ru": (200, "text/html", page.format(lang="en", title="Магазин в Ташкенте с доставкой", words=" ".join(["слово"] * 80), links="")),
        "https://two.example/uz": (200, "text/html", page.format(lang="uz", title="Toshkentdagi doʻkon, yetkazib berish", words=" ".join(["va uchun bilan narx"] * 20), links="")),
    }
    audit = website.crawl("two.example", fetch=_site_fetch(site))
    pages = {found["url"]: found for found in audit["pages"]}
    russian, uzbek, home = pages["https://two.example/ru"], pages["https://two.example/uz"], pages["https://two.example/"]
    # Its words are Russian, its code says English
    assert (russian["lang"], russian["declared"]) == ("ru", "en") and "wrong_lang" in russian["issues"]
    assert uzbek["lang"] == "uz" and "wrong_lang" not in uzbek["issues"]
    assert home["lang"] == "en" and "wrong_lang" not in home["issues"]
    audit["criteria"] = []
    found = {change["code"]: change for change in website.changes(audit)}
    assert found["wrong_lang"]["pages"] == ["https://two.example/ru"] and found["wrong_lang"]["impact"] == "medium"
    # Three languages, and no page links to its versions in the others
    assert found["no_hreflang"]["impact"] == "medium"


def test_a_language_is_told_only_from_enough_words() -> None:
    assert website.spoken(" ".join(["слово"] * 80)) == "ru"
    assert website.spoken(" ".join(["Aloqa uzilsa javoblar saqlanadi va natija uchun"] * 10)) == "uz"
    assert website.spoken(" ".join(["word"] * 80)) == "en"
    # Too few words, or half and half: not said
    assert website.spoken("слово word") == ""
    assert website.spoken(" ".join(["слово word"] * 40)) == ""


def test_the_site_checks_are_judged_on_every_page_read() -> None:
    """6 Dec 2026: the first check reads a few pages, so its "no prices" and "no questions and answers" stood on the user's
    own platform, whose pricing page states both. The reading of every page judges them again."""
    words = " ".join(["word"] * 80)
    site = {
        "https://exams.example": (200, "text/html", f'<html lang="en"><head><title>Practice platform for exams</title></head><body><h1>Practice</h1><p>{words}</p><a href="/pricing">Pricing</a></body></html>'),
        "https://exams.example/pricing": (
            200,
            "text/html",
            f'<html lang="en"><head><title>Plans and pricing for exam practice</title><script type="application/ld+json">{{"@context": "https://schema.org", "@type": "FAQPage"}}</script></head><body><h1>Pricing</h1><p>{words} Standard $5.99 a month. Pro $14.99 a month.</p></body></html>',
        ),
        "https://exams.example/robots.txt": (200, "text/plain", "User-agent: *\nAllow: /"),
    }
    fetch_site = _site_fetch(site)
    audit = website.crawl("exams.example", fetch=fetch_site)
    checks = {check["check"]: check["passed"] for check in website.site_checks_of(audit, ["en"], fetch_site) or []}
    assert checks["no_prices"] and checks["no_faq"] and checks["prices_as_images"]
    # The home page alone, as a first check might read it, has neither
    alone = {check["check"]: check["passed"] for check in website.firstrun.site_checks([{"url": "https://exams.example/", "text": " ".join(["word"] * 200)}], None, None, None, None, ["en"])}
    assert not alone["no_prices"] and not alone["no_faq"]
