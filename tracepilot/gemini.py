"""Google Gen AI SDK adapter; the backend alone dispatches investigation tools."""
import json
import os

from tracepilot.agent import Call, ProviderFailure, Report, SYSTEM_PROMPT, TOOLS, Turn

MODEL_TIMEOUT_MS = 60_000


class GeminiProvider:
    def __init__(self, api_key: str, model: str, service: str, problem: str):
        from google import genai
        from google.genai import types

        self.types = types
        self.model = model
        self.thinking_level = "LOW" if model.removeprefix("models/").startswith("gemini-3.") else None
        self.timeout_ms = MODEL_TIMEOUT_MS
        self.client = genai.Client(
            api_key=api_key,
            vertexai=False,
            http_options=types.HttpOptions(
                timeout=self.timeout_ms,
                retry_options=types.HttpRetryOptions(attempts=1),
            ),
        )
        self.history = [types.Content(role="user", parts=[
            types.Part.from_text(text=json.dumps({"service": service, "problem": problem}))
        ])]
        declarations = [
            types.FunctionDeclaration(name=name, description=description,
                                      parameters_json_schema=schema.model_json_schema())
            for name, (schema, _, description) in TOOLS.items()
        ]
        declarations.append(types.FunctionDeclaration(
            name="submit_report", description="Submit the final evidence-linked report and stop.",
            parameters_json_schema=Report.model_json_schema(),
        ))
        self.config = types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            tools=[types.Tool(function_declarations=declarations)],
            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
            tool_config=types.ToolConfig(function_calling_config=types.FunctionCallingConfig(mode="ANY")),
            max_output_tokens=4096,
            thinking_config=(types.ThinkingConfig(thinking_level=self.thinking_level)
                             if self.thinking_level else None),
        )

    def next_turn(self, results):
        types = self.types
        if results:
            parts = []
            for call, result in results:
                response = types.FunctionResponse(name=call.name, response=result, id=call.call_id)
                parts.append(types.Part(function_response=response))
            self.history.append(types.Content(role="tool", parts=parts))
        try:
            response = self.client.models.generate_content(
                model=self.model, contents=self.history, config=self.config,
            )
        except Exception as exc:
            code = getattr(exc, "code", None)
            if code in {401, 403}:
                error = "provider_access_denied"
            elif code == 429:
                error = "provider_rate_limited"
            elif code == 404:
                error = "provider_model_unavailable"
            elif code in {408, 504} or isinstance(exc, TimeoutError) or "timeout" in type(exc).__name__.lower():
                error = "provider_timeout"
            elif code in {500, 502, 503}:
                error = "provider_unavailable"
            elif code == 400:
                error = "provider_invalid_request"
            else:
                error = "provider_error"
            raise ProviderFailure(error) from None
        if not response.candidates or not response.candidates[0].content:
            raise ProviderFailure("provider_empty_response")
        content = response.candidates[0].content
        # Preserve original parts, including any model-generated thought signatures.
        self.history.append(content)
        calls = [
            Call(part.function_call.name or "", dict(part.function_call.args or {}), part.function_call.id)
            for part in content.parts or [] if part.function_call
        ]
        usage = response.usage_metadata
        return Turn(
            calls,
            getattr(usage, "prompt_token_count", None),
            getattr(usage, "candidates_token_count", None),
        )

    def close(self):
        self.client.close()


def provider_settings():
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    model = os.environ.get("GEMINI_MODEL", "").strip()
    if not key or not model:
        raise ProviderFailure("gemini_not_configured")
    return key, model


def make_provider(service: str, problem: str):
    key, model = provider_settings()
    try:
        return GeminiProvider(key, model, service, problem)
    except Exception:
        raise ProviderFailure("provider_configuration_error") from None
