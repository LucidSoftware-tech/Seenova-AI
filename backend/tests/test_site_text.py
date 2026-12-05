"""A website's text as the checks read it (5 Dec 2026, after the user chose "Fix wrong findings"): the menu, header and
footer every page repeats kept once, apart from each page's own words, so a model given the pages reads what each says.

Found on a clinic's live report: every page began with the same 4,500 characters of menu, the website check gave the
model each page's first 1,600 characters, and the report said the site states none of the reasons AI gives, among them
an accreditation its own about page names; the first check's reading cut the footer, so the brand answers' address read
as "not on the website"; the research compared the questions with the home page's menu and asked for a page on a topic
the clinic has a page on. Nothing is fetched or asked here: the pages and the model's answers are written in the tests.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from app import domains, engines, fixes, projects, research, website
from app.engines import web

MENU_RU = ["О клинике", "Филиалы", "Услуги", "Диагностика", "Стационарное лечение", "Врачи", "Цены", "Контакты"]
MENU_UZ = ["Klinika haqida", "Filiallar", "Xizmatlar", "Diagnostika", "Statsionar", "Shifokorlar", "Narxlar", "Aloqa"]
FOOTER_RU = ["г. Ташкент, ул. Примерная, 5А", "+998 71 000-00-00", "© 2026 Client Clinic"]


def test_the_menu_and_footer_every_page_repeats_stand_once() -> None:
    pages = [
        MENU_RU + ["Client Clinic — частная клиника в Ташкенте.", "Мы работаем круглосуточно."] + FOOTER_RU,
        MENU_RU + ["Чекап за один день.", "Пакеты: базовый и полный.", "Цены", "От 900 000 сум."] + FOOTER_RU,
        MENU_RU + ["О клинике", "Клиника аккредитована по стандарту JCI."] + FOOTER_RU,
    ]
    common, own = web.common_text(pages)
    # The menu and the footer once, as the first page carries them
    assert common == MENU_RU + FOOTER_RU
    assert own[0] == ["Client Clinic — частная клиника в Ташкенте.", "Мы работаем круглосуточно."]
    # A menu item that stands alone inside a page's own text ("Цены") stays in it
    assert own[1] == ["Чекап за один день.", "Пакеты: базовый и полный.", "Цены", "От 900 000 сум."]
    # Joined to the menu, a heading that is also a menu item goes with the menu, which keeps it
    assert own[2] == ["Клиника аккредитована по стандарту JCI."]
    # Under three pages nothing is taken out
    assert web.common_text(pages[:2]) == ([], pages[:2])


def test_a_site_in_two_languages_has_a_menu_in_each() -> None:
    """As the clinic's site: its Russian menu on its Russian pages, its Uzbek menu on its Uzbek ones, neither on half of
    all the pages."""
    russian = [MENU_RU + [f"Страница {number}: свой текст."] + FOOTER_RU for number in range(3)]
    uzbek = [MENU_UZ + [f"Sahifa {number}: oʻz matni."] for number in range(3)]
    others = [[f"Page {number}: its own words."] for number in range(3)]
    pages = russian + uzbek + others
    groups = ["ru"] * 3 + ["uz"] * 3 + ["en"] * 3
    # Counted over all nine pages, each menu stands on a third of them: nothing goes
    assert web.common_text(pages)[1] == pages
    common, own = web.common_text(pages, groups)
    assert common == MENU_RU + FOOTER_RU
    assert own[0] == ["Страница 0: свой текст."] and own[4] == ["Sahifa 1: oʻz matni."] and own[8] == ["Page 2: its own words."]
    assert web.language_of("https://clinic.example/uz/about", []) == "uz" and web.language_of("https://clinic.example/about", ["Клиника в Ташкенте"]) == "cyrillic"


def test_the_first_check_s_reading_keeps_the_address_once(monkeypatch: Any) -> None:
    """The home page's own words are long: before, the footer with the address stood past what the reading kept."""
    long_home = [f"Абзац {number} о клинике и её врачах, услугах и оборудовании." for number in range(400)]
    links = [("https://clinic.example/ru/about", "О клинике"), ("https://clinic.example/ru/contacts", "Контакты"), ("https://clinic.example/ru/prices", "Цены")]
    pages = {
        "clinic.example": (MENU_RU + long_home + FOOTER_RU, links, "https://clinic.example/ru"),
        "https://clinic.example/ru/about": (MENU_RU + ["Клиника аккредитована по стандарту JCI."] + FOOTER_RU, [], "https://clinic.example/ru/about"),
        "https://clinic.example/ru/contacts": (MENU_RU + ["Пишите нам."] + FOOTER_RU, [], "https://clinic.example/ru/contacts"),
        "https://clinic.example/ru/prices": (MENU_RU + ["Консультация от 220 000 сум."] + FOOTER_RU, [], "https://clinic.example/ru/prices"),
    }
    monkeypatch.setattr(web, "fetch_pieces", lambda url, timeout=20: pages.get(url))
    read = web.read_site("clinic.example", "ru")
    site = "\n\n".join(f"[{page['url']}]\n{page['text']}" for page in read)
    assert [page["url"] for page in read] == ["https://clinic.example/ru", "https://clinic.example/ru/about", "https://clinic.example/ru/contacts", "https://clinic.example/ru/prices"]
    # The menu and the address once, at the head of the home page's text; each other page its own words
    assert site.count("Стационарное лечение") == 1 and site.count("ул. Примерная, 5А") == 1
    assert read[0]["text"].startswith("О клинике Филиалы") and site.index("ул. Примерная, 5А") < 1_000
    assert read[1]["text"] == "Клиника аккредитована по стандарту JCI."


