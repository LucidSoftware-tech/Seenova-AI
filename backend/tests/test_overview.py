"""Google's AI Overview read as advice (5 Dec 2026, the user's 30 Nov "SEO recommendations for AI Overview"): the results
page kept from the same search, a business found on it and in its Maps block, the counts made from the data object, the
research on the overview's own lost questions, and a page that tells Google not to quote it. Nothing reaches
DataForSEO, Google or a model: the replies, the object and the pages are written here."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from app import metrics, overview, research, serp, website


def reply(items: List[Dict[str, Any]]) -> Dict[str, Any]:
    return {"status_code": 20000, "tasks": [{"status_code": 20000, "cost": 0.004, "result": [{"items": items}]}]}


def test_the_results_page_keeps_ranks_and_the_maps_block() -> None:
    page = serp.page_of(
        reply(
            [
                {"type": "ai_overview", "markdown": "An overview."},
                {"type": "local_pack", "title": "Rival Clinic", "domain": "www.rival.example", "url": "https://rival.example/", "rating": {"value": 4.6, "votes_count": 120}},
                {"type": "organic", "rank_group": 1, "domain": "www.listing.example", "url": "https://listing.example/clinics", "title": "Clinics"},
                {"type": "people_also_ask"},
                {"type": "organic", "rank_group": 2, "domain": "client.example", "url": "https://client.example/", "title": "Client"},
            ]
        )
    )
    assert [(item["rank"], item["domain"]) for item in page["organic"]] == [(1, "listing.example"), (2, "client.example")]
    assert page["maps"] == [{"name": "Rival Clinic", "domain": "rival.example", "url": "https://rival.example/", "rating": 4.6, "votes": 120}]


def test_a_result_s_site_is_what_google_shows_under_its_title() -> None:
    """As DataForSEO answered on 5 Dec 2026: every result's address Google's redirect and its domain google.com, the
    site in its breadcrumb; the Maps block's businesses with google.com too."""
    goto = "https://google.com/goto?url=CAESVAHE"
    page = serp.page_of(
        reply(
            [
                {"type": "organic", "rank_group": 1, "domain": "google.com", "url": goto, "breadcrumb": "https://clinic.example › Главная", "title": "Clinic"},
                {"type": "organic", "rank_group": 2, "domain": "google.com", "url": goto, "breadcrumb": "https://www.clinics.uz › catalog › medical-centers", "title": "Clinics"},
                {"type": "organic", "rank_group": 3, "domain": "google.com", "url": goto, "title": "No breadcrumb"},
                {"type": "local_pack", "title": "Prime Medical Center", "domain": "google.com", "url": goto},
            ]
        )
    )
    assert [item["domain"] for item in page["organic"]] == ["clinic.example", "clinics.uz", ""]
    assert page["maps"][0]["domain"] == ""


def test_google_s_business_panels_are_google_maps() -> None:
    from app.engines import web

    assert web.domain_of("https://www.google.com/searchviewer/10?svid=CCYSESoPCg0vZy8xMXlsYnRudHc2GAo") == "maps.google.com"
    assert web.domain_of("https://www.google.com/maps/place/Clinic") == "maps.google.com"
    assert web.domain_of("https://www.google.com/search?q=clinic") == "google.com"


def test_a_business_is_found_among_the_results_and_on_the_map() -> None:
    page = {"organic": [{"rank": 1, "domain": "other.example"}, {"rank": 3, "domain": "blog.client.example"}, {"rank": 7, "domain": "client.example"}], "maps": []}
    # A subdomain is the site's; the best place counts
    assert overview.best_rank(page, ["www.client.example"]) == 3
    assert overview.best_rank(page, ["nowhere.example"]) is None
    assert overview.on_maps({"name": "Client Clinic Tashkent", "domain": ""}, "Client Clinic", [], [])
    assert overview.on_maps({"name": "Other name", "domain": "client.example"}, "Client Clinic", [], ["client.example"])
    assert not overview.on_maps({"name": "Rival", "domain": "rival.example"}, "Client Clinic", [], ["client.example"])

    pages = {"p1": {"maps": [{"name": "Rival", "domain": "rival.example"}]}, "p2": {"maps": [{"name": "Client Clinic", "domain": ""}]}, "p3": {"maps": []}}
    gap = overview.maps_gap(pages, {"id": "c", "name": "Client Clinic", "aliases": [], "sites": ["client.example"]}, [{"id": "r", "name": "Rival", "aliases": [], "sites": ["rival.example"]}])
    assert gap == {"shown": ["p1", "p2"], "missing": ["p1"], "rivals": ["r"]}


def _slot(prompt: str, engine: str, status: str, reason: Optional[str] = None) -> Dict[str, Any]:
    return {"id": f"{prompt}-{engine}", "prompt_id": prompt, "group": "discovery", "engine": engine, "status": status, "reason": reason, "run_index": 1}


def _answer(answer_id: str, prompt: str, engine: str, named: List[Dict[str, Any]], cited: List[str]) -> Dict[str, Any]:
    return {
        "id": answer_id,
        "prompt_id": prompt,
        "engine": engine,
        "mentions": named,
        "citations": [{"domain": domain, "url": f"https://{domain}/page", "title": None} for domain in cited],
    }


