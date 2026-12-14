"""The LangGraph pipeline, end to end with a scripted LLM."""

from __future__ import annotations

from app.services.llm import FakeLLM
from tests.conftest import BUTTERFLY, FakeFilmSource, critic_answer, make_pipeline


def agents_called(llm: FakeLLM) -> list[str]:
    return [c["role"] for c in llm.calls]


async def test_happy_path_runs_every_agent_once(llm, source):
    state = await make_pipeline(llm, source).run(BUTTERFLY)

    assert state.get("error") is None
    assert agents_called(llm) == ["enrichment", "analyst", "writer", "critic"]
    assert [s["agent"] for s in state["steps"]] == [
        "enrichment",
        "analyst",
        "writer",
        "critic",
        "formatter",
    ]
    result = state["result"]
    assert result["headline"] == "The Other Pill"
    assert result["mode_label"] == "Butterfly Effect"
    assert result["revisions"] == 0
    assert result["film"]["source_url"] == "https://en.wikipedia.org/wiki/The_Matrix"
    assert result["premise"] == "At “The pill choice”, one thing changes: Neo takes the blue pill."


async def test_low_score_triggers_one_revision_with_feedback():
    llm = FakeLLM({"critic": [critic_answer(3, "The ending ignores Trinity."), critic_answer(8)]})
    state = await make_pipeline(llm, max_revisions=1).run(BUTTERFLY)

    assert agents_called(llm).count("writer") == 2
    second_writer_prompt = [c for c in llm.calls if c["role"] == "writer"][1]["user"]
    assert "The ending ignores Trinity." in second_writer_prompt
    assert "Your previous draft" in second_writer_prompt
    assert state["result"]["revisions"] == 1
    assert state["result"]["score_history"] == [3.0, 8.0]


async def test_revisions_are_capped_even_if_score_stays_low():
    llm = FakeLLM({"critic": critic_answer(2)})
    state = await make_pipeline(llm, max_revisions=1).run(BUTTERFLY)

    assert agents_called(llm).count("writer") == 2
    assert state["result"]["scores"]["passed"] is False
    assert state.get("error") is None


async def test_unknown_film_stops_after_enrichment(llm):
    state = await make_pipeline(llm, FakeFilmSource(pages={})).run(
        {**BUTTERFLY, "title": "Nonexistent Film 3000"}
    )

    assert "Could not find" in state["error"]
    assert agents_called(llm) == []
    assert "result" not in state


async def test_stream_emits_steps_tokens_and_final_state(llm, source):
    events = [e async for e in make_pipeline(llm, source).stream(BUTTERFLY)]

    started = [e["agent"] for e in events if e["type"] == "step" and e["status"] == "started"]
    assert started == ["enrichment", "analyst", "writer", "critic", "formatter"]
    tokens = "".join(e["text"] for e in events if e["type"] == "token")
    assert tokens.startswith("# The Other Pill")
    assert events[-1]["type"] == "end"
    assert events[-1]["state"]["result"]["headline"] == "The Other Pill"
