"""Unit tests for the isolated local Ollama adapter."""

from __future__ import annotations

import asyncio
import json
import socket
import unittest
from typing import Any

import aiohttp
from aiohttp import web

from apps.backend.ollama import (
    MAX_CHAT_RESPONSE_BYTES,
    MAX_MESSAGES,
    MAX_MESSAGE_CHARS,
    Ollama,
    OllamaInvalidOutput,
    OllamaTimeout,
    OllamaUnavailable,
)

SAMPLE_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "status": {"type": "string", "enum": ["answered", "no_evidence"]},
        "text": {"type": "string"},
    },
    "required": ["status", "text"],
    "additionalProperties": False,
}

SAMPLE_MESSAGES: list[dict[str, str]] = [
    {"role": "system", "content": "Responde solo con la evidencia proporcionada."},
    {"role": "user", "content": "¿Qué correo aparece en la portada de Eclass?"},
]


async def _start_local_server(
    chat_handler: Any = None,
    tags_handler: Any = None,
) -> tuple[web.AppRunner, str]:
    app = web.Application()
    if chat_handler is not None:
        app.router.add_post("/api/chat", chat_handler)
    if tags_handler is not None:
        app.router.add_get("/api/tags", tags_handler)

    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "127.0.0.1", 0)
    await site.start()
    sockets = site._server.sockets  # type: ignore[union-attr]
    port = sockets[0].getsockname()[1]
    return runner, f"http://127.0.0.1:{port}"


def _unused_loopback_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


class OllamaValidationTests(unittest.IsolatedAsyncioTestCase):
    async def test_rejects_non_loopback_urls_and_bad_config(self) -> None:
        async with aiohttp.ClientSession() as session:
            bad_urls = [
                "",
                "http://0.0.0.0:11434",
                "http://192.168.1.50:11434",
                "http://example.com:11434",
                "http://localhost.evil.com:11434",
                "ftp://127.0.0.1:11434",
                "http://user:pass@127.0.0.1:11434",
                "http://127.0.0.1:11434/extra",
                "http://127.0.0.1:11434?x=1",
                "http://127.0.0.1:11434#frag",
            ]
            for url in bad_urls:
                with self.subTest(url=url):
                    with self.assertRaises(ValueError):
                        Ollama(session, url, "phi4-mini", 5.0)

            for good_url in (
                "http://127.0.0.1:11434",
                "http://localhost:11434/",
                "http://[::1]:11434",
            ):
                with self.subTest(good_url=good_url):
                    adapter = Ollama(session, good_url, "phi4-mini", 5.0)
                    self.assertFalse(adapter.base_url.endswith("/"))

            with self.assertRaises(ValueError):
                Ollama(session, "http://127.0.0.1:11434", "", 5.0)
            with self.assertRaises(ValueError):
                Ollama(session, "http://127.0.0.1:11434", "phi4 mini", 5.0)
            self.assertIsNone(Ollama(session, "http://127.0.0.1:11434", "phi4-mini", 0).timeout)
            with self.assertRaises(ValueError):
                Ollama(session, "http://127.0.0.1:11434", "phi4-mini", -1.0)
            with self.assertRaises(ValueError):
                Ollama(session, "http://127.0.0.1:11434", "phi4-mini", float("nan"))
            with self.assertRaises(ValueError):
                Ollama(session, "http://127.0.0.1:11434", "phi4-mini", True)  # type: ignore[arg-type]

    async def test_rejects_session_with_trust_env_enabled(self) -> None:
        async with aiohttp.ClientSession(trust_env=True) as session:
            with self.assertRaisesRegex(ValueError, "trust_env"):
                Ollama(session, "http://127.0.0.1:11434", "phi4-mini", 5.0)

    async def test_rejects_invalid_messages_and_schema(self) -> None:
        async with aiohttp.ClientSession() as session:
            adapter = Ollama(session, "http://127.0.0.1:11434", "phi4-mini", 5.0)

            with self.assertRaises(ValueError):
                await adapter.chat([], SAMPLE_SCHEMA)
            with self.assertRaises(ValueError):
                await adapter.chat(
                    [{"role": "tool", "content": "x"}],
                    SAMPLE_SCHEMA,
                )
            with self.assertRaises(ValueError):
                await adapter.chat(
                    [{"role": "user", "content": "x", "extra": "nope"}],
                    SAMPLE_SCHEMA,
                )
            with self.assertRaises(ValueError):
                await adapter.chat(
                    [{"role": "user", "content": "a" * (MAX_MESSAGE_CHARS + 1)}],
                    SAMPLE_SCHEMA,
                )
            with self.assertRaises(ValueError):
                await adapter.chat(
                    [{"role": "user", "content": "ok"}] * (MAX_MESSAGES + 1),
                    SAMPLE_SCHEMA,
                )
            with self.assertRaises(ValueError):
                await adapter.chat(SAMPLE_MESSAGES, {})
            with self.assertRaises(ValueError):
                await adapter.chat(SAMPLE_MESSAGES, {"type": "array"})