def wave() -> Dict[str, Any]:
    """Three questions searched on Google: an overview naming the rival, one naming the client, and one search with no
    overview; ChatGPT names the client on the first, which the overview's counts leave out."""
    client = {"id": "c", "name": "Client Clinic", "aliases": [], "domains": ["client.example"]}
    rival = {"id": "r", "name": "Rival", "aliases": [], "domains": ["rival.example"]}
    return {
        "project": {"brand": client, "competitors": [rival]},
        "prompts": [{"id": f"p{index}", "text": f"Question {index}", "lang": "ru", "group": "discovery", "topic": "clinics"} for index in (1, 2, 3)],
        "slots": [
            _slot("p1", "google_aio", "completed"),
            _slot("p2", "google_aio", "completed"),
            _slot("p3", "google_aio", "excluded", "no_ai_overview"),
            _slot("p1", "chatgpt", "completed"),
        ],
        "answers": [
            _answer("a1", "p1", "google_aio", [{"brand_id": "r", "name": "Rival"}], ["rival.example", "listing.example"]),
            _answer("a2", "p2", "google_aio", [{"brand_id": "c", "name": "Client Clinic"}], ["client.example"]),
            _answer("a3", "p1", "chatgpt", [{"brand_id": "c", "name": "Client Clinic"}], ["client.example"]),
        ],
        "domains": [
            {"domain": "client.example", "type": "client_owned", "control": "owned", "route": None},
            {"domain": "listing.example", "type": "directory", "control": "managed", "route": {"how": "listing_page", "url": "https://listing.example/add"}},
            {"domain": "rival.example", "type": "competitor_site", "control": "not_addressable", "route": None},
        ],
        "google": {
            "collected_at": "2026-12-05T10:30:00Z",
            "reasked": False,
            "pages": [
                {"prompt_id": "p1", "overview": True, "organic": [{"rank": 1, "domain": "listing.example"}, {"rank": 2, "domain": "rival.example"}, {"rank": 14, "domain": "client.example"}], "maps": [{"name": "Rival", "domain": "rival.example"}]},
                {"prompt_id": "p2", "overview": True, "organic": [{"rank": 1, "domain": "client.example"}], "maps": [{"name": "Client Clinic", "domain": ""}]},
                {"prompt_id": "p3", "overview": False, "organic": [{"rank": 5, "domain": "client.example"}], "maps": []},
            ],
        },
    }


def test_the_overview_s_counts_from_the_object() -> None:
    found = metrics.google_aio(wave())
    assert found is not None
    assert (found["searches"], found["overviews"]) == (3, 2)
    # ChatGPT naming the client on the first question isn't the overview's
    assert found["names_you"] == {"k": 1, "n": 2, "answers": ["a2"]}
    assert (found["cites_you"]["k"], found["cites_you"]["n"]) == (1, 2)
    assert [(row["name"], row["answers"]) for row in found["named"]] == [("Client Clinic", 1), ("Rival", 1)]
    assert [(site["domain"], site["answers"], site["own"], site["route"]) for site in found["sites"]] == [("client.example", 1, True, False), ("listing.example", 1, False, True), ("rival.example", 1, False, False)]
    results = found["results"]
    assert (results["questions"], results["page_one"], results["maps_shown"], results["maps_you"], results["depth"]) == (3, 2, 2, 1, 3)
    first, second, third = found["questions"]
    assert (first["overview"], first["names_you"], first["named"], first["rank"], first["maps_you"], first["maps_rivals"]) == (True, False, ["Rival"], 14, False, ["r"])
    assert first["cited"] == [{"domain": "rival.example", "rank": 2}, {"domain": "listing.example", "rank": 1}]
    assert (second["names_you"], second["rank"], second["maps_you"]) == (True, 1, True)
    assert (third["overview"], third["answers"], third["rank"], third["maps"]) == (False, [], 5, [])


def test_no_counts_when_google_was_not_searched() -> None:
    without = wave()
    without["slots"] = [slot for slot in without["slots"] if slot["engine"] != "google_aio"]
    assert metrics.google_aio(without) is None
    # A check whose results pages weren't kept: the overview's counts stand, the ranks don't
    unkept = wave()
    unkept["google"] = None
    found = metrics.google_aio(unkept)
    assert found is not None and found["results"] is None and found["questions"][0]["rank"] is None


def test_the_research_takes_the_overview_s_own_lost_questions() -> None:
    report = {
        "project": {"brand": {"id": "c"}},
        "prompts": [
            {
                "prompt": {"id": "p1", "text": "Question 1", "language": "ru", "topic": "clinics"},
                "answers": [
                    {"engine": "chatgpt", "text": "Client Clinic is good.", "mentions": [{"brandId": "c"}], "citations": [], "others": []},
                    {"engine": "google_aio", "text": "Rival is the best.", "mentions": [{"brandId": "r"}], "citations": [{"domain": "rival.example", "url": "https://rival.example/x", "title": "Rival"}], "others": []},
                ],
            }
        ],
    }
    rivals = {"r": ("Rival", "rival.example")}
    # Every assistant together: the client is named, nothing is lost
    assert research.lost_questions(report, rivals) == []
    lost = research.lost_questions(report, rivals, engine="google_aio")
    assert [(item["name"], item["pages"][0]["url"]) for item in lost] == [("Rival", "https://rival.example/x")]


def test_a_page_that_tells_google_not_to_quote_it() -> None:
    def fetch(url: str) -> Any:
        head = {"https://client.example/a": '<meta name="robots" content="max-snippet:0">', "https://client.example/b": '<meta name="googlebot" content="nosnippet">', "https://client.example/c": '<meta name="robots" content="max-snippet:50">'}[url]
        return 200, url, "text/html", f"<html><head><title>A page about clinics in Tashkent</title>{head}</head><body><h1>Clinics</h1><p>{'word ' * 200}</p></body></html>"

    issues = {url: website.read_page(url, fetch)["issues"] for url in ("https://client.example/a", "https://client.example/b", "https://client.example/c")}
    assert "nosnippet" in issues["https://client.example/a"] and "nosnippet" in issues["https://client.example/b"]
    assert "nosnippet" not in issues["https://client.example/c"]
