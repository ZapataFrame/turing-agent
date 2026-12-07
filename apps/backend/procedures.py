"""Resolve public procedure guides from active PDF sections, never from model memory."""
import re
from .safety import plain

# Vocabulary and section selectors only. Costs, steps, contacts and periods come from PDFs.
PROCEDURES = [
 ('admision', 'Registro de aspirantes', r'admision|registro.*aspirantes', r'admision.*nuevo ingreso', r'pasos para registrarse'),
 ('constancia-estudios', 'Constancia de estudios', r'constancia(?: de)? estudios', r'tramites escolares', r'constancia de estudios'),
 ('constancia-competencias', 'Constancia de competencias', r'constancia(?: de)? competencias', r'tramites escolares', r'constancia de competencias'),
 ('kardex', 'Kárdex', r'kardex', r'tramites escolares', r'kardex'),
 ('historial', 'Historial académico', r'historial academico', r'tramites escolares', r'historial academico'),
 ('certificado', 'Certificado de estudios', r'certificado(?: de)? estudios', r'tramites escolares', r'certificado de estudios'),
 ('programa-estudios', 'Emisión del programa de estudios', r'(?:sacar|tramitar|solicitar|emision|costo|cuesta).*programa de estudios', r'tramites escolares', r'programa de estudios'),
 ('duplicado', 'Duplicado de título', r'duplicado(?: de)? titulo', r'tramites escolares', r'duplicado de titulo'),
 ('cambio-carrera', 'Cambio de carrera', r'cambi(?:o|ar|arme)(?: de)? carrera', r'tramites escolares', r'cambio de carrera'),
 ('casos', 'Análisis de casos', r'analisis de casos|recupera\w* (?:la )?calidad de alumno', r'tramites escolares', r'analisis de casos'),
 ('equivalencia', 'Equivalencia de estudios', r'equivalencia', r'tramites escolares', r'equivalencia'),
 ('revalidacion', 'Revalidación de estudios', r'revalidacion|revalidar', r'tramites escolares', r'revalidacion'),
 ('traduccion-titulo', 'Traducción de título o acta', r'traduc\w*(?: del?| de)? (?:titulo|acta)', r'tramites escolares', r'traduccion de titulo'),
 ('traduccion-certificado', 'Traducción de certificado', r'traduc\w*(?: del?| de)? certificado', r'tramites escolares', r'traduccion de certificado'),
 ('traduccion-otros', 'Traducción de otros documentos', r'traduc\w*(?: de)? (?:otros )?documentos', r'tramites escolares', r'traduccion de otros'),
 ('baja-temporal', 'Baja temporal', r'baja temporal', r'tramites escolares', r'^baja temporal'),
 ('baja-definitiva', 'Baja definitiva', r'baja definitiva', r'tramites escolares', r'^baja definitiva'),
 ('reactivacion', 'Reactivación', r'reactivacion|reactivarme|reingres\w*', r'tramites escolares', r'^reactivacion'),
 ('imss', 'Registro del IMSS', r'imss|numero de seguridad social|\bnss\b', r'tramites escolares', r'seguro medico del imss'),
 ('accidente', 'Seguro de accidente escolar', r'seguro de accidente|reembolso.*(?:medic|accidente)|accidente escolar', r'tramites escolares', r'seguro de accidente'),
 ('toefl', 'Certificación TOEFL', r'toefl|certificacion de (?:idioma )?ingles', r'tramites escolares', r'certificacion de idioma'),
 ('inscripcion', 'Inscripción de nuevo ingreso', r'(?<!re)inscripcion|(?<!re)inscribirme', r'inscripcion.*reinscripcion', r'inscripcion de nuevo ingreso'),
 ('reinscripcion', 'Reinscripción', r'reinscripcion|reinscribirme', r'inscripcion.*reinscripcion', r'^reinscripcion$'),
 ('continuidad', 'Continuidad TSU a Licenciatura', r'continuidad.*tsu|tsu a licenciatura', r'inscripcion.*reinscripcion', r'continuidad tsu'),
 ('credencial', 'Credencial estudiantil', r'credencial', r'credencial', r'solicitud y entrega|requisitos por tipo|perdida o robo'),
 ('servicio-social', 'Servicio social', r'servicio social', r'estancias|estadias|practicas', r'^servicio social'),
 ('practicas', 'Prácticas profesionales', r'practicas profesionales', r'estancias|estadias|practicas', r'registro y evaluacion'),
 ('estadia', 'Estadía profesional', r'estadia', r'estancias|estadias|practicas', r'^estadias profesionales|registro y evaluacion'),
 ('estancia', 'Estancia profesional', r'estancia', r'estancias|estadias|practicas', r'^estancias profesionales|registro y evaluacion'),
 ('titulo', 'Titulación', r'titulacion|(?:tramitar|sacar|obtener|solicitar).*titulo profesional', r'titulacion.*egreso|egreso.*titulacion', r'expediente, registro|modalidades y requisitos'),
 ('cedula', 'Cédula profesional', r'cedula profesional', r'titulacion.*egreso|egreso.*titulacion', r'proceso oficial de egreso'),
 ('movilidad', 'Movilidad académica', r'movilidad|intercambio', r'actividades.*oportunidades', r'movilidad academica'),
 ('deportes', 'Inscripción a deportes y cultura', r'(?:inscri|registr|solicit).*?(?:deportes|cultura)', r'actividades.*oportunidades', r'inscripcion a deportes'),
 ('bolsa', 'Registro en bolsa de trabajo', r'bolsa de trabajo', r'actividades.*oportunidades', r'bolsa de trabajo: registro'),
]
ACTION = re.compile(r'\b(?:solicita\w*|presenta\w*|envia\w*|realiza\w*|paga\w*|registr\w*|entrega\w*|llenar|recabar|acude|acudir|recibir|consultar|verifica\w*)\b')


