"""Exercise the actual SDK data types without sending a network request."""
from google.genai import types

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