def _html(title: str, pieces: List[str], lang: str = "ru") -> str:
    menu = "".join(f'<li><a href="#menu-{index}">{item}</a></li>' for index, item in enumerate(MENU_RU * 40))
    body = "".join(f"<p>{piece}</p>" for piece in pieces)
    return f'<html lang="{lang}"><head><title>{title}</title></head><body><nav><ul>{menu}</ul></nav><h1>{title}</h1>{body}<footer>{"".join(f"<p>{line}</p>" for line in FOOTER_RU)}</footer></body></html>'


ACCREDITED = "Клиника аккредитована по международному стандарту JCI с 2020 года."
SITE: Dict[str, Tuple[int, str, str]] = {
    "https://clinic.example": (200, "text/html", _html("Client Clinic", ["Частная клиника в Ташкенте."], "ru")),
    "https://clinic.example/robots.txt": (200, "text/plain", "User-agent: *\nAllow: /\nSitemap: https://clinic.example/sitemap.xml"),
    "https://clinic.example/sitemap.xml": (200, "application/xml", "<urlset><url><loc>https://www.clinic.example/ru/about</loc></url><url><loc>https://clinic.example/ru/statsionar</loc></url></urlset>"),
    "https://clinic.example/llms.txt": (404, "text/html", ""),
    "https://clinic.example/ru/about": (200, "text/html", _html("О клинике", ["Мы лечим с 2017 года.", ACCREDITED])),
    "https://www.clinic.example/ru/about": (200, "text/html", _html("О клинике", ["Мы лечим с 2017 года.", ACCREDITED])),
    "https://clinic.example/ru/statsionar": (200, "text/html", _html("Стационар", ["Палаты двух категорий, круглосуточный уход."])),
}


def fetch(url: str) -> Optional[Tuple[int, str, str, str]]:
    key = url.replace("http://", "https://").rstrip("/")
    if key not in SITE:
        return None
    status, kind, body = SITE[key]
    return status, url, kind, body


def test_the_site_check_reads_each_page_s_own_words(monkeypatch: Any) -> None:
    # The same page by two addresses (with "www.", and as cited over http): read and listed once
    audit = website.crawl("clinic.example", ["http://clinic.example/ru/about/"], fetch=fetch)
    paths = sorted(page["url"].split("clinic.example", 1)[1] for page in audit["pages"])
    assert paths == ["/", "/ru/about", "/ru/statsionar"]
    about = next(page for page in audit["pages"] if page["url"].endswith("/ru/about"))
    # On the page as served, the accreditation stands past its first 1,600 characters (the menu): its own text opens with it
    assert about["text"].index(ACCREDITED) > 1_600 and about["own"].index(ACCREDITED) < 200
    assert "ул. Примерная, 5А" in audit["common"] and audit["common"].count("Стационарное лечение") == 1

    given: List[str] = []

    def model(rules: str, content: str, name: str, schema: Any, seconds: int = 0) -> Any:
        given.append(content)
        return {"criteria": [{"number": "1", "status": "stated", "url": about["url"], "quote": ACCREDITED, "page": "", "fix": ""}, {"number": "2", "status": "missing", "url": "", "quote": "", "page": about["url"], "fix": "Опишите палаты."}]}, 0.01

    monkeypatch.setattr(engines, "read", model)
    criteria = [{"name": {"en": "Accreditation"}, "why": {"en": "International quality"}}, {"name": {"en": "Inpatient rooms"}, "why": {"en": "Room categories"}}]
    website.check_site(criteria, audit["pages"], "ru", audit["common"])
    # The model got each page's own words and the menu and footer once
    assert ACCREDITED in given[0] and given[0].count("Стационарное лечение") == 1 and "[every page]" in given[0]
    assert criteria[0]["client"] == {"status": "stated", "url": about["url"], "quote": ACCREDITED}
    assert criteria[1]["client"]["status"] == "missing"


