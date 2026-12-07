"""Tavily contract, outbound privacy, source integrity and routing regressions."""

import asyncio
import json
import socket
import unittest
from datetime import date, datetime, UTC
from unittest.mock import AsyncMock, Mock, patch

from apps.backend.conversation import Conversation, citation
from apps.backend.news_queries import dated_news_request, local_today, KIOSK_TIMEZONE
from apps.backend.web_search import (
    API_ORIGIN, MAX_RESPONSE_BYTES, TavilySearch, UnsafeSearch,
    WebSearchUnavailable, OutOfScopeSearch, public_destination, public_query, public_url,
)

URL = "https://www.upvictoria.edu.mx/aspirantes"
BODY = "El registro de aspirantes de la UPV para 2028 abre el 8 de febrero de 2028."
NEWS_QUESTION = "¿Qué noticias de la UPV hubo el día de ayer en Ciudad Victoria?"
NEWS_URL = "https://www.upvictoria.edu.mx/noticias/victoria"
NEWS_BODY = "El 29 de noviembre de 2026 se celebró una exposición técnica de la UPV en Ciudad Victoria."


class NewsDateTests(unittest.TestCase):
    def test_relative_days_cross_month_and_year(self):
        for question, today, expected in (
            (NEWS_QUESTION, date(2026, 11, 30), date(2026, 11, 29)),
            ("¿Qué pasó ayer en Ciudad Victoria?", date(2027, 1, 1), date(2026, 12, 31)),
            ("Noticias de hoy en Ciudad Victoria", date(2026, 3, 1), date(2026, 3, 1)),
            ("Noticias de anteayer en Ciudad Victoria", date(2026, 3, 1), date(2026, 2, 27)),
        ):
            with self.subTest(question=question, today=today):
                request = dated_news_request(question, today=today)
                self.assertEqual(request.day, expected)
                self.assertEqual(request.place, "ciudad victoria")
                self.assertIn(expected.isoformat(), request.query)
        self.assertIsNone(dated_news_request("¿Cuál es la misión de la UPV hoy?"))

    def test_uses_campus_calendar_day_instead_of_utc_day(self):
        instant = datetime(2026, 12, 1, 2, tzinfo=UTC)
        with patch("apps.backend.news_queries.datetime") as clock:
            clock.now.return_value = instant.astimezone(KIOSK_TIMEZONE)
            self.assertEqual(local_today(), date(2026, 11, 30))
            clock.now.assert_called_once_with(KIOSK_TIMEZONE)

    def test_requires_full_day_and_place_in_the_content(self):
        request = dated_news_request(NEWS_QUESTION, today=date(2026, 11, 30))
        for content in (NEWS_BODY, "Ciudad Victoria: exposición del 29/11/2026.",
                        "Exposición en Ciudad Victoria, 2026-11-29."):
            self.assertTrue(request.supports(content))
        for content in ("La UPV está en Ciudad Victoria y atiende cada día.",
                        NEWS_BODY.replace("29 de", "28 de"), NEWS_BODY.replace("Victoria", "Madero")):
            self.assertFalse(request.supports(content))


class Response:
    def __init__(self, body, status=200):
        self.body = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.status = status
        self.content = self

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        pass

    async def iter_chunked(self, size):
        for start in range(0, len(self.body), size):
            yield self.body[start:start + size]


class Client:
    def __init__(self, search=None, extract=None):
        self.responses = [
            search or Response({"results": [{"url": URL, "title": "Admisión 2028", "content": "NO USAR SNIPPET"}]}),
            extract or Response({"results": [{"url": URL, "raw_content": BODY}]}),
        ]
        self.calls = []

    def post(self, url, **kwargs):
        self.calls.append((url, kwargs))
        return self.responses.pop(0)


async def validated(url):
    return public_url(url)


def search(client=None, **kwargs):
    return TavilySearch(client or Client(), "technical-secret", enabled=True,
                        validate_destination=validated, **kwargs)