def named(question):
    text = plain(question)
    selected = [p for p in PROCEDURES if re.search(p[2], text)]
    # A translation/duplicate is not the original issuance procedure.
    if any(p[0].startswith('traduccion') for p in selected):
        selected = [p for p in selected if p[0].startswith('traduccion')]
    if any(p[0] in {'duplicado', 'continuidad'} for p in selected):
        selected = [p for p in selected if p[0] not in {'titulo', 'inscripcion'}]
    if any(p[0] == 'reactivacion' for p in selected):
        selected = [p for p in selected if p[0] not in {'baja-temporal', 'reinscripcion'}]
    if any(p[0] == 'reinscripcion' for p in selected):
        selected = [p for p in selected if p[0] != 'inscripcion']
    return selected


def intent(question):
    text = plain(question)
    if re.search(r'\b(?:cuesta|costo|precio|tarifa|cuanto pago)\b', text): return 'price'
    if re.search(r'\b(?:cuanto tarda|tiempo|plazo|cuando entregan)\b', text): return 'time'
    if re.search(r'\b(?:como|tramitar|tramito|sacar|saco|obtener|solicitar|solicito|quiero|necesito|requisitos|documentos|pasos)\b', text): return 'guide'
    return None


def sections(hits):
    groups = []
    for hit in hits:
        first = hit['text'].splitlines()[0] if hit['text'].splitlines() else ''
        if re.match(r'^\d+(?:\.\d+)*\.\s+', first):
            hit = hit | {'section': first}
        heading = re.sub(r'^\d+(?:\.\d+)*\.?\s*', '', hit['section']).strip()
        numbered = bool(re.match(r'^\d+(?:\.\d+)*[.\s]', hit['section']))
        if not groups or groups[-1][0]['version_id'] != hit['version_id'] or (numbered and groups[-1][0]['section'] != hit['section']):
            groups.append([hit])
        else:
            groups[-1].append(hit)
    return groups