def test_the_research_gives_each_question_its_closest_pages() -> None:
    pages = [
        {"url": "https://clinic.example/ru", "title": "Client Clinic — частная клиника в Ташкенте", "h1": "", "own": "Главная. " * 900},
        {"url": "https://clinic.example/ru/about", "title": "О клинике Client Clinic в Ташкенте", "h1": "", "own": "О нас. " * 900},
        {"url": "https://clinic.example/ru/prices", "title": "Цены Client Clinic в Ташкенте", "h1": "", "own": "Цены. " * 900},
        {"url": "https://clinic.example/ru/doctors", "title": "Врачи Client Clinic в Ташкенте", "h1": "", "own": "Врачи. " * 900},
        {"url": "https://clinic.example/ru/services/statsionar", "title": "Стационар в Ташкенте | Client Clinic", "h1": "Стационарное лечение", "own": "Палаты двух категорий, круглосуточный уход."},
    ]
    question = {"prompt": {"text": "круглосуточный стационар частная клиника Ташкент", "topic": "стационар"}}
    site = research.client_site(question, pages, "Меню и подвал.", "Частная клиника | Rival Clinic")
    # Every page by its address and title, the repeated text once, then the inpatient page first, ahead of the home page
    assert site.index("[https://clinic.example/ru/services/statsionar] Стационар") < site.index("[every page]")
    blocks = [line for line in site.splitlines() if line.startswith("[https://") and "]" == line[-1]]
    assert blocks[0] == "[https://clinic.example/ru/services/statsionar]"
    # Within its length: the pages past it are left out, still listed by address
    assert len(site) <= research.SITE_CHARS + 50 and "[https://clinic.example/ru/doctors] Врачи" in site


def test_a_page_action_improves_the_client_s_own_page() -> None:
    def finding(prompt_id: str, url: Optional[str]) -> Dict[str, Any]:
        return {"promptId": prompt_id, "status": "compared", "clientUrl": url}

    report = {"research": [finding("p1", "https://clinic.example/ru"), finding("p2", "https://clinic.example/ru/services/statsionar")], "googleResearch": [finding("p3", "https://clinic.example/ru/services/statsionar"), finding("p4", "https://clinic.example/")]}
    assert fixes.client_page(report, ["p1", "p2", "p3"]) == "https://clinic.example/ru/services/statsionar"
    # The home page, in any language, is no page about a topic: a new page is asked for
    assert fixes.client_page(report, ["p1", "p4"]) is None
    assert fixes.client_page({"research": [{"promptId": "p1", "status": "failed", "clientUrl": "https://clinic.example/ru/x"}]}, ["p1"]) is None


def test_a_business_spelt_two_ways_is_named_once(monkeypatch: Any) -> None:
    answers = [{"id": "A1", "promptId": "p1", "question": "Лучшие клиники?", "engine": "chatgpt", "text": "CLIENT CLINIC и Rival Clinic (Korean Centre), она же Rival Clinic Korean Centre: обе с аккредитацией JCI и своей диагностикой."}]
    read = {"criteria": [{"name": {"uz": "Akkreditatsiya", "ru": "Аккредитация", "en": "Accreditation"}, "why": {"uz": "Sifat", "ru": "Качество", "en": "Quality"}, "answer": "A1", "quote": "обе с аккредитацией JCI", "answers": ["A1"], "businesses": ["Client Clinic", "CLIENT CLINIC", "Rival Clinic (Korean Centre)", "Rival Clinic Korean Centre"]}]}
    monkeypatch.setattr(engines, "read", lambda *args: (read, 0.0))
    criteria, _ = website.criteria_of(answers)
    assert criteria[0]["businesses"] == ["Client Clinic", "Rival Clinic (Korean Centre)"]


