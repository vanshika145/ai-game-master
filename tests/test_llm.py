from pathlib import Path
import httpx
import pytest

from backend.config import settings
from backend.engine.world import World
from backend.llm.client import LLMUnavailableError, OpenAICompatibleClient, strip_thinking_tags
from backend.llm.narrator import narrate_turn
from backend.llm.parser import LLMOutputError, parse_player_input
from backend.models.schemas import ExecutedAction

WORLD_PATH = Path(__file__).resolve().parent.parent / "world.yaml"


@pytest.fixture
def world() -> World:
    return World.from_yaml(WORLD_PATH)


def test_strip_thinking_tags():
    raw = "<think>\nLet me reason about what the user wants.\n</think>\n{\"actions\": []}"
    assert strip_thinking_tags(raw) == '{"actions": []}'

    raw_upper = "<THINK>internal thought</THINK> You enter the foyer."
    assert strip_thinking_tags(raw_upper) == "You enter the foyer."


def test_parser_schema_validation_and_clarification_clears_actions(world: World, monkeypatch):
    state = world.create_initial_state()
    monkeypatch.setattr(settings, "mock_llm", False)

    def _fake_chat(self, messages, temperature=0.0):
        return (
            "<think>Ambiguous request.</think>\n"
            '{"actions": [{"type": "use", "args": {"item": "lantern"}}], '
            '"needs_clarification": true, "clarification_question": "Which item do you mean?"}'
        )

    monkeypatch.setattr(OpenAICompatibleClient, "chat", _fake_chat)
    res = parse_player_input("use it", state, world)
    assert res.needs_clarification is True
    assert res.actions == []
    assert res.clarification_question == "Which item do you mean?"


def test_parser_rejects_malformed_and_unsupported_output(world: World, monkeypatch):
    state = world.create_initial_state()
    monkeypatch.setattr(settings, "mock_llm", False)

    # Non-JSON output
    monkeypatch.setattr(OpenAICompatibleClient, "chat", lambda self, messages, temperature=0.0: "Sure! Go north.")
    with pytest.raises(LLMOutputError):
        parse_player_input("go north", state, world)

    # Unsupported action type ("attack")
    monkeypatch.setattr(
        OpenAICompatibleClient,
        "chat",
        lambda self, messages, temperature=0.0: '{"actions": [{"type": "attack", "args": {}}], "needs_clarification": false}',
    )
    with pytest.raises(LLMOutputError):
        parse_player_input("attack", state, world)


def test_narrator_receives_actual_execution_results(world: World, monkeypatch):
    state = world.create_initial_state()
    monkeypatch.setattr(settings, "mock_llm", False)
    captured_messages = []

    def _fake_chat(self, messages, temperature=0.4):
        captured_messages.extend(messages)
        return "The northern door is locked."

    monkeypatch.setattr(OpenAICompatibleClient, "chat", _fake_chat)
    executed = [
        ExecutedAction(
            type="move",
            args={"direction": "north"},
            valid=False,
            reason="The way north is locked. You need Iron Key.",
        )
    ]
    narration = narrate_turn(state, executed, world, needs_clarification=False)
    assert narration == "The northern door is locked."
    user_msg = captured_messages[-1]["content"]
    assert "'valid': False" in user_msg
    assert "Iron Key" in user_msg


def test_client_timeout_raises_llm_unavailable(monkeypatch):
    def _timeout_post(*args, **kwargs):
        raise httpx.ReadTimeout("timed out")

    monkeypatch.setattr(httpx.Client, "post", _timeout_post)
    client = OpenAICompatibleClient(base_url="http://localhost:11434/v1", model="qwen3:4b", timeout=1.0)
    with pytest.raises(LLMUnavailableError):
        client.chat([{"role": "user", "content": "hi"}])