class WebSearchTests(unittest.IsolatedAsyncioTestCase):
    async def test_dated_news_uses_news_search_and_rejects_other_days_and_cities(self):
        for body, accepted in ((NEWS_BODY, True), (NEWS_BODY.replace("29 de", "28 de"), False),
                               (NEWS_BODY.replace("Victoria", "Madero"), False)):
            adapter = search(Client(search=Response({"results": [{"url": NEWS_URL, "title": "Noticias"}]}),
                                    extract=Response({"results": [{"url": NEWS_URL, "raw_content": body}]})))
            with patch("apps.backend.news_queries.local_today", return_value=date(2026, 11, 30)):
                matches = await adapter.retrieve(NEWS_QUESTION)
            self.assertEqual(bool(matches), accepted)
            payload = adapter.client.calls[0][1]["json"]
            self.assertEqual((payload["topic"], payload["start_date"], payload["end_date"]),
                             ("news", "2026-11-29", "2026-11-30"))
            self.assertIn("29 de noviembre de 2026", payload["query"])
            self.assertIn("Tamaulipas", payload["query"])
            self.assertIn("include_domains", payload)

    def test_full_institution_name_uses_same_domain_filter(self):
        _, institutional = public_query("¿Qué proyectos hay en la Universidad Politécnica de Victoria?")
        self.assertTrue(institutional)
        self.assertTrue(public_query('Noticias de la UPV del 2026-11-29')[1])

    async def test_fixed_api_auth_bounded_extraction_and_metadata(self):
        client = Client()
        adapter = search(client)
        matches = await adapter.retrieve("¿Cuándo abre el registro de la UPV en 2028?")
        self.assertEqual([url for url, _ in client.calls], [API_ORIGIN + "/search", API_ORIGIN + "/extract"])
        for _, request in client.calls:
            self.assertEqual(request["headers"], {"Authorization": "Bearer technical-secret"})
            self.assertFalse(request["allow_redirects"])
            self.assertIsNone(request["proxy"])
            self.assertIsNone(request["timeout"].total)
        payload = client.calls[0][1]["json"]
        self.assertIn("Universidad Politécnica de Victoria", payload["query"])
        self.assertIn("upvictoria.edu.mx", payload["include_domains"])
        self.assertFalse(payload["include_answer"])
        self.assertEqual(client.calls[1][1]["json"]["urls"], [URL])
        self.assertEqual(client.calls[1][1]["json"]["chunks_per_source"], 3)
        self.assertIn("UPV", client.calls[1][1]["json"]["query"])
        self.assertNotIn("timeout", client.calls[1][1]["json"])
        fragment, document = matches[0]
        self.assertEqual(document["content"], BODY)
        self.assertEqual(document["origin"], "web")
        self.assertEqual(document["validity"]["status"], "unknown")
        self.assertNotIn("technical-secret", json.dumps(matches))
        source = citation(fragment, document)
        self.assertFalse(adapter.eligible(source))
        adapter.remember([source])
        self.assertTrue(adapter.eligible(source))
        self.assertFalse(adapter.eligible(source | {"source_url": "https://example.org/forged"}))
        adapter.clear()
        self.assertFalse(adapter.eligible(source))

    async def test_admitted_http_alias_is_extracted_and_cited_only_as_https(self):
        http_url = URL.replace('https://', 'http://')
        client = Client(search=Response({'results':[{'url':http_url,'title':'Admisión UPV'}]}),
                        extract=Response({'results':[{'url':http_url,'raw_content':BODY}]}))
        matches = await search(client).retrieve('Registro UPV 2028')
        self.assertEqual(client.calls[1][1]['json']['urls'], [URL])
        self.assertEqual(matches[0][1]['source_url'], URL)
        with self.assertRaises(UnsafeSearch):
            public_url(http_url)

    async def test_person_search_prioritizes_exact_identity_and_bounds_profile_extraction(self):
        person = 'Dra. Alicia Vector Sintética'
        url = 'https://orcid.org/0000-0000-0000-0000'
        body = person + ' cursó su doctorado en la Universidad de Prueba.'
        client = Client(search=Response({'results':[
            {'url':URL,'title':'Noticias de doctorados UPV'}, {'url':url,'title':'Alicia Vector Sintética'}]}),
            extract=Response({'results':[{'url':url,'raw_content':body}]}))
        matches = await search(client).retrieve('¿Dónde cursó su doctorado Alicia Vector Sintética?', person=person)
        self.assertEqual(client.calls[1][1]['json']['urls'][0], url)
        self.assertEqual(client.calls[1][1]['json']['chunks_per_source'], 3)
        self.assertTrue(client.calls[0][1]['json']['query'].startswith('"Alicia Vector Sintética"'))
        self.assertEqual(matches[0][1]['content'], body)

    async def test_private_queries_never_leave_machine(self):
        adapter = search()
        for text in ("Busca mi matrícula 123456789", "Consulta a persona@example.org",
                     "Busca el token secreto", "Mi expediente de admisión", "soy Ana y quiero becas",
                     "Consulta https://127.0.0.1/", "teléfono 834 123 4567", "Busca el to\u200bken secreto de becas UPV"):
            with self.subTest(text=text), self.assertRaises(UnsafeSearch):
                await adapter.retrieve(text)
        self.assertEqual(adapter.client.calls, [])

    async def test_disabled_and_missing_credentials_never_call_provider(self):
        for enabled, key in ((False, "secret"), (True, "")):
            adapter = TavilySearch(Client(), key, enabled=enabled)
            with self.assertRaises(WebSearchUnavailable):
                await adapter.retrieve("¿Qué proyectos de admisión hay en la UPV?")
            self.assertEqual(adapter.client.calls, [])

    def test_rejects_non_public_urls_and_credentials(self):
        for url in ("http://example.org/", "https://localhost/", "https://127.0.0.1/",
                    "https://10.0.0.1/", "https://[::1]/", "https://169.254.169.254/",
                    "https://user:password@example.org/", "https://example.org:8080/",
                    "https://example.org\\@127.0.0.1/", "https://service.internal/",
                    "https://example.org/with space", "file:///etc/passwd"):
            with self.subTest(url=url), self.assertRaises(UnsafeSearch):
                public_url(url)
        self.assertEqual(public_url("https://example.org/read#text"), "https://example.org/read")

    async def test_dns_rejects_mixed_private_answers(self):
        rows = [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (ip, 443)) for ip in ("93.184.216.34", "127.0.0.1")]
        with patch.object(asyncio.get_running_loop(), "getaddrinfo", new=AsyncMock(return_value=rows)):
            with self.assertRaises(UnsafeSearch):
                await public_destination("https://example.org/")

    async def test_unread_failed_wrong_year_or_substituted_pages_cannot_be_cited(self):
        for extracted in ({"results": [], "failed_results": [{"url": URL}]},
                          {"results": [{"url": URL, "raw_content": BODY.replace("2028", "2027")}]},
                          {"results": [{"url": "https://example.org/other", "raw_content": BODY}]},
                          {"results": [{"url": URL, "content": BODY}]},
                          {"results": [{"url": URL, "raw_content": "x" * 100001}]}):
            with self.subTest(extracted=str(extracted)[:100]):
                adapter = search(Client(extract=Response(extracted)))
                self.assertEqual(await adapter.retrieve("Registro UPV 2028"), [])

    async def test_provider_faults_are_safe_and_do_not_follow_redirects(self):
        for response in (Response({"error": "technical-secret"}, 429), Response({}, 302),
                         Response({}, 401), Response(b"not JSON"), Response([]),
                         Response(b"x" * (MAX_RESPONSE_BYTES + 1)), Response({"results": {}})):
            with self.subTest(status=response.status):
                adapter = search(Client(search=response))
                with self.assertRaises(WebSearchUnavailable) as caught:
                    await adapter.retrieve("Registro UPV 2028")
                self.assertNotIn("technical-secret", str(caught.exception))
                self.assertEqual(len(adapter.client.calls), 1)

    async def test_institution_filter_and_two_page_limit(self):
        urls = ["https://upv.es/incorrect", "https://127.0.0.1/private"] + [
            f"https://www.upvictoria.edu.mx/page-{i}" for i in range(4)]
        adapter = search(Client(search=Response({"results": [{"url": url} for url in urls]}),
                                extract=Response({"results": []})))
        await adapter.retrieve("Registro UPV 2028")
        self.assertEqual(adapter.client.calls[1][1]["json"]["urls"], urls[2:4])
        self.assertEqual(await self.general_search_payload(), [])

    async def general_search_payload(self):
        adapter = search(Client(search=Response({"results": []})))
        with self.assertRaises(OutOfScopeSearch):
            await adapter.retrieve("¿Qué es la computación cuántica?")
        return adapter.client.calls


class WebRoutingTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.knowledge = Mock()
        self.knowledge.retrieve = AsyncMock(return_value=([], 1))
        self.knowledge.eligible.return_value = True
        self.model = Mock()
        self.model.chat = AsyncMock(return_value={"status": "answered", "picks": [1]})
        self.adapter = search()
        self.conversation = Conversation(self.knowledge, self.model, web_search=self.adapter)

    async def test_irrelevant_city_pdf_does_not_block_news_search(self):
        doc = {"content": "La universidad está en Ciudad Victoria y atiende cada día."}
        self.knowledge.retrieve.return_value = ([("fragment-pdf-1-1", doc)], 1)
        self.adapter.client = Client(search=Response({"results": [{"url": NEWS_URL, "title": "Noticias"}]}),
                                     extract=Response({"results": [{"url": NEWS_URL, "raw_content": NEWS_BODY}]}))
        with patch("apps.backend.news_queries.local_today", return_value=date(2026, 11, 30)):
            status, body, citations = await self.conversation.answer(NEWS_QUESTION, [])
        self.assertEqual(status, "answered")
        self.assertIn(NEWS_BODY, body)
        self.assertEqual(citations[0]["origin"], "web")
        self.assertNotIn("La universidad está", str(self.model.chat.call_args))
        self.assertIn("2026-11-29", str(self.model.chat.call_args))

    async def test_dated_local_news_retains_local_priority(self):
        doc = {"document_id": "local", "version": "1", "title": "Noticia local", "content": NEWS_BODY,
               "source_type": "official_public", "source_url": NEWS_URL, "publisher": "Fixture",
               "retrieved_at": "2026-11-30T12:00:00Z", "published_at": "2026-11-29",
               "provenance": {"source_location": "PDF, página 1"},
               "validity": {"status": "unknown", "applicable_period": None}}
        self.knowledge.retrieve.return_value = ([("fragment-pdf-1-1", doc)], 1)
        with patch("apps.backend.news_queries.local_today", return_value=date(2026, 11, 30)):
            status, body, citations = await self.conversation.answer(NEWS_QUESTION, [])
        self.assertEqual(status, "answered")
        self.assertIn(NEWS_BODY, body)
        self.assertNotIn("origin", citations[0])
        self.assertEqual(self.adapter.client.calls, [])

    async def test_coverage_miss_uses_read_page_and_eligible_citation(self):
        status, body, citations = await self.conversation.answer("¿Cuándo abre el registro UPV en 2028?", [])
        self.assertEqual(status, "answered")
        self.assertIn("8 de febrero", body)
        self.assertEqual(citations[0]["origin"], "web")
        self.assertTrue(self.conversation.eligible(citations))
        self.assertNotIn("NO USAR SNIPPET", str(self.model.chat.call_args))

    async def test_social_private_and_ambiguous_do_not_search(self):
        for text in ("Hola", "¿Cómo te llamas?", "Mis calificaciones", "¿Y cuándo cierra?", "ingreso"):
            with self.subTest(text=text):
                await self.conversation.answer(text, [])
        self.assertEqual(self.adapter.client.calls, [])

    async def test_local_evidence_does_not_search_even_when_model_fails(self):
        doc = {"document_id": "local", "version": "1", "title": "Impresora", "content":
               "La impresora utiliza cartuchos de tinta azul.", "source_type": "official_public",
               "source_url": "https://example.org/local", "publisher": "Ejemplo",
               "retrieved_at": "2026-11-30T12:00:00Z", "published_at": None,
               "provenance": {"source_location": "PDF, página 1"},
               "validity": {"status": "unknown", "applicable_period": None}}
        self.knowledge.retrieve.return_value = ([("fragment-pdf-1-1", doc)], 1)
        for failure in (None, TimeoutError()):
            self.model.chat.side_effect = failure
            if failure is None:
                result = await self.conversation.answer("¿Qué utiliza la impresora?", [])
                self.assertEqual(result[0], "answered")
            else:
                with self.assertRaises(TimeoutError):
                    await self.conversation.answer("¿Qué utiliza la impresora?", [])
            self.assertEqual(self.adapter.client.calls, [])

    async def test_broken_index_is_not_coverage_miss(self):
        self.knowledge.retrieve.side_effect = OSError("unavailable")
        with self.assertRaises(OSError):
            await self.conversation.answer("¿Cuándo abre el registro UPV en 2028?", [])
        self.assertEqual(self.adapter.client.calls, [])

    async def test_quota_and_unconfigured_are_explicit_abstentions(self):
        for adapter in (search(Client(search=Response({}, 429))), TavilySearch(Client(), "", enabled=True)):
            self.conversation.web_search = adapter
            status, text, citations = await self.conversation.answer("Registro UPV 2028", [])
            self.assertEqual((status, citations), ("no_evidence", []))
            self.assertIn("no está disponible", text)

    async def test_cancellation_propagates_to_search(self):
        started, cancelled = asyncio.Event(), asyncio.Event()
        async def pending(_):
            started.set()
            try:
                await asyncio.Event().wait()
            finally:
                cancelled.set()
        self.adapter.retrieve = pending
        task = asyncio.create_task(self.conversation.answer("Registro UPV 2028", []))
        await asyncio.wait_for(started.wait(), 1)
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task
        self.assertTrue(cancelled.is_set())
