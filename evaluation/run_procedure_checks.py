"""Check procedure HTTP contracts against the active local prototype corpus.

No web, audio or LLM inference. Existing payment composition uses its fallback.
Run from the repository root: python -m evaluation.run_procedure_checks.
"""
import asyncio
import json
from dataclasses import replace
from pathlib import Path
from time import perf_counter

from aiohttp.test_utils import TestClient, TestServer
from aiohttp import ContentTypeError
from apps.backend.server import create_app
from apps.backend.settings import kiosk_environment, load_config


class NoModel:
    async def health(self):
        return True

    async def chat(self, *args, **kwargs):
        raise AssertionError('Unexpected inference')

    async def rewrite(self, *args, **kwargs):
        # Payment keeps its existing composer; procedure guides bypass it.
        question = json.loads(args[0][-1]['content'])['question']
        if 'transferencia' not in question.casefold():
            raise AssertionError('Procedure guide unexpectedly reached the writer')
        return {}

    async def verify(self, *args, **kwargs):
        raise AssertionError('Unexpected verification')


async def main():
    config = load_config(None, Path('runtime'), kiosk_environment(Path('.env')))
    config = replace(config, web_search_enabled=False)
    cases = json.loads(Path('evaluation/datasets/procedures.json').read_text())['cases']
    rows = []
    async with TestClient(TestServer(create_app(config, model=NoModel()))) as client:
        base = {'schema_version': '1.0.0', 'kiosk_id': config.kiosk_id}
        for case in cases:
            session = await (await client.post('/api/sessions', json=base)).json()
            correlation = base | {key: session[key] for key in ('session_id', 'generation_epoch')}
            started = perf_counter()
            response = await client.post('/api/query', json=correlation | {
                'request_id': 'check', 'text': case['question'],
            })
            try:
                body = await response.json()
            except (ValueError, ContentTypeError):
                body = {'message': 'Non-JSON server response'}
            text = body.get('text', '')
            passed = (response.status == 200 and body.get('status') == case['status']
                      and all(value in text for value in case.get('required', []))
                      and not any(value in text for value in case.get('forbidden', [])))
            rows.append({'id': case['id'], 'question': case['question'], 'http': response.status,
                         'response': body, 'passed': passed,
                         'seconds': round(perf_counter() - started, 3)})
            print(case['id'], response.status, body.get('status'), passed, flush=True)
            await client.post('/api/session-command', json=correlation | {
                'command': 'end_session', 'command_id': 'end',
            })
    output = Path('runtime/procedure-evaluation/http.json')
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + '\n')
    print('PASSED', sum(row['passed'] for row in rows), '/', len(rows), flush=True)
    return all(row['passed'] for row in rows)


if __name__ == '__main__':
    raise SystemExit(0 if asyncio.run(main()) else 1)
