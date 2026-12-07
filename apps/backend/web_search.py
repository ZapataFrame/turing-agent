"""Bounded Tavily search/extraction; no arbitrary outbound HTTP from the kiosk."""

import asyncio
import ipaddress
import json
import re
import socket
from datetime import UTC, datetime, timedelta, date
from hashlib import sha256
from urllib.parse import urlsplit, urlunsplit

import aiohttp

from .query_context import normalized
from .query_progress import report_phase
from .news_queries import dated_news_request
from .answer_policy import scope, relevant, meaningful, requested_field
from .safety import plain as policy_plain

API_ORIGIN = 'https://api.tavily.com'
MAX_RESPONSE_BYTES = 1024 * 1024
INSTITUTION_DOMAINS = ('upvictoria.edu.mx', 'upv.edu.mx', 'tamaulipas.gob.mx', 'gob.mx')
ACADEMIC_DOMAINS = ('orcid.org', 'tecnm.mx', 'edu.mx')


class WebSearchUnavailable(Exception):
    """A safe error category; never includes credentials or provider payloads."""


class UnsafeSearch(ValueError):
    pass


class OutOfScopeSearch(ValueError):
    pass


def public_query(question, *, person=None):
    """Reject private/account queries before any external request."""
    text = ' '.join(question.split())
    plain = policy_plain(text)
    plain = re.sub(r'^(?:por favor[, ]*|puedes decirme |me puedes decir |quiero saber )+', '', plain)
    private_attribute = re.search(r'\b(?:fecha de nacimiento|cumple\s*anos|celular|telefono personal|numero personal|'
                                  r'whatsapp personal|direccion particular|donde vive)\b', plain)
    private_age = bool(re.search(r'\bedad\b', plain) and not re.search(r'\b(?:minima|maxima|admision|ingresar|aspirantes)\b', plain))
    def hide_date(match):
        try:
            date.fromisoformat(match[0])
            return 'fecha'
        except ValueError:
            return match[0]
    phone_checked = re.sub(r'\b20\d{2}-\d{2}-\d{2}\b', hide_date, plain)
    if (not 3 <= len(text) <= 400 or re.search(r'https?://|www\.|@|\b\d[\d .()+-]{7,}\d\b', phone_checked)
            or private_attribute or private_age
            or re.search(r'\b[a-z]{4}\d{6}[a-z0-9]{8}\b', plain)
            or re.search(r'\b(?:mi|mis|yo|soy|tengo|vivo|matricula|matriculas|calificacion|calificaciones|'
                         r'expediente|expedientes|contrasena|password|credencial|credenciales|token|api_key)\b', plain)):
        raise UnsafeSearch('Reformula la consulta con el tema público, sin datos personales ni credenciales.')
    if scope(question, {"person": person} if person else None) != 'inside':
        raise OutOfScopeSearch('Institutional orientation only')
    if person:
        name = re.sub(r'^(?:dr|dra|mtro|mtra|lic|ing)\.?\s+', '', person, flags=re.I).strip()
        degree = re.search(r'\b(?:doctorado|maestria|licenciatura)\b', plain)
        degree_label = degree[0] if degree else 'formación académica'
        focus = {'education_institution': degree_label + ' institución formación académica',
                 'education': degree_label + ' formación académica',
                 'research': 'investigación publicaciones perfil académico',
                 'office': 'UPV oficina atención contacto', 'contact': 'UPV contacto institucional'}
        return f'"{name}" ' + focus.get(requested_field(question), 'UPV perfil académico'), True
    return text + ' Universidad Politécnica de Victoria Tamaulipas México', True


def public_url(value):
    if not isinstance(value, str) or len(value) > 2000 or re.search(r'[\s\x00-\x1f\\]', value):
        raise UnsafeSearch('Invalid public URL')
    try:
        p = urlsplit(value)
        host = (p.hostname or '').lower().encode('idna').decode()
        if (p.scheme != 'https' or not host or p.username is not None or p.password is not None
                or p.port not in (None, 80, 443) or '%' in host
                or host.endswith(('.local', '.localhost', '.internal', '.test', '.invalid'))):
            raise ValueError
        try:
            address = ipaddress.ip_address(host)
        except ValueError:
            address = None
        if address is not None and not address.is_global:
            raise UnsafeSearch('Private destination')
        if address is None and '.' not in host:
            raise UnsafeSearch('Invalid hostname')
    except (ValueError, UnicodeError) as exc:
        raise UnsafeSearch('Invalid public URL') from exc
    return urlunsplit((p.scheme, p.netloc.lower(), p.path or '/', p.query, ''))


