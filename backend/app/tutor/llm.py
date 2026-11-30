"""The model layer, kept behind one small interface so the provider can change (D8).

D8 (2026-10-26): a paid API with zero data retention; AWS Bedrock is the leading
candidate. Bedrock's Converse API is the same call for every model family it hosts, so
switching between Claude, Llama, Mistral etc. is a model-id change in config.
"""

import json
import re
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Literal, Protocol

from app.config import settings


@dataclass(frozen=True)
class Message:
    role: Literal["user", "assistant"]
    text: str


@dataclass(frozen=True)
class LLMResult:
    text: str
    model: str
    input_tokens: int | None = None
    output_tokens: int | None = None


class LLMError(Exception):
    pass


class LLMClient(Protocol):
    def complete(
        self, system: str, messages: list[Message], max_tokens: int, temperature: float = 0.3
    ) -> LLMResult: ...


class BedrockClient:
    """AWS Bedrock (Converse API). Credentials come from the standard AWS chain
    (environment, profile or instance role). Bedrock stores no prompts or outputs unless
    model-invocation logging is switched on for the account; keep it off."""

    def __init__(self, model_id: str, region: str) -> None:
        if not model_id:
            raise LLMError("BEDROCK_MODEL_ID is not set")
        import boto3

        self.model_id = model_id
        self._client = boto3.client("bedrock-runtime", region_name=region)

    def complete(
        self, system: str, messages: list[Message], max_tokens: int, temperature: float = 0.3
    ) -> LLMResult:
        try:
            response = self._client.converse(
                modelId=self.model_id,
                system=[{"text": system}],
                messages=[{"role": m.role, "content": [{"text": m.text}]} for m in messages],
                inferenceConfig={"maxTokens": max_tokens, "temperature": temperature},
            )
        except Exception as exc:  # network, throttling, access, validation
            raise LLMError(str(exc)) from exc
        blocks = response["output"]["message"]["content"]
        text = "".join(block.get("text", "") for block in blocks)
        usage = response.get("usage", {})
        return LLMResult(
            text=text,
            model=self.model_id,
            input_tokens=usage.get("inputTokens"),
            output_tokens=usage.get("outputTokens"),
        )


class FakeClient:
    """Deterministic stand-in for development and tests. `responder` maps
    (system, messages) to the reply text."""

    def __init__(
        self,
        responder: Callable[[str, list[Message]], str] | None = None,
        model: str = "fake-model",
    ) -> None:
        self.responder = responder or (lambda _s, _m: "Shabash! Chalo agla sawal karte hain.")
        self.model = model
        self.calls: list[tuple[str, list[Message]]] = []

    def complete(
        self, system: str, messages: list[Message], max_tokens: int, temperature: float = 0.3
    ) -> LLMResult:
        self.calls.append((system, messages))
        return LLMResult(text=self.responder(system, messages), model=self.model)


def get_llm_client() -> LLMClient:
    if settings.llm_provider == "bedrock":
        return BedrockClient(settings.bedrock_model_id, settings.bedrock_region)
    if settings.llm_provider == "fake" and settings.is_development:
        return FakeClient()
    raise LLMError(f"no LLM provider configured for env={settings.env}")


def parse_json_object(text: str) -> dict[str, Any] | None:
    """The first {...} object in a model reply, or None."""
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if match is None:
        return None
    try:
        value = json.loads(match.group(0))
    except json.JSONDecodeError:
        return None
    return value if isinstance(value, dict) else None