class OllamaIsolatedServerTests(unittest.IsolatedAsyncioTestCase):
    async def test_chat_success_sends_schema_and_parses_structured_output(self) -> None:
        captured: dict[str, Any] = {}

        async def handle_chat(request: web.Request) -> web.Response:
            captured["body"] = await request.json()
            return web.json_response(
                {
                    "model": "phi4-mini",
                    "done": True,
                    "message": {
                        "role": "assistant",
                        "content": json.dumps(
                            {"status": "answered", "text": "adm_eclass@upv.edu.mx"}
                        ),
                    },
                }
            )

        runner, base_url = await _start_local_server(chat_handler=handle_chat)
        try:
            async with aiohttp.ClientSession() as session:
                adapter = Ollama(session, base_url, "phi4-mini", 5.0)
                result = await adapter.chat(SAMPLE_MESSAGES, SAMPLE_SCHEMA)
        finally:
            await runner.cleanup()

        self.assertEqual(result, {"status": "answered", "text": "adm_eclass@upv.edu.mx"})
        self.assertEqual(captured["body"]["model"], "phi4-mini")
        self.assertIs(captured["body"]["stream"], False)
        self.assertIs(captured["body"]["think"], False)
        self.assertEqual(captured["body"]["format"], SAMPLE_SCHEMA)
        self.assertEqual(captured["body"]["messages"], SAMPLE_MESSAGES)

    async def test_chat_rejects_redirect_without_following(self) -> None:
        followed = False

        async def handle_chat(_request: web.Request) -> web.Response:
            raise web.HTTPFound("/redirected")

        async def handle_redirected(_request: web.Request) -> web.Response:
            nonlocal followed
            followed = True
            return web.json_response({"ok": True})

        app = web.Application()
        app.router.add_post("/api/chat", handle_chat)
        app.router.add_get("/redirected", handle_redirected)
        runner = web.AppRunner(app)
        await runner.setup()
        site = web.TCPSite(runner, "127.0.0.1", 0)
        await site.start()
        port = site._server.sockets[0].getsockname()[1]  # type: ignore[union-attr]
        base_url = f"http://127.0.0.1:{port}"

        try:
            async with aiohttp.ClientSession() as session:
                adapter = Ollama(session, base_url, "phi4-mini", 5.0)
                with self.assertRaises(OllamaUnavailable):
                    await adapter.chat(SAMPLE_MESSAGES, SAMPLE_SCHEMA)
        finally:
            await runner.cleanup()

        self.assertFalse(followed)

    async def test_chat_maps_http_error_and_unreachable_to_unavailable(self) -> None:
        async def handle_chat(_request: web.Request) -> web.Response:
            return web.Response(status=503, text="service down")

        runner, base_url = await _start_local_server(chat_handler=handle_chat)
        try:
            async with aiohttp.ClientSession() as session:
                adapter = Ollama(session, base_url, "phi4-mini", 5.0)
                with self.assertRaises(OllamaUnavailable):
                    await adapter.chat(SAMPLE_MESSAGES, SAMPLE_SCHEMA)
        finally:
            await runner.cleanup()

        closed_port = _unused_loopback_port()
        async with aiohttp.ClientSession() as session:
            adapter = Ollama(session, f"http://127.0.0.1:{closed_port}", "phi4-mini", 1.0)
            with self.assertRaises(OllamaUnavailable):
                await adapter.chat(SAMPLE_MESSAGES, SAMPLE_SCHEMA)

    async def test_chat_timeout_raises_ollama_timeout(self) -> None:
        async def handle_chat(_request: web.Request) -> web.Response:
            await asyncio.sleep(0.5)
            return web.json_response({})

        runner, base_url = await _start_local_server(chat_handler=handle_chat)
        try:
            async with aiohttp.ClientSession() as session:
                adapter = Ollama(session, base_url, "phi4-mini", 0.08)
                with self.assertRaises(OllamaTimeout):
                    await adapter.chat(SAMPLE_MESSAGES, SAMPLE_SCHEMA)
        finally:
            await runner.cleanup()

    async def test_chat_propagates_cancelled_error(self) -> None:
        started = asyncio.Event()
        release = asyncio.Event()

        async def handle_chat(_request: web.Request) -> web.Response:
            started.set()
            await release.wait()
            return web.json_response({})

        runner, base_url = await _start_local_server(chat_handler=handle_chat)
        try:
            async with aiohttp.ClientSession() as session:
                adapter = Ollama(session, base_url, "phi4-mini", 5.0)
                task = asyncio.create_task(adapter.chat(SAMPLE_MESSAGES, SAMPLE_SCHEMA))
                await started.wait()
                task.cancel()
                with self.assertRaises(asyncio.CancelledError):
                    await task
        finally:
            release.set()
            await runner.cleanup()

    async def test_chat_invalid_outputs_and_no_content_leak_in_errors(self) -> None:
        secret_marker = "SENSITIVE_VISITOR_TEXT_12345"
        cases = [
            ("non_json_outer", web.Response(text=f"not-json {secret_marker}")),
            (
                "incomplete_done_false",
                web.json_response(
                    {
                        "done": False,
                        "message": {
                            "role": "assistant",
                            "content": json.dumps({"status": "answered", "text": secret_marker}),
                        },
                    }
                ),
            ),
            (
                "non_json_content",
                web.json_response(
                    {"done": True, "message": {"role": "assistant", "content": secret_marker}}
                ),
            ),
            (
                "non_object_content",
                web.json_response(
                    {"done": True, "message": {"role": "assistant", "content": '["not-object"]'}}
                ),
            ),
            (
                "missing_required",
                web.json_response(
                    {
                        "done": True,
                        "message": {
                            "role": "assistant",
                            "content": json.dumps({"status": "answered"}),
                        },
                    }
                ),
            ),
            (
                "unexpected_additional_property",
                web.json_response(
                    {
                        "done": True,
                        "message": {
                            "role": "assistant",
                            "content": json.dumps(
                                {"status": "answered", "text": secret_marker, "extra": 1}
                            ),
                        },
                    }
                ),
            ),
        ]

        for name, response_obj in cases:
            with self.subTest(case=name):
                async def handle_chat(
                    _request: web.Request,
                    resp: web.Response = response_obj,
                ) -> web.Response:
                    return resp

                runner, base_url = await _start_local_server(chat_handler=handle_chat)
                try:
                    async with aiohttp.ClientSession() as session:
                        adapter = Ollama(session, base_url, "phi4-mini", 5.0)
                        with self.assertRaises(OllamaInvalidOutput) as ctx:
                            await adapter.chat(SAMPLE_MESSAGES, SAMPLE_SCHEMA)
                        self.assertNotIn(secret_marker, str(ctx.exception))
                finally:
                    await runner.cleanup()

    async def test_chat_rejects_oversized_response(self) -> None:
        async def handle_chat(_request: web.Request) -> web.Response:
            return web.Response(body=b"x" * (MAX_CHAT_RESPONSE_BYTES + 1))

        runner, base_url = await _start_local_server(chat_handler=handle_chat)
        try:
            async with aiohttp.ClientSession() as session:
                adapter = Ollama(session, base_url, "phi4-mini", 5.0)
                with self.assertRaises(OllamaInvalidOutput):
                    await adapter.chat(SAMPLE_MESSAGES, SAMPLE_SCHEMA)
        finally:
            await runner.cleanup()

    async def test_health_checks_model_presence_errors_and_cancellation(self) -> None:
        async def handle_tags_present(_request: web.Request) -> web.Response:
            return web.json_response({"models": [{"name": "phi4-mini:latest"}]})

        runner, base_url = await _start_local_server(tags_handler=handle_tags_present)
        try:
            async with aiohttp.ClientSession() as session:
                self.assertTrue(await Ollama(session, base_url, "phi4-mini", 5.0).health())
                self.assertTrue(await Ollama(session, base_url, "phi4-mini:latest", 5.0).health())
                self.assertFalse(await Ollama(session, base_url, "llama3.1", 5.0).health())
        finally:
            await runner.cleanup()

        closed_port = _unused_loopback_port()
        async with aiohttp.ClientSession() as session:
            self.assertFalse(
                await Ollama(session, f"http://127.0.0.1:{closed_port}", "phi4-mini", 1.0).health()
            )

        started = asyncio.Event()
        release = asyncio.Event()

        async def handle_tags_hang(_request: web.Request) -> web.Response:
            started.set()
            await release.wait()
            return web.json_response({"models": []})

        runner, base_url = await _start_local_server(tags_handler=handle_tags_hang)
        try:
            async with aiohttp.ClientSession() as session:
                adapter = Ollama(session, base_url, "phi4-mini", 5.0)
                task = asyncio.create_task(adapter.health())
                await started.wait()
                task.cancel()
                with self.assertRaises(asyncio.CancelledError):
                    await task
        finally:
            release.set()
            await runner.cleanup()

    async def test_chat_caches_digest_health_within_ttl(self) -> None:
        digest = "a" * 64
        tags_calls = 0

        async def handle_tags(_request: web.Request) -> web.Response:
            nonlocal tags_calls
            tags_calls += 1
            return web.json_response({"models": [{"name": "phi4-mini:latest", "digest": digest}]})

        async def handle_chat(_request: web.Request) -> web.Response:
            return web.json_response({
                "model": "phi4-mini",
                "done": True,
                "message": {"role": "assistant", "content": json.dumps({"status": "answered", "text": "ok"})},
            })

        runner, base_url = await _start_local_server(chat_handler=handle_chat, tags_handler=handle_tags)
        try:
            async with aiohttp.ClientSession() as session:
                adapter = Ollama(session, base_url, "phi4-mini", 5.0, model_digest=digest, health_cache_ttl=30.0)
                await adapter.chat(SAMPLE_MESSAGES, SAMPLE_SCHEMA)
                await adapter.chat(SAMPLE_MESSAGES, SAMPLE_SCHEMA)
                self.assertEqual(tags_calls, 1)
                self.assertTrue(await adapter.health())
                self.assertEqual(tags_calls, 2)
        finally:
            await runner.cleanup()


if __name__ == "__main__":
    unittest.main()
