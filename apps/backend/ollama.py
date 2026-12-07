"""Isolated HTTP adapter for a local loopback Ollama instance."""

from __future__ import annotations

import asyncio
import json
import math
import re
import time
from typing import Any

import aiohttp

from .local_http import loopback_origin

ALLOWED_ROLES = frozenset({"system", "user", "assistant"})
MAX_MODEL_LENGTH = 256
MAX_TIMEOUT_SECONDS = 300.0
MAX_MESSAGES = 64
MAX_MESSAGE_CHARS = 32_768
MAX_TOTAL_CHARS = 131_072
MAX_SCHEMA_BYTES = 65_536
MAX_CHAT_RESPONSE_BYTES = 1_048_576
MAX_HEALTH_RESPONSE_BYTES = 262_144
READ_CHUNK_BYTES = 8_192


class OllamaError(Exception):
    """Base error for Ollama adapter failures."""


class OllamaUnavailable(OllamaError):
    """Raised when the local Ollama service cannot serve the request."""


class OllamaTimeout(OllamaError):
    """Raised when an Ollama request exceeds its configured timeout."""


class OllamaInvalidOutput(OllamaError):
    """Raised when Ollama returns malformed, oversized, or non-conforming output."""


def _validate_model(model: str) -> str:
    if not isinstance(model, str) or not model:
        raise ValueError("model must be a non-empty string")
    if len(model) > MAX_MODEL_LENGTH:
        raise ValueError(f"model name exceeds {MAX_MODEL_LENGTH} characters")
    if any(ch.isspace() or ord(ch) < 32 for ch in model):
        raise ValueError("model name must not contain whitespace or control characters")
    if model.casefold().endswith((":cloud", "-cloud")):
        raise ValueError("Only local model tags are allowed")
    return model


def _validate_timeout(timeout: float | None) -> float | None:
    if timeout is None or (type(timeout) in (int, float) and timeout == 0):
        return None
    if isinstance(timeout, bool) or not isinstance(timeout, (int, float)):
        raise ValueError("timeout must be a finite positive number")
    timeout_value = float(timeout)
    if not math.isfinite(timeout_value) or timeout_value <= 0 or timeout_value > MAX_TIMEOUT_SECONDS:
        raise ValueError(f"timeout must be in (0, {MAX_TIMEOUT_SECONDS}] seconds")
    return timeout_value


def _validate_messages(messages: list[dict[str, Any]]) -> list[dict[str, str]]:
    if not isinstance(messages, list) or not messages:
        raise ValueError("messages must be a non-empty list")
    if len(messages) > MAX_MESSAGES:
        raise ValueError(f"messages exceeds maximum count of {MAX_MESSAGES}")

    sanitized: list[dict[str, str]] = []
    total_chars = 0
    for index, item in enumerate(messages):
        if not isinstance(item, dict):
            raise ValueError(f"messages[{index}] must be a dict")
        if set(item.keys()) != {"role", "content"}:
            raise ValueError(f"messages[{index}] must contain only 'role' and 'content'")
        role = item["role"]
        content = item["content"]
        if not isinstance(role, str) or role not in ALLOWED_ROLES:
            raise ValueError(f"messages[{index}].role must be one of {sorted(ALLOWED_ROLES)}")
        if not isinstance(content, str) or not content:
            raise ValueError(f"messages[{index}].content must be a non-empty string")
        if len(content) > MAX_MESSAGE_CHARS:
            raise ValueError(
                f"messages[{index}].content exceeds maximum length of {MAX_MESSAGE_CHARS} characters"
            )
        total_chars += len(content)
        if total_chars > MAX_TOTAL_CHARS:
            raise ValueError(f"total message length exceeds {MAX_TOTAL_CHARS} characters")
        sanitized.append({"role": role, "content": content})
    return sanitized