def test_a_reading_is_kept_a_quarter_of_an_hour(monkeypatch: Any) -> None:
    """The research and the website reading read the site once between them; a brief reworking a page takes its own
    words from that reading; a reading older than the quarter of an hour is forgotten."""
    calls: List[str] = []

    def crawl(domain: str, cited: Any = None, fetch: Any = None) -> Dict[str, Any]:
        calls.append(domain)
        return {"site": domain, "common": "", "pages": [{"url": f"https://{domain}/ru/statsionar", "text": "Меню. Палаты двух категорий.", "own": "Палаты двух категорий."}]}

    clock = [1_000.0]
    monkeypatch.setattr(website, "crawl", crawl)
    monkeypatch.setattr(website.time, "monotonic", lambda: clock[0])
    monkeypatch.setattr(website, "_kept", {})
    first = website.crawl_kept("clinic.example")
    first["pages"][0].pop("own")
    # The second reading is the first's, its pages unchanged by what a caller took off its copy
    assert website.crawl_kept("www.clinic.example")["pages"][0]["own"] == "Палаты двух категорий." and calls == ["clinic.example"]
    assert website.kept_page("http://www.clinic.example/ru/statsionar/") == "Палаты двух категорий."
    clock[0] += website.KEPT_SECONDS + 1
    assert website.kept_page("https://clinic.example/ru/statsionar") is None
    website.crawl_kept("other.example")
    assert calls == ["clinic.example", "other.example"] and list(website._kept) == ["other.example"]


def test_a_directory_an_answer_names_is_no_business() -> None:
    """An answer that sends customers to a directory names it like a business ("look on Catalog24"): the directory isn't
    counted among the businesses AI named (5 Dec 2026: two medical directories stood among a clinic's competitors)."""
    assert domains.names_site("Catalog24", "catalog24.example") and domains.names_site("Clinicsdir.example", "www.clinicsdir.example")
    # A business whose name holds a site's name is a business; a short name proves nothing
    assert not domains.names_site("Catalog24 Clinic", "catalog24.example") and not domains.names_site("Cat", "cat.example")
    typed = [{"domain": "catalog24.example", "domainType": "directory"}, {"domain": "rival.example", "domainType": "competitor_site"}, {"domain": "news.example", "domainType": "media"}, {"domain": "odd.example", "domainType": "unclassified"}]
    # A competitor's own site and a site nothing typed stay businesses' sites
    sites = projects.not_businesses(typed)
    assert sites == ["catalog24.example", "news.example"]
    assert domains.site_named("CATALOG24", sites) and not domains.site_named("Rival", sites) and not domains.site_named("Odd", sites)


class _CutReply:
    """A reply whose site closes the connection before the page's end."""

    status = 200
    headers = type("Headers", (), {"get": lambda self, name, default=None: "text/html; charset=utf-8", "get_content_charset": lambda self: "utf-8"})()

    def __enter__(self) -> "_CutReply":
        return self

    def __exit__(self, *exc: Any) -> None:
        return None

    def read(self, limit: int) -> bytes:
        import http.client

        raise http.client.IncompleteRead(b"<html><body><h1>Rival Clinic</h1><p>Palaty dvukh kategoriy.</p><p>Half a pa", 9000)

    def geturl(self) -> str:
        return "https://rival.example/inpatient"


def test_a_page_that_breaks_off_is_read_as_far_as_it_came(monkeypatch: Any) -> None:
    """5 Dec 2026: a cited page broke off at 747 KB and stopped a weekly check's research, website reading and plan."""
    monkeypatch.setattr(web.opener, "open", lambda request, timeout=0: _CutReply())
    pieces, _, final = web.fetch_pieces("https://rival.example/inpatient")
    assert pieces[:2] == ["Rival Clinic", "Palaty dvukh kategoriy."] and final == "https://rival.example/inpatient"
    status, _, _, body = website._get("https://rival.example/inpatient")
    assert status == 200 and "Palaty dvukh kategoriy." in body


def test_one_step_after_a_check_failing_leaves_the_others_to_run(monkeypatch: Any) -> None:
    ran: List[str] = []

    def broken(project_id: str, run_id: str) -> None:
        raise OSError("the page broke off")

    monkeypatch.setattr(fixes, "read_pages", broken)
    monkeypatch.setattr(fixes.research, "research", lambda project_id, run_id: ran.append("research"))
    monkeypatch.setattr(fixes.website, "analyse", lambda project_id, run_id: ran.append("website"))
    monkeypatch.setattr(fixes.cache, "touch", lambda project_id: ran.append("plan"))
    fixes.after_check("no-such-project", "no-such-check")
    assert ran == ["research", "website", "plan"]
