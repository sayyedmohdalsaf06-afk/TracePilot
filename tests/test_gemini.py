"""Exercise the actual SDK data types without sending a network request."""
import pytest
from google.genai import types

from tracepilot.agent import ProviderFailure

from tracepilot.gemini import GeminiProvider


def test_sdk_preserves_function_call_history_and_ids(monkeypatch):
    for key in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "http_proxy", "https_proxy", "all_proxy"):
        monkeypatch.delenv(key, raising=False)
    provider = GeminiProvider("fixture-key", "fixture-model", "checkout", "Test")
    call = types.FunctionCall(name="get_database_status", args={}, id="call-1")
    content = types.Content(role="model", parts=[types.Part(function_call=call)])
    response = types.GenerateContentResponse(candidates=[types.Candidate(content=content)])
    captured = []
    def generate(**kwargs):
        captured.append(list(kwargs["contents"]))
        return response
    monkeypatch.setattr(provider.client.models, "generate_content", generate)
    try:
        first = provider.next_turn([])
        assert first.calls[0].name == "get_database_status"
        assert first.calls[0].call_id == "call-1"
        provider.next_turn([(first.calls[0], {"evidence_id": 1})])
        assert captured[1][1] == content
        assert captured[1][2].parts[0].function_response.id == "call-1"
    finally:
        provider.close()


@pytest.mark.parametrize(("code", "expected"), [
    (504, "provider_timeout"),
    (503, "provider_unavailable"),
    (400, "provider_invalid_request"),
])
def test_provider_error_status_is_sanitized(monkeypatch, code, expected):
    for key in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "http_proxy", "https_proxy", "all_proxy"):
        monkeypatch.delenv(key, raising=False)
    provider = GeminiProvider("fixture-key", "gemini-3.8-flash", "checkout", "Test")

    class UpstreamError(Exception):
        pass

    def fail(**kwargs):
        exc = UpstreamError("private upstream details")
        exc.code = code
        raise exc

    monkeypatch.setattr(provider.client.models, "generate_content", fail)
    try:
        assert provider.config.thinking_config.thinking_level == "LOW"
        assert provider.timeout_ms == 60_000
        with pytest.raises(ProviderFailure, match=expected):
            provider.next_turn([])
    finally:
        provider.close()