def _validate_output_schema(output_schema: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(output_schema, dict) or not output_schema:
        raise ValueError("output_schema must be a non-empty dict")
    schema_type = output_schema.get("type")
    if schema_type is not None and schema_type != "object":
        raise ValueError("output_schema.type must be 'object' when specified")
    try:
        encoded = json.dumps(output_schema, allow_nan=False).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise ValueError("output_schema must be JSON-serializable without NaN/Infinity") from exc
    if len(encoded) > MAX_SCHEMA_BYTES:
        raise ValueError(f"output_schema exceeds maximum size of {MAX_SCHEMA_BYTES} bytes")
    return output_schema


async def _read_bounded_bytes(response: aiohttp.ClientResponse, max_bytes: int) -> bytes:
    content_length = response.headers.get("Content-Length")
    if content_length is not None:
        try:
            declared = int(content_length)
        except ValueError as exc:
            raise OllamaInvalidOutput("Ollama returned an invalid Content-Length header") from exc
        if declared < 0 or declared > max_bytes:
            raise OllamaInvalidOutput("Ollama response exceeds maximum allowed size")

    buffer = bytearray()
    async for chunk in response.content.iter_chunked(READ_CHUNK_BYTES):
        buffer.extend(chunk)
        if len(buffer) > max_bytes:
            raise OllamaInvalidOutput("Ollama response exceeds maximum allowed size")
    return bytes(buffer)


def _model_matches(configured_model: str, entry: Any) -> bool:
    if not isinstance(entry, dict):
        return False
    expected = {configured_model}
    if ":" not in configured_model:
        expected.add(f"{configured_model}:latest")
    for field in ("name", "model"):
        value = entry.get(field)
        if isinstance(value, str) and value in expected:
            return True
    return False


def _validate_structured_payload(parsed: Any, output_schema: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(parsed, dict):
        raise OllamaInvalidOutput("Ollama structured output must be a JSON object")

    required = output_schema.get("required")
    if isinstance(required, list):
        missing = [key for key in required if isinstance(key, str) and key not in parsed]
        if missing:
            raise OllamaInvalidOutput("Ollama structured output is missing required fields")

    if output_schema.get("additionalProperties") is False:
        properties = output_schema.get("properties")
        if isinstance(properties, dict):
            extra = [key for key in parsed if key not in properties]
            if extra:
                raise OllamaInvalidOutput("Ollama structured output contains unexpected fields")

    return parsed


class Ollama:
    """Async adapter for local Ollama /api/chat and /api/tags endpoints.

    This adapter never persists prompts or model responses and never echoes
    conversation text into exception messages.
    """

    def __init__(
        self,
        client: aiohttp.ClientSession,
        base_url: str,
        model: str,
        timeout: float | None,
        model_digest: str | None = None,
        health_cache_ttl: float = 30.0,
    ) -> None:
        if not isinstance(client, aiohttp.ClientSession):
            raise TypeError("client must be an aiohttp.ClientSession")
        if client.trust_env:
            raise ValueError("client must disable proxy/environment trust (trust_env=False)")

        self._client = client
        self._base_url = loopback_origin(base_url, "base_url")
        self._model = _validate_model(model)
        self._timeout = _validate_timeout(timeout)
        if model_digest is not None and (
            not isinstance(model_digest, str) or not re.fullmatch(r"[a-f0-9]{64}", model_digest)
        ):
            raise ValueError("model_digest must be a lowercase SHA-256 digest")
        self._model_digest = model_digest
        if isinstance(health_cache_ttl, bool) or not isinstance(health_cache_ttl, (int, float)) or not math.isfinite(health_cache_ttl) or health_cache_ttl < 0:
            raise ValueError("health_cache_ttl must be a non-negative finite number")
        self._health_cache_ttl = float(health_cache_ttl)
        self._digest_verified_until = 0.0
        # Presentation plans contain only enum values and indices, never facts,
        # visitor text, audio or a conversation history.
        self.presentation_plans: dict[tuple[str, str, str], dict[str, Any]] = {}

    @property
    def base_url(self) -> str:
        return self._base_url

    @property
    def model(self) -> str:
        return self._model

    @property
    def timeout(self) -> float | None:
        return self._timeout

    async def _ensure_model_digest(self) -> bool:
        if not self._model_digest:
            return True
        if self._health_cache_ttl > 0 and time.monotonic() < self._digest_verified_until:
            return True
        return await self.health()

    async def chat(
        self,
        messages: list[dict[str, Any]],
        output_schema: dict[str, Any],
        *, _num_predict: int = 128,
    ) -> dict[str, Any]:
        """Send a non-streaming structured chat request to the local Ollama instance."""
        sanitized_messages = _validate_messages(messages)
        if self._model_digest and not await self._ensure_model_digest():
            raise OllamaUnavailable("The configured local model digest is unavailable")
        validated_schema = _validate_output_schema(output_schema)
        payload = {
            "model": self._model,
            "messages": sanitized_messages,
            "stream": False,
            "think": False,
            "format": validated_schema,
            "options": {"temperature": 0, "num_ctx": 4096, "num_predict": _num_predict},
            "keep_alive": "10m",
        }
        request_timeout = aiohttp.ClientTimeout(total=self._timeout)

        try:
            async with asyncio.timeout(self._timeout):
                async with self._client.post(
                    f"{self._base_url}/api/chat",
                    json=payload,
                    proxy=None,
                    allow_redirects=False,
                    timeout=request_timeout,
                ) as response:
                    if 300 <= response.status < 400:
                        self._digest_verified_until = 0.0
                        raise OllamaUnavailable("Ollama redirect response rejected")
                    if response.status != 200:
                        self._digest_verified_until = 0.0
                        raise OllamaUnavailable(f"Ollama returned HTTP {response.status}")
                    raw_body = await _read_bounded_bytes(response, MAX_CHAT_RESPONSE_BYTES)
        except TimeoutError as exc:
            self._digest_verified_until = 0.0
            raise OllamaTimeout("Ollama chat request timed out") from exc
        except (aiohttp.ClientError, OSError) as exc:
            self._digest_verified_until = 0.0
            raise OllamaUnavailable("Ollama service is unavailable") from exc

        try:
            outer = json.loads(raw_body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise OllamaInvalidOutput("Ollama returned malformed JSON") from exc

        if not isinstance(outer, dict):
            raise OllamaInvalidOutput("Ollama response payload must be a JSON object")
        if outer.get("done") is False:
            raise OllamaInvalidOutput("Ollama returned an incomplete response")

        message = outer.get("message")
        if not isinstance(message, dict):
            raise OllamaInvalidOutput("Ollama response is missing message object")

        content = message.get("content")
        if not isinstance(content, str) or not content.strip():
            raise OllamaInvalidOutput("Ollama response message content is missing or empty")

        try:
            parsed_content = json.loads(content)
        except json.JSONDecodeError as exc:
            raise OllamaInvalidOutput("Ollama message content is not valid JSON") from exc

        return _validate_structured_payload(parsed_content, validated_schema)

    async def compose(self, messages: list[dict[str, Any]], output_schema: dict[str, Any]) -> dict[str, Any]:
        """Choose a short presentation plan without imposing a separate deadline."""
        return await self.chat(messages, output_schema, _num_predict=48)

    async def classify_safety(self, messages, output_schema):
        return await self.chat(messages, output_schema, _num_predict=48)

    async def rewrite(self, messages, output_schema):
        return await self.chat(messages, output_schema, _num_predict=768)

    async def verify(self, messages, output_schema):
        return await self.chat(messages, output_schema, _num_predict=96)

    async def health(self) -> bool:
        """Return True if local Ollama responds on loopback and lists the configured model."""
        request_timeout = aiohttp.ClientTimeout(total=self._timeout)
        try:
            async with asyncio.timeout(self._timeout):
                async with self._client.get(
                    f"{self._base_url}/api/tags",
                    proxy=None,
                    allow_redirects=False,
                    timeout=request_timeout,
                ) as response:
                    if response.status != 200:
                        return False
                    raw_body = await _read_bounded_bytes(response, MAX_HEALTH_RESPONSE_BYTES)
        except (TimeoutError, aiohttp.ClientError, OSError, OllamaInvalidOutput):
            return False

        try:
            payload = json.loads(raw_body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            return False

        if not isinstance(payload, dict):
            return False
        models = payload.get("models")
        if not isinstance(models, list):
            return False
        healthy = any(
            _model_matches(self._model, entry)
            and not entry.get("remote_model") and not entry.get("remote_host")
            and (self._model_digest is None or entry.get("digest") == self._model_digest)
            for entry in models
        )
        self._digest_verified_until = (
            time.monotonic() + self._health_cache_ttl if healthy and self._health_cache_ttl > 0 else 0.0
        )
        return healthy
