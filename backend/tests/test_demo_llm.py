"""The scripted LLM behind the public offline demo (LLM_PROVIDER=fake)."""

from __future__ import annotations

import json

import pytest

from app.config import Settings
from app.services.demo_llm import DEMO_MODEL_NAME, demo_enrichment
from app.services.llm import build_llm
from app.services.wikipedia import FilmPage
from tests.conftest import FakeFilmSource, make_pipeline

TITANIC = FilmPage(
    title="Titanic (1997 film)",
    url="https://en.wikipedia.org/wiki/Titanic_(1997_film)",
    lead="Titanic is a 1997 American epic romance and disaster film directed by James "
    "Cameron. It stars Leonardo DiCaprio and Kate Winslet.",
    plot="In 1996, treasure hunter Brock Lovett searches the wreck of the Titanic. "
    "Rose recounts her voyage in 1912. She meets Jack, a poor artist, on board. "
    "They fall in love despite her fiance. The ship strikes an iceberg. "
    "Jack and Rose escape the sinking ship. Jack dies of hypothermia in the water. "
    "Rose is rescued by a lifeboat. Decades later, she drops the necklace into the sea.",
)


def demo_llm():
    return build_llm(Settings(_env_file=None, llm_provider="fake"))


def test_enrichment_reads_the_fetched_article_not_a_canned_film():
    user = f"Article: {TITANIC.title}\n\nIntroduction:\n{TITANIC.lead}\n\nPlot:\n{TITANIC.plot}"
    facts = json.loads(demo_enrichment("", user))

    assert facts["title"] == "Titanic (1997 film)"
    assert facts["year"] == "1997"
    assert facts["genre"] == "epic romance and disaster"
    assert facts["synopsis"].startswith("In 1996, treasure hunter Brock Lovett")
    assert facts["original_ending"].endswith("drops the necklace into the sea.")
    assert "Neo" not in json.dumps(facts)


def test_enrichment_uses_a_pasted_synopsis():
    user = "Title given by the user: My Film\n\nSynopsis:\nA cat finds a door. It opens."
    facts = json.loads(demo_enrichment("", user))
    assert facts["title"] == "My Film"
    assert facts["synopsis"] == "A cat finds a door. It opens."


@pytest.mark.parametrize(
    ("request_fields", "headline"),
    [
        (
            {"mode": "butterfly", "butterfly_change": "Jack finds a lifeboat seat"},
            "Titanic (1997 film): what if Jack finds a lifeboat seat?",
        ),
        ({"mode": "genre_swap", "target_genre": "comedy"}, "Titanic (1997 film), as a comedy"),
        (
            {"mode": "director_cut", "director": "nolan"},
            "Titanic (1997 film): the Christopher Nolan cut",
        ),
    ],
)
async def test_offline_demo_runs_every_mode_and_says_it_is_scripted(request_fields, headline):
    llm = demo_llm()
    source = FakeFilmSource({"titanic": TITANIC})
    state = await make_pipeline(llm, source).run({"title": "Titanic", **request_fields})

    assert state.get("error") is None
    result = state["result"]
    assert result["headline"] == headline
    assert "Offline demo" in result["ending"]
    assert result["film"]["original_ending"].endswith("into the sea.")
    assert result["scores"]["passed"] is True
    assert llm.model_name == DEMO_MODEL_NAME
