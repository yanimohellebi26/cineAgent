"""Agent-level rules that must not regress: scoring, routing, prompts, output cleaning."""

from __future__ import annotations

import pytest

from app.agents.analyst import mode_task
from app.agents.common import AgentError, guarded
from app.agents.critic import critique_from_json, needs_revision, overall_score
from app.agents.enrichment import facts_from_json
from app.agents.formatter import split_title
from app.agents.state import Mode
from app.agents.writer import build_prompt, clean_draft


def test_overall_score_is_the_weighted_mean_not_the_models_arithmetic():
    scores = {"coherence": 10, "creativity": 0, "fidelity": 10, "surprise": 0}
    assert overall_score(scores) == 5.5  # 0.30*10 + 0.25*10


def test_critique_clamps_scores_and_applies_threshold():
    critique = critique_from_json(
        {"coherence": 14, "creativity": "7", "fidelity": -2, "surprise": None, "overall": 10},
        threshold=6,
    )
    assert (critique["coherence"], critique["creativity"], critique["fidelity"]) == (10, 7, 0)
    assert critique["surprise"] == 0
    assert critique["overall"] == 4.8  # the model's "overall": 10 is ignored
    assert critique["passed"] is False


@pytest.mark.parametrize(
    ("passed_flags", "max_revisions", "expected"),
    [
        ([True], 1, False),
        ([False], 1, True),
        ([False, False], 1, False),
        ([False, False], 2, True),
        ([False], 0, False),
    ],
)
def test_needs_revision(passed_flags, max_revisions, expected):
    state = {"critiques": [{"passed": p} for p in passed_flags]}
    assert needs_revision(state, max_revisions) is expected


@pytest.mark.parametrize(
    ("mode", "extra", "needle"),
    [
        (Mode.BUTTERFLY, {"butterfly_change": "Rose lets go"}, "Rose lets go"),
        (Mode.GENRE_SWAP, {"target_genre": "western"}, "western"),
        (Mode.DIRECTOR_CUT, {"director": "kubrick"}, "Stanley Kubrick"),
    ],
)
def test_analyst_task_carries_the_users_choice(mode, extra, needle):
    assert needle in mode_task({"mode": mode, **extra})


def test_writer_prompt_includes_feedback_only_on_revision():
    state = {
        "mode": Mode.GENRE_SWAP,
        "target_genre": "horror",
        "film": {"title": "Up", "synopsis": "s"},
        "analysis": {"plan": "1. beat", "chosen_divergence": "the house lifts off"},
        "critiques": [],
    }
    first = build_prompt(state)
    assert "horror" in first and "the house lifts off" in first
    assert "previous draft" not in first

    revised = build_prompt(
        {
            **state,
            "draft": "# Old\n\ntext",
            "critiques": [{"overall": 4.0, "feedback": "More dread.", "plot_holes": ["x"]}],
        }
    )
    assert "More dread." in revised and "# Old" in revised


def test_clean_draft_adds_missing_title_and_rejects_empty():
    assert clean_draft("Body only.\n\n\n\nMore.") == "# Alternate Ending\n\nBody only.\n\nMore."
    with pytest.raises(AgentError):
        clean_draft("   ")
    assert split_title("# The End\n\nText") == ("The End", "Text")


def test_enrichment_drops_malformed_characters_and_requires_a_synopsis():
    facts = facts_from_json(
        {"synopsis": "s", "characters": [{"name": "Ripley"}, {"role": "no name"}, "junk"]},
        fallback_title="Alien",
    )
    assert facts["title"] == "Alien"
    assert [c["name"] for c in facts["characters"]] == ["Ripley"]
    with pytest.raises(AgentError):
        facts_from_json({"title": "Alien"}, fallback_title="Alien")


async def test_guarded_hides_unexpected_exception_details():
    async def boom(state, emit):
        raise RuntimeError("secret sk-123 in provider error")

    update = await guarded("critic", boom)({})
    assert update["error"] == "The critic agent failed (RuntimeError)."
    assert "sk-123" not in update["steps"][0]["summary"]