def body_lines(group):
    output = []
    for hit in group:
        for line in hit['text'].splitlines():
            value = re.sub(r'([a-záéíóúñ]{2,})-\s+([a-záéíóúñ]+)', lambda m: m[1] + m[2], line.strip(' •·'))
            if not value or value == hit['section'].strip(' •·'): continue
            if re.search(r'continuacion\)|referencias documentales|ultima actualizacion', plain(value)): continue
            output.append((hit, value))
    return output


def resolve(hits, question):
    """Return per-procedure source-bound blocks, including explicit coverage gaps."""
    mode, targets = intent(question), named(question)
    if re.search(r'\bbecas?\b', plain(question)): return None  # Existing conditional scholarship guide.
    if not mode or not targets: return None
    if mode != 'guide' and any(p[3] != 'tramites escolares' for p in targets): return None
    if not any(re.search(p[3] + (r'|costos|tarifas' if mode=='price' else ''), plain(h['title'])) for p in targets for h in hits):
        return None
    if len(targets) > 2:
        return {'clarification_message': 'Consulta uno o dos trámites por turno para mantener separados los requisitos y plazos.'}
    blocks = []
    for key, label, _, document_pattern, section_pattern in targets:
        candidates = [h for h in hits if re.search(document_pattern + (r'|costos|tarifas' if mode=='price' else ''), plain(h['title']))
                      and not re.search(r'referencias|actualizacion', plain(h['section']))]
        fees, details, guides, information = [], [], [], []
        for group in sections(candidates):
            heading = re.sub(r'^\d+(?:\.\d+)*\.?\s*', '', plain(group[0]['section']))
            lines = body_lines(group)
            if re.search(section_pattern, heading):
                information.extend(lines)
                fees.extend((h,line) for h,line in lines if re.match(r'^costo(?: vigente)?\s*:', plain(line)))
            # Complete parent section + orphan child "Pasos" chunks, in source order.
            if re.search(section_pattern, heading) and any(ACTION.search(plain(line)) for _,line in lines):
                guides.extend((h,line) for h,line in lines if not plain(line).startswith('costos oficiales')
                              and not (key in {'kardex','historial'} and plain(line).startswith('entrega digital de constancia')))
            for h,line in lines:
                row = re.match(r'(?:Trámite|Concepto):\s*([^|]+)', line, re.I)
                if row and re.search(section_pattern, plain(row[1])):
                    fees.append((h,line))
                elif ':' in line and re.search(section_pattern, plain(line.split(':',1)[0])):
                    if not row: details.append((h,line))
        requirements = []
        if details:
            for group in sections(candidates):
                if not re.search(r'requisitos y tiempos', plain(group[0]['section'])): continue
                for h,line in body_lines(group):
                    if mode == 'guide' and plain(line).startswith('presenta identificacion'):
                        requirements.append((h,line))
                    if plain(line).startswith('los plazos cuentan'):
                        requirements.append((h,line.split('. ',1)[0].rstrip('.') + '.'))
        chosen = fees if mode == 'price' else details + requirements if mode == 'time' else guides + requirements + details + fees
        if len({h['version_id'] for h,_ in guides})>1:
            return {'clarification_message': 'Encontré procedimientos en distintas versiones para ' + label + '. Indica el periodo o modalidad.'}
        # A fee is useful partial evidence, never evidence of the steps or turnaround.
        if not chosen: chosen = fees or information
        if not chosen:
            blocks.append({'label':label,'lines':[], 'missing':True})
            continue
        if mode == 'price':
            amounts = {value.replace(',','') for _,line in chosen for value in re.findall(r'\$\s*([\d,.]+)', line)}
            if len(amounts)>1 and len(chosen)>1:
                return {'clarification_message': 'Encontré tarifas diferentes para ' + label + '. Indica el periodo o modalidad.'}
        unique, seen = [], set()
        for h,line in chosen:
            if plain(line) in seen: continue
            seen.add(plain(line)); unique.append((h,line))
        blocks.append({'label':label, 'lines':unique, 'partial':mode!='price' and not (guides if mode=='guide' else details)})
    return {'blocks':blocks, 'mode':mode}
