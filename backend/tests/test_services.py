"""Wikipedia client (mocked HTTP), film cache keys and the demo quota."""

from __future__ import annotations

import httpx
import pytest

from app.services.film_cache import InMemoryFilmCache, normalize_title
from app.services.rate_limit import GenerationQuota, QuotaExceeded
from app.services.wikipedia import (
    FilmLookupError,
    WikipediaClient,
    pick_plot,
    split_sections,
    user_agent,
)

# Shaped like a real `prop=extracts&explaintext=1` answer.
EXTRACT = """Spirited Away is a 2001 Japanese animated fantasy film.

== Plot ==
Chihiro and her parents find an abandoned amusement park.

=== Escape ===
Chihiro frees her parents.

== Voice cast ==
Rumi Hiiragi as Chihiro.
"""


def test_split_sections_keeps_subsections_inside_their_section():
    lead, sections = split_sections(EXTRACT)
    assert lead == "Spirited Away is a 2001 Japanese animated fantasy film."
    assert list(sections) == ["plot", "voice cast"]
    assert "Chihiro frees her parents." in sections["plot"]
    assert "===" not in sections["plot"]
    assert pick_plot({"synopsis": "S"}) == "S"
    assert pick_plot({"reception": "R"}) == ""


def wiki(handler) -> WikipediaClient:
    return WikipediaClient(client=httpx.AsyncClient(transport=httpx.MockTransport(handler)))


async def test_find_film_picks_the_first_film_article_and_returns_its_plot():
    def handler(request: httpx.Request) -> httpx.Response:
        params = request.url.params
        if params.get("list") == "search":
            return httpx.Response(
                200,
                json={
                    "query": {
                        "search": [
                            {"title": "Spirited (song)", "snippet": "a pop song"},
                            {"title": "Spirited Away", "snippet": "2001 animated film"},
                        ]
                    }
                },
            )
        assert params["titles"] == "Spirited Away"
        return httpx.Response(
            200,
            json={
                "query": {
                    "pages": [
                        {
                            "title": "Spirited Away",
                            "fullurl": "https://en.wikipedia.org/wiki/Spirited_Away",
                            "extract": EXTRACT,
                        }
                    ]
                }
            },
        )

    page = await wiki(handler).find_film("Spirited Away")
    assert page is not None
    assert page.url == "https://en.wikipedia.org/wiki/Spirited_Away"
    assert page.plot.startswith("Chihiro and her parents")


async def test_find_film_returns_none_when_no_result_is_a_film():
    def handler(request):
        return httpx.Response(200, json={"query": {"search": [{"title": "Zzz", "snippet": ""}]}})

    assert await wiki(handler).find_film("Zzz") is None


async def test_wikipedia_403_explains_the_contact_setting():
    with pytest.raises(FilmLookupError, match="WIKIPEDIA_CONTACT"):
        await wiki(lambda request: httpx.Response(403)).find_film("Alien")


def test_user_agent_carries_the_contact_when_configured():
    assert "https://example.org/me" in user_agent("https://example.org/me")
    assert user_agent().startswith("CineAgent/")


async def test_film_cache_matches_titles_loosely():
    cache = InMemoryFilmCache()
    await cache.put("Amélie", {"title": "Amélie", "synopsis": "s"})
    assert normalize_title("  AMÉLIE! ") == "amelie"
    assert (await cache.get("amelie"))["title"] == "Amélie"


def test_quota_per_ip_is_a_sliding_hour():
    now = [1_000_000.0]
    quota = GenerationQuota(per_ip_per_hour=2, per_day=0, clock=lambda: now[0])
    quota.check_and_consume("1.1.1.1")
    quota.check_and_consume("1.1.1.1")
    quota.check_and_consume("2.2.2.2")  # other IPs are independent
    with pytest.raises(QuotaExceeded):
        quota.check_and_consume("1.1.1.1")
    now[0] += 3600
    quota.check_and_consume("1.1.1.1")
    assert quota.remaining("1.1.1.1") == 1


def test_daily_cap_applies_to_all_ips():
    quota = GenerationQuota(per_ip_per_hour=0, per_day=2, clock=lambda: 0.0)
    quota.check_and_consume("a")
    quota.check_and_consume("b")
    with pytest.raises(QuotaExceeded, match="daily limit"):
        quota.check_and_consume("c")
