"""Public procedure coverage with synthetic documents, never visitor records."""
import unittest
from unittest.mock import AsyncMock, Mock
from apps.backend.procedures import resolve, named
from apps.backend.conversation import Conversation
from tests.unit import test_pdf_knowledge as fixtures

class ProcedureTests(unittest.IsolatedAsyncioTestCase):
    setUp = fixtures.PdfKnowledgeTests.setUp
    publish = fixtures.PdfKnowledgeTests.publish

    async def test_parent_steps_and_per_document_deadlines_are_kept_apart(self):
        self.publish('procedures','Trámites Escolares y Servicios Administrativos', [
            '2. Cuotas\nTrámite: Constancia de estudios | Costo (MXN): $121.00\nTrámite: Kardex | Costo (MXN): $181.00',
            '3.1. Solicitud de Constancia de Estudios, Kárdex o Historial Académico\nProcedimiento publicado:',
            '· Pasos:\nReferencia bancaria: Solicitar referencia a pagos@example.org.\nPago: Pagar únicamente en banco.\nEnvío: Enviar comprobante a escuela@example.org.\nEntrega digital de constancia: 24 horas.',
            '4. Requisitos y tiempos de otros trámites\nCertificado de estudios: entrega en diez días hábiles.\nKárdex e historial académico: entrega en dos días hábiles.',
        ])
        model=Mock();model.chat=AsyncMock(side_effect=AssertionError('Guide must not use LLM'))
        c=Conversation(self.knowledge,model)
        result=await c.answer('Cómo tramitar constancia de estudios y kardex en la UPV',[])
        self.assertEqual(result[0],'answered');self.assertTrue(result.verbatim)
        self.assertIn('pagos@example.org',result[1]);self.assertIn('escuela@example.org',result[1])
        self.assertIn('24 horas',result[1]);self.assertIn('dos días',result[1])
        self.assertNotIn('diez días',result[1]);self.assertNotIn('Certificado',result[1])
        self.assertTrue(result[2]);model.chat.assert_not_awaited()

    async def test_fee_does_not_become_an_invented_procedure(self):
        self.publish('fees','Trámites Escolares', 'Trámite: Duplicado de Título | Costo (MXN): $1451.00')
        result=await Conversation(self.knowledge,Mock()).answer('Cómo solicitar duplicado de título en UPV',[])
        self.assertEqual(result[0],'answered');self.assertIn('información parcial',result[1]);self.assertIn('$1451.00',result[1])
        self.assertNotIn('días',result[1])

    async def test_withdrawal_invalidates_the_procedure(self):
        self.publish('guide','Trámites Escolares', '3.1. Reactivación\nSolicitar reingreso en oficina de prueba.')
        matches,generation=await self.knowledge.retrieve('Cómo solicitar reactivación UPV',5,set(),False)
        block=matches[0][1]['procedure_guide']['blocks'][0]
        from apps.backend.pdf_knowledge import as_evidence
        from apps.backend.conversation import citation
        references=[citation(*as_evidence(hit)) for hit,_ in block['lines']]
        version_id=block['lines'][0][0]['version_id']
        self.knowledge.store.retire(version_id, 'Prueba', 'Retirada técnica', self.knowledge.store.detail(version_id)['fingerprint'])
        self.assertFalse(self.knowledge.eligible(references,generation))

    def test_related_names_do_not_select_other_issuances(self):
        self.assertEqual([p[0] for p in named('Cómo tramitar traducción de certificado de estudios')],['traduccion-certificado'])
        self.assertEqual([p[0] for p in named('Cómo tramitar reactivación tras baja temporal')],['reactivacion'])
