"""Source tests for experimental contracts; agent routes remain unavailable."""
import json

import pytest
from pydantic import ValidationError

from app.models.agent import ChatRequest, StepRequest
from app.services.gemini_gateway import GatewayUnavailable, parse_reply


@pytest.mark.parametrize("text", ["\ud800", "x\u0000y", "x\u007fy", "x\u0085y", "\u0085valid", "valid\u0085", "a\u202eb", "a\u2067b", "a\u200eb"])
def test_agent_request_rejects_malformed_or_hidden_controls(text):
    with pytest.raises(ValidationError):
        ChatRequest(external_processing_consent=True, language="en", message=text)
    with pytest.raises(ValidationError):
        StepRequest(external_processing_consent=True, language="en", task="read", observations=[text])
    with pytest.raises(ValidationError):
        StepRequest(external_processing_consent=True, language="en", task=text, observations=[])


def test_agent_request_keeps_multilingual_unicode_and_line_breaks():
    request = ChatRequest(external_processing_consent=True, language="hi", message="नमस्ते 👋\nशुरू करें")
    assert request.message == "नमस्ते 👋\nशुरू करें"
    request = StepRequest(external_processing_consent=True, language="hi", task="कृपया देखें", observations=["बटन\tखोलें"])
    assert request.observations == ["बटन\tखोलें"]


@pytest.mark.parametrize("text", ["private\u202espoof", "hidden\u0000text", "\ud800"])
def test_provider_text_or_action_with_unsafe_unicode_fails_closed(text):
    for mode, body in [
        ("chat", {"reply": text}),
        ("step", {"action": {"type": "SPEAK", "text": text}}),
        ("step", {"action": {"type": "TYPE", "target": {"kind": "node", "node_id": "n1"}, "text": text}}),
    ]:
        with pytest.raises(GatewayUnavailable) as failure:
            parse_reply(json.dumps(body, ensure_ascii=True), mode)
        assert "private" not in str(failure.value)


def test_provider_multilingual_text_is_not_removed():
    result = parse_reply(json.dumps({"reply": "नमस्ते 👋"}, ensure_ascii=True), "chat")
    assert result.reply == "नमस्ते 👋"
