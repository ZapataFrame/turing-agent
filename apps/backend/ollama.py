"""Isolated HTTP adapter for a local loopback Ollama instance."""

from __future__ import annotations

import asyncio
import ipaddress
import json
import math
from typing import Any
from urllib.parse import urlsplit

import aiohttp

ALLOWED_SCHEMES = frozenset({"http", "https"})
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


def _validate_loopback_base_url(base_url: str) -> str:
    if not isinstance(base_url, str) or not base_url.strip():
        raise ValueError("base_url must be a non-empty string")
    if base_url != base_url.strip():
        raise ValueError("base_url must not contain leading or trailing whitespace")

    parsed = urlsplit(base_url)
    if parsed.scheme.lower() not in ALLOWED_SCHEMES:
        raise ValueError("base_url scheme must be http or https")
    if parsed.username is not None or parsed.password is not None:
        raise ValueError("base_url must not contain credentials")
    if parsed.query or parsed.fragment:
        raise ValueError("base_url must not contain query parameters or fragments")
    if parsed.path not in ("", "/"):
        raise ValueError("base_url must not contain a path")

    hostname = parsed.hostname
    if not hostname:
        raise ValueError("base_url must specify a loopback host")

    is_loopback = hostname.lower() == "localhost"
    if not is_loopback:
        try:
            is_loopback = ipaddress.ip_address(hostname).is_loopback
        except ValueError:
            is_loopback = False
    if not is_loopback:
        raise ValueError("base_url must point exclusively to a loopback address")

    try:
        port = parsed.port
    except ValueError as exc:
        raise ValueError("base_url contains an invalid port") from exc
    if port is not None and port <= 0:
        raise ValueError("base_url port must be positive")

    return base_url.rstrip("/")


def _validate_model(model: str) -> str:
    if not isinstance(model, str) or not model:
        raise ValueError("model must be a non-empty string")
    if len(model) > MAX_MODEL_LENGTH:
        raise ValueError(f"model name exceeds {MAX_MODEL_LENGTH} characters")
    if any(ch.isspace() or ord(ch) < 32 for ch in model):
        raise ValueError("model name must not contain whitespace or control characters")
    return model


def _validate_timeout(timeout: float) -> float:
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
        timeout: float,
    ) -> None:
        if not isinstance(client, aiohttp.ClientSession):
            raise TypeError("client must be an aiohttp.ClientSession")
        if client.trust_env:
            raise ValueError("client must disable proxy/environment trust (trust_env=False)")

        self._client = client
        self._base_url = _validate_loopback_base_url(base_url)
        self._model = _validate_model(model)
        self._timeout = _validate_timeout(timeout)

    @property
    def base_url(self) -> str:
        return self._base_url

    @property
    def model(self) -> str:
        return self._model

    @property
    def timeout(self) -> float:
        return self._timeout

    async def chat(
        self,
        messages: list[dict[str, Any]],
        output_schema: dict[str, Any],
    ) -> dict[str, Any]:
        """Send a non-streaming structured chat request to the local Ollama instance."""
        sanitized_messages = _validate_messages(messages)
        validated_schema = _validate_output_schema(output_schema)
        payload = {
            "model": self._model,
            "messages": sanitized_messages,
            "stream": False,
            "format": validated_schema,
            "options": {"temperature": 0, "num_ctx": 4096, "num_predict": 128},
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
                        raise OllamaUnavailable("Ollama redirect response rejected")
                    if response.status != 200:
                        raise OllamaUnavailable(f"Ollama returned HTTP {response.status}")
                    raw_body = await _read_bounded_bytes(response, MAX_CHAT_RESPONSE_BYTES)
        except TimeoutError as exc:
            raise OllamaTimeout("Ollama chat request timed out") from exc
        except (aiohttp.ClientError, OSError) as exc:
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
        return any(_model_matches(self._model, entry) for entry in models)
