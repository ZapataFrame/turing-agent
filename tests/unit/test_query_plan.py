"""Explicit-field retrieval must follow active source data, not memorised answers."""
import unittest
from unittest.mock import AsyncMock, Mock
from tests.unit import test_pdf_knowledge as fixtures
from apps.backend.conversation import Conversation
from apps.backend.query_context import resolve_followup
from apps.backend.query_plan import normalize_question


class QueryPlanTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        fixtures.PdfKnowledgeTests.setUp(self)
        self.publish=lambda *a,**kw: fixtures.PdfKnowledgeTests.publish(self,*a,**kw)
        self.model=Mock()
        self.model.chat=AsyncMock(side_effect=AssertionError('No model needed for explicit fields'))
        self.c=Conversation(None,self.model,pdf_knowledge=self.knowledge)

    async def test_location_and_hours_are_read_from_the_named_row(self):
        self.publish('directory','Directorio de atención',[
            'SERVICIOS ESCOLARES',
            'Área: Servicios Escolares | Responsable / Horario: Edificio Z, planta alta, 11:00-17:00 h | Contacto: prueba@example.org',
            'Área: Biblioteca | Responsable / Horario: Edificio X, planta baja, 08:00-14:00 h',
        ])
        status,text,refs=await self.c.answer('donde esta servicios escolares',[])
        self.assertEqual(status,'answered');self.assertIn('Edificio Z',text);self.assertNotIn('Edificio X',text)
        history=[{'question':'donde esta servicios escolares','answer':text,'status':status}]
        status,text,refs=await self.c.answer('y a que hora cierran',history)
        self.assertEqual(status,'answered');self.assertIn('17:00',text);self.assertNotIn('14:00',text)
        self.assertTrue(refs)

    async def test_header_alone_is_not_an_answer(self):
        self.publish('header','Directorio de atención','SERVICIOS ESCOLARES')
        result=await self.c.answer('donde esta servicios escolares',[])
        self.assertEqual(result[0],'no_evidence')
        self.assertEqual(result[2],[])

    async def test_amount_and_payment_follow_changed_pdf_values(self):
        self.publish('fees','Costos y formas de pago',[
            'Concepto: Examen de admisión | Total (MXN): $819.00 | UMAs: 1.00',
            'Concepto: Examen de admisión y ubicación de inglés | Total (MXN): $1021.00',
            'Medio autorizado: Los pagos se realizan únicamente en Banco Técnico con su referencia.',
        ])
        result=await self.c.answer('cuanto cuesta el examen de admision',[])
        self.assertIn('$819.00',result[1]);self.assertNotIn('$1021',result[1])
        result=await self.c.answer('puedo pagar por transferencia',[])
        self.assertIn('Banco Técnico',result[1]);self.assertNotIn('Banamex',result[1])

    async def test_retirement_invalidates_cached_rows(self):
        self.publish('fees','Costos y formas de pago','Concepto: Examen de admisión | Total (MXN): $819.00')
        result=await self.c.answer('cuanto cuesta el examen de admision',[])
        self.assertEqual(result[0],'answered')
        store=self.knowledge.store
        row=store.document_passages(lambda m:True)['hits'][0]
        store.retire(row['version_id'],'Test','Retired fixture',store.detail(row['version_id'])['fingerprint'])
        result=await self.c.answer('cuanto cuesta el examen de admision',[])
        self.assertEqual(result[0],'no_evidence')

    async def test_purpose_does_not_select_login_instructions(self):
        self.publish('platform','Plataformas digitales','Finalidad: Eclass permite resolver los ejercicios de Prueba.\nAcceso: ingresar con contraseña.')
        # A section label identifies the platform, as in the real ingestion structure.
        with self.knowledge.store._connect('write') as db:
            db.execute("UPDATE chunks SET section='Eclass'")
        result=await self.c.answer('para que sirve eclass',[])
        self.assertIn('ejercicios de Prueba',result[1]);self.assertNotIn('contraseña',result[1])

    def test_spelling_correction_is_bounded(self):
        self.assertEqual(normalize_question('cuantos cuatrimetres dura mecatronika'),'cuantos cuatrimestres dura mecatronica')
        self.assertEqual(normalize_question('Rodríguez pregunta por fotografía'),'Rodríguez pregunta por fotografía')
        self.assertIsNone(resolve_followup('y a que hora cierran',[]))

    async def test_complete_offer_is_not_truncated_by_model_pick_limit(self):
        names = [f'Ingeniería en Prueba {number}' for number in range(1,8)]
        self.publish('offer','Oferta educativa','Programas educativos:\n'+'\n'.join(names))
        result=await self.c.answer('que carreras hay en la upv',[])
        self.assertEqual(result[0],'answered')
        for name in names: self.assertIn(name,result[1])
        self.model.chat.assert_not_awaited()

    async def test_price_compares_the_same_concept(self):
        self.publish('fees','Costos y tarifas',[
            'Concepto: Constancia de estudios | Total (MXN): $121.00',
            'Concepto: Constancia de competencias | Total (MXN): $219.00',
            'Concepto: Certificado de estudios | Total (MXN): $421.00',
        ])
        result=await self.c.answer('cuanto cuesta una constancia de estudios',[])
        self.assertEqual(result[0],'answered')
        self.assertIn('$121.00',result[1]);self.assertNotIn('$219',result[1]);self.assertNotIn('$421',result[1])

    async def test_conditional_procedure_uses_published_cases_and_parent_heading(self):
        self.publish('aid','Becas y apoyos',[
            '2. Quién puede solicitarlas y requisitos por caso',
            '2.1. Estudiantes de reinscripción\nMantener condición regular y presentar el historial de Prueba.',
            '2.2. Aspirantes de Nuevo Ingreso\nPresentar certificado de procedencia de Prueba.',
            '3. Atención\nSolicita atención en la Oficina Técnica de Becas.',
        ])
        sections=['2. Quién puede solicitarlas y requisitos por caso', '2.1. Estudiantes de reinscripción',
                  '2.2. Aspirantes de Nuevo Ingreso', '3. Atención']
        with self.knowledge.store._connect('write') as db:
            for index,section in enumerate(sections):db.execute('UPDATE chunks SET section=? WHERE ordinal=?',(section,index))
        result=await self.c.answer('como solicito una beca',[])
        self.assertEqual(result[0],'needs_clarification')
        self.assertIn('Aspirantes de Nuevo Ingreso',result[1])
        history=[{'question':'como solicito una beca','status':result[0],'answer':result[1]}]
        result=await self.c.answer('soy de nuevo ingreso',history)
        self.assertEqual(result[0],'answered')
        self.assertIn('certificado de procedencia de Prueba',result[1])
        self.assertNotIn('condición regular',result[1])

    def test_new_subject_does_not_inherit_previous_career(self):
        history=[{'question':'cuanto dura mecatronica','status':'answered','answer':'Ejemplo'}]
        self.assertNotIn('Mecatrónica',resolve_followup('cuanto dura la maestria',history))
        self.assertNotIn('Mecatrónica',resolve_followup('cuanto dura el servicio social',history))