async def public_destination(value):
    value = public_url(value)
    p = urlsplit(value)
    addresses = await asyncio.get_running_loop().getaddrinfo(p.hostname, p.port or 443, type=socket.SOCK_STREAM)
    if not addresses or any(not ipaddress.ip_address(row[4][0]).is_global for row in addresses):
        raise UnsafeSearch('Private destination')
    return value


class TavilySearch:
    """Only /search and /extract on a fixed TLS origin receive the API token.

    Extraction is delegated to Tavily, not implemented as a local URL fetcher.
    Citation metadata is session-scoped; page text is discarded after reading.
    """
    def __init__(self, client, api_key, *, enabled=False, validate_destination=public_destination):
        self.client = client
        self._api_key = api_key or ''
        if re.search(r'[\s\x00-\x1f]', self._api_key):
            raise ValueError('TAVILY_API_KEY contains invalid whitespace')
        self.enabled = enabled
        self.validate_destination = validate_destination
        self._citations = {}

    @property
    def configured(self):
        return self.enabled and bool(self._api_key)

    def clear(self):
        self._citations.clear()

    def remember(self, sources):
        for item in sources:
            self._citations[item['fragment_id']] = dict(item)
        while len(self._citations) > 32:
            del self._citations[next(iter(self._citations))]

    def eligible(self, item):
        return self._citations.get(item['fragment_id']) == item

    async def _post(self, endpoint, payload):
        try:
            async with self.client.post(API_ORIGIN + endpoint, json=payload,
                    headers={'Authorization': 'Bearer ' + self._api_key},
                    allow_redirects=False, proxy=None, timeout=aiohttp.ClientTimeout(total=None)) as response:
                if response.status == 429:
                    raise WebSearchUnavailable('quota')
                if response.status != 200:
                    raise WebSearchUnavailable('provider')
                body = bytearray()
                async for chunk in response.content.iter_chunked(8192):
                    body.extend(chunk)
                    if len(body) > MAX_RESPONSE_BYTES:
                        raise WebSearchUnavailable('oversized')
                value = json.loads(body)
                if not isinstance(value, dict):
                    raise WebSearchUnavailable('invalid')
                return value
        except (aiohttp.ClientError, TimeoutError, ValueError) as exc:
            raise WebSearchUnavailable('connection') from exc

    async def retrieve(self, question, *, person=None):
        query, institutional = public_query(question, person=person)
        news = dated_news_request(question)
        if news:
            # Validate the visitor's original text before adding trusted dates;
            # an ISO calendar date must not be mistaken for a phone number.
            query = news.query + (' Universidad Politécnica de Victoria Tamaulipas México' if institutional else '')
        if not self.configured:
            raise WebSearchUnavailable('unconfigured')
        try:
            return await self._retrieve(query, institutional, news=news, person=person, question=question)
        except (TimeoutError, OSError) as exc:
            raise WebSearchUnavailable('connection') from exc

    async def _retrieve(self, query, institutional, *, news=None, person=None, question=None):
        domains = INSTITUTION_DOMAINS + (ACADEMIC_DOMAINS if person else ())
        def candidate_url(value):
            # Search sometimes indexes the HTTP alias of an admitted site.
            # Try only its HTTPS equivalent through Extract; never fetch locally.
            if isinstance(value, str):
                try:
                    parsed = urlsplit(value)
                except ValueError as exc:
                    raise UnsafeSearch('Invalid public URL') from exc
                host = (parsed.hostname or '').lower()
                if parsed.scheme == 'http' and any(host == d or host.endswith('.' + d) for d in domains):
                    value = urlunsplit(('https', parsed.netloc, parsed.path, parsed.query, parsed.fragment))
            return public_url(value)
        payload = {'query': query, 'search_depth': 'basic', 'max_results': 6,
                   'include_answer': False, 'include_raw_content': False, 'include_images': False}
        if institutional:
            payload['include_domains'] = list(domains)
        if news:
            payload.update(topic='news', start_date=news.day.isoformat(),
                           end_date=(news.day + timedelta(days=1)).isoformat())
        report_phase('web_search')
        result = await self._post('/search', payload)
        candidates = {}
        if not isinstance(result.get('results'), list):
            raise WebSearchUnavailable('invalid')
        for row in result['results'][:6]:
            if not isinstance(row, dict):
                continue
            try:
                url = candidate_url(row.get('url'))
            except UnsafeSearch:
                continue
            host = urlsplit(url).hostname
            if institutional and not any(host == d or host.endswith('.' + d) for d in domains):
                continue
            candidates.setdefault(url, row)
        if person:
            name_words = set(re.findall(r'\w+', normalized(person))) - {'dr', 'dra', 'mtro', 'mtra', 'lic', 'ing'}
            candidates = dict(sorted(candidates.items(), key=lambda item: (
                len(name_words & set(re.findall(r'\w+', normalized(str(item[1].get('title', '')))))),
                any((urlsplit(item[0]).hostname or '').endswith(d) for d in ACADEMIC_DOMAINS)), reverse=True))
        # DNS checks are bounded together, and no result URL is fetched locally.
        async def validate(url):
            try:
                return await self.validate_destination(url)
            except (UnsafeSearch, TimeoutError, OSError):
                return None
        validated = await asyncio.gather(*(validate(url) for url in candidates))
        urls = [url for url in validated if url][:2]
        if not urls:
            return []
        report_phase('reading_sources')
        extracted = await self._post('/extract', {'urls': urls, 'extract_depth': 'basic',
                    'query': query, 'chunks_per_source': 3, 'include_images': False, 'format': 'text'})
        now = datetime.now(UTC).isoformat()
        years = set(re.findall(r'\b20\d{2}\b', query))
        matches = []
        if not isinstance(extracted.get('results'), list):
            raise WebSearchUnavailable('invalid')
        for row in extracted['results'][:2]:
            if not isinstance(row, dict):
                continue
            try:
                url = candidate_url(row.get('url'))
            except UnsafeSearch:
                continue
            # A provider-returned destination not selected above is not trusted.
            if url not in urls:
                continue
            content = row.get('raw_content')
            if not isinstance(content, str) or not 30 <= len(content) <= 100000:
                continue
            # A permitted domain alone neither identifies UPV nor a faculty member.
            person_words = set(re.findall(r'\w+', normalized(person or ''))) - {'dr', 'dra', 'mtro', 'mtra', 'lic', 'ing'}
            content_words = set(re.findall(r'\w+', normalized(content)))
            if person_words:
                if not person_words <= content_words:
                    continue
            elif not (re.search(r'\buniversidad politecnica de victoria\b', normalized(content))
                      or re.search(r'\bupv\b', normalized(content)) and not re.search(r'valencia|pais vasco', normalized(content))):
                continue
            if not relevant(question or query, content):
                continue
            if years and not years <= set(re.findall(r'\b20\d{2}\b', content)):
                continue
            if news and not news.supports(content):
                continue
            host = urlsplit(url).hostname
            identifier = sha256(url.encode()).hexdigest()[:16]
            digest = sha256(content.encode()).hexdigest()
            # Preserve paragraphs; only send focused, bounded evidence to Ollama.
            words = set(re.findall(r'\w{4,}', normalized(query))) - {'universidad', 'politecnica', 'victoria', 'tamaulipas', 'mexico'}
            lines = [part.strip() for chunk in re.split(r'\s*\[\.\.\.\]\s*', content) for line in chunk.splitlines()
                     for part in (re.split(r'(?<=[.!?;])\s+', line) if len(line) > 1800 else [line]) if part.strip()]
            ranked = sorted(enumerate(lines), key=lambda item: -len(words & set(re.findall(r'\w{4,}', normalized(item[1])))))
            selected, remaining = [], 1800
            query_words = meaningful(question or query)
            for index, line in ranked:
                if 20 <= len(line) <= remaining and (not query_words or query_words & meaningful(line)):
                    selected.append((index, line));remaining -= len(line)
                if len(selected) == 6:
                    break
            if not selected:
                continue
            text = '\n'.join(line for _, line in sorted(selected))
            if news and not news.supports(text):
                continue
            title = candidates[url].get('title')
            matches.append(('fragment-online-' + identifier + '-' + digest[:16], {
                'document_id': 'web-source-' + identifier, 'version': digest,
                'title': title.strip()[:300] if isinstance(title, str) and title.strip() else host,
                'publisher': 'Publicador no identificado', 'site_name': host,
                'source_type': 'public_web', 'origin': 'web', 'source_url': url,
                'retrieved_at': now, 'published_at': None,
                'provenance': {'source_location': 'Contenido de la página web'},
                'validity': {'status': 'unknown', 'applicable_period': ' / '.join(sorted(years)) or None},
                'content': text,
            }))
        return matches
