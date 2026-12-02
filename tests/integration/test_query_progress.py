"""Execution phase telemetry is local, correlated and never enables the web."""
import asyncio
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from aiohttp.test_utils import TestClient, TestServer

from apps.backend.server import create_app
from apps.backend.settings import Config
from apps.backend.query_progress import report_phase, progress_scope
from tests.integration.test_kiosk_api import Model
from tests.unit.test_web_search import Client, search
from tests.kiosk_fixtures import catalogue, mock_embeddings


class QueryProgressTests(unittest.IsolatedAsyncioTestCase):
    async def test_real_web_phase_is_reported_only_after_local_miss(self):
        with TemporaryDirectory() as directory:
            store=catalogue(Path(directory))
            adapter=search(Client())
            started=asyncio.Event()
            release=asyncio.Event()
            original=adapter._post
            async def blocked(endpoint,payload):
                started.set()
                await release.wait()
                return await original(endpoint,payload)
            with mock_embeddings(store),patch.object(adapter,'_post',blocked):
                config=Config(pdf_rag_root=str(store.root),web_search_enabled=True)
                async with TestClient(TestServer(create_app(config,model=Model(),web_search=adapter))) as client:
                    session=await (await client.post('/api/sessions',json={'schema_version':'1.0.0','kiosk_id':config.kiosk_id})).json()
                    key={name:session[name] for name in ['schema_version','kiosk_id','session_id','generation_epoch']}
                    data=key|{'request_id':'online'}
                    job=asyncio.create_task(client.post('/api/query',json=data|{'text':'¿Cuándo abre el registro de la UPV en 2028?'}))
                    await asyncio.wait_for(started.wait(),2)
                    result=await client.post('/api/query-status',json=data)
                    self.assertEqual(result.status,200)
                    status=await result.json()
                    self.assertEqual(status,data|{'phase':'web_search'})
                    self.assertNotIn('text',status)
                    self.assertNotIn('technical-secret',str(status))
                    for bad in [data|{'text':'arbitrary'},data|{'session_id':'other'},data|{'generation_epoch':999},data|{'request_id':'missing'}]:
                        self.assertGreaterEqual((await client.post('/api/query-status',json=bad)).status,400)
                    release.set()
                    self.assertEqual((await job).status,200)
                    result=await (await client.post('/api/query-status',json=data)).json()
                    self.assertEqual(result['phase'],'completed')
                    await client.post('/api/session-command',json=key|{'command_id':'end','command':'end_session'})
                    self.assertGreaterEqual((await client.post('/api/query-status',json=data)).status,400)

    async def test_local_query_and_context_isolation(self):
        from apps.backend.sessions import Sessions
        sessions=Sessions('test',30,0)
        self.addCleanup(sessions.close)
        key=sessions.create()
        started=asyncio.Event();release=asyncio.Event()
        async def execute(_payload,_history):
            report_phase('local_search');started.set();await release.wait()
            return {'text':'Technical','status':'answered'}
        data={name:key[name] for name in ['schema_version','kiosk_id','session_id','generation_epoch']}|{'request_id':'local'}
        task=sessions.submit(data|{'text':'test'},execute)
        await started.wait()
        self.assertEqual(sessions.query_status(data)['phase'],'local_search')
        report_phase('web_search') # Outside the request task, this cannot change it.
        self.assertEqual(sessions.query_status(data)['phase'],'local_search')
        release.set();await task
        expiry=sessions.session.expiry
        self.assertEqual(sessions.query_status(data)['phase'],'completed')
        self.assertEqual(sessions.session.expiry,expiry,'Reading phase metadata never renews activity')
        observed=[]
        with progress_scope(observed.append):report_phase('reading_sources')
        self.assertEqual(observed,['reading_sources'])
