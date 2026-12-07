"""Plan colloquial queries and select explicit fields from active PDF passages.

Rules describe information types and vocabulary, never university answers.
"""
from dataclasses import dataclass
from difflib import SequenceMatcher
from decimal import Decimal, InvalidOperation
import re
from .academic_queries import plain, programme, clean_table_line
from ingestion.text import tokens

VOCABULARY = set('necesito cuatrimestres cuatrimestre mecatronica manufactura automotrices administracion comercio requisitos documentos servicio servicios escolares transporte inscripcion reinscripcion credencial biblioteca becas horario transferencia constancia constancias certificado certificados historial kardex equivalencia revalidacion titulacion traduccion estancia estadia'.split())


def normalize_question(text):
    def correct(match):
        word = plain(match[0])
        if len(word) < 6 or word in VOCABULARY:
            return match[0]
        choices = sorted(((SequenceMatcher(None, word, candidate).ratio(), candidate)
                          for candidate in VOCABULARY if candidate[:2] == word[:2]), reverse=True)
        if choices and choices[0][0] >= .86 and (len(choices) == 1 or choices[0][0] - choices[1][0] >= .03):
            return choices[0][1]
        return match[0]
    text = re.sub(r'[^\W\d_]+', correct, text)
    text = re.sub(r'\bpapeles\b', 'documentos', text, flags=re.I)
    return text


@dataclass(frozen=True)
class Plan:
    facet: str
    topic: str
    terms: frozenset
    career: str | None


def plan_question(question):
    text = plain(question)
    words = set(tokens(text))
    career = programme(question)
    topic = ''
    for name, pattern in (
        ('eclass', r'\beclass\b'), ('siisu', r'\bsiisu\b'),
        ('servicios escolares', r'servicios escolares'), ('biblioteca', r'\bbiblioteca\b'),
        ('idiomas', r'\bidiomas\b'), ('enfermeria', r'\benfermeria\b'),
        ('psicopedagogia', r'\bpsicopedagogia\b'),
        ('transporte', r'\b(transporte|camion|autobus|rutas?|regreso)\b'),
        ('becas', r'\bbecas?\b'), ('credencial', r'\bcredencial\b'),
        ('admision', r'\b(admision|aspirantes?|nuevo ingreso)\b|documentos.*\b(entrar|ingresar|ingreso)\b'),
        ('pago', r'\b(pagar|pago|pagos|transferencia|spei|banamex)\b'),
        ('modalidad', r'\b(turno|vespertino|matutino|bis|modalidad)\b'),
    ):
        if re.search(pattern, text):
            topic = name
            break
    if not topic and words & {'requisitos','documentos'} and words & {'ingresar','entrar','ingreso'}:
        topic = 'admision'
    facet = ''
    if words & {'cuesta','cuestan','costo','costos','precio','importe','monto'}:
        facet = 'price'
    elif topic == 'modalidad': facet = 'modality'
    elif re.search(r'\b(hora|horario|horarios)\b', text) and topic:
        facet = 'hours'
    elif re.search(r'\b(donde|ubicacion|direccion|edificio)\b', text) and topic:
        facet = 'location'
    elif topic == 'transporte' and words & {'regreso','vuelta','vespertino'}: facet = 'return'
    elif topic == 'transporte' and words & {'ruta','rutas'}: facet = 'routes'
    elif topic == 'pago' and words & {'pagar','transferencia','spei','tarjeta','banco','banamex'}: facet = 'payment'
    elif words & {'documentos','requisitos','necesito','piden'}: facet = 'requirements'
    elif topic in {'siisu','eclass'} and (re.search(r'para que|que puedo|funcion|sirve|permite',text)):
        facet = 'purpose'
    elif words & {'profesores','docentes','maestros'}: facet = 'faculty'
    elif topic and words & {'como','solicito','solicitar','tramito','repongo','renuevo'}: facet = 'procedure'
    # tokens() removes «como», so retain this cue from the original text.
    elif topic and re.search(r'\bcomo\b',text): facet = 'procedure'
    return Plan(facet, topic, frozenset(words), career)


def informative_lines(hit):
    title, section = plain(hit['title']), plain(hit['section'])
    for line in hit['text'].splitlines():
        line = clean_table_line(line).strip()
        text = plain(line)
        if (not line or len(line) < 12 or text in {title, section}
                or re.sub(r'^\d+(?:\.\d+)*\.?\s*', '', text) == re.sub(r'^\d+(?:\.\d+)*\.?\s*', '', section)
                or re.match(r'ultima actualizacion|ciclo o periodo aplicable|pagina \d|https?://',text)
                or 'continuacion)' in text):
            continue
        yield line


def topic_score(hit, plan):
    title, section, body = map(plain, (hit['title'],hit['section'],hit['text']))
    if any(x in section for x in ('referencias documentales','actualizacion y periodo','fuentes consultadas')):
        return None
    if plan.career and programme(hit['title']) not in {None, plan.career}:
        return None
    topic = plan.topic
    if topic == 'modalidad':
        if 'transporte' in title: return None
        return 4 if 'modalidad' in section else 1 if 'ingreso' in title or plan.career else None
    if topic == 'pago': return 4 if 'pago' in title else 1 if 'pago' in section else None
    if topic == 'admision': return 4 if 'admision' in title or 'nuevo ingreso' in title or ('registro' in title and 'admision' in body) or (plan.facet=='price' and re.search(r'costos|tarifas|pago',title)) else None
    if topic == 'transporte': return 4 if 'transporte' in title else None
    if topic in {'siisu','eclass'}:
        if topic not in section: return None
        return 4 if 'plataformas' in title else 1
    if topic in {'becas','credencial'}:
        if topic.rstrip('s') not in title: return None
        if topic == 'becas' and plan.facet in {'procedure','requirements'}:
            if 'reinscripcion' in plan.terms and 'reinscripcion' in section: return 5
            if {'nuevo','ingreso'} <= plan.terms and 'nuevo ingreso' in section: return 5
            if plan.terms & {'tsu','continuidad'} and 'continuidad' in section: return 5
        return 4
    if topic:
        if topic not in body and topic not in section: return None
        return 4 if 'directorio' in title else 2
    if plan.career:
        return 4 if programme(hit['title']) == plan.career else None
    return 0


def field_score(line, hit, plan):
    text, section = plain(line), plain(hit.get('section_context',hit['section']))
    facet = plan.facet
    if facet == 'location' and plan.topic == 'admision': return 4 if re.search(r'https?://|siisu|portal|plataforma',text) else 0
    if facet == 'location': return 4 if re.search(r'\bedificio\b|planta|ubicad|avenida|\bav\.',text) else 0
    if facet == 'hours': return 4 if re.search(r'\d{1,2}:\d{2}|\d{1,2}\s*(?:a|am|pm|horas)',text) else 0
    if facet == 'payment': return 4 if re.search(r'unicamente|exclusivamente|medio autorizado',text) else 0
    if facet == 'modality': return 4 if re.search(r'\b(bis|matutino|vespertino|tradicional)\b',text) else 0
    if facet == 'return': return 4 if re.search(r'\b(regreso|retorno|vuelta)\b',text) else 0
    if facet == 'routes': return 4 if re.search(r'\bruta\s+\d+\s*[-–:]',text) else 0
    if facet == 'purpose':
        if text.startswith('finalidad:'): return 6
        if 'funciones' in section or 'guia de consultas' in section: return 4 if not re.search(r'inicia|usuario|contrasena|entra al',text) else 0
        return 3 if re.search(r'consulta de|registro en linea|generacion de boletas|navegacion publica',text) else 0
    if facet == 'faculty': return 4 if re.match(r'docente:',text) else 0
    if facet == 'requirements':
        if not re.search(r'requisit|document|expediente|pre.inscripcion|perfil.*ingreso',section): return 0
        return 5 if re.search(r'documentos para|expediente',section) else 3
    if facet == 'procedure':
        if re.search(r'\b(solicita|presenta|entrega|reportar|cubrir|tramitar|acude|solicitar|envia|llenar|registr)',text): return 4
        if 'requisit' in section or 'quien puede solicit' in section or 'requisitos' in plain(hit['text']): return 2
        return 0
    if facet == 'price':
        if not re.search(r'\$\s*\d|\d[.,\d]*\s*(?:pesos|mxn)',text): return 0
        if 'examen' in plan.terms and 'admision' in plan.terms:
            if 'examen de admision' not in text: return 0
            if not plan.terms & {'ingles','lcia','ubicacion'} and (not plan.career or programme(line)!=plan.career) and re.search(r'ingles|ubicacion',text): return 0
        return 7 if plan.career and programme(line)==plan.career else 5 if '|' in line else 2
    return 0


def select_explicit_rows(hits, question):
    """Return evidence rows and a facet; keep complete lists within their source section."""
    plan = plan_question(question)
    if not plan.facet or (not plan.topic and not plan.career and plan.facet not in {"price", "faculty"}): return None
    ranked = []
    headings = {}
    for original in hits:
        hit = original
        match = re.match(r'^(\d+(?:\.\d+)*)(?:\.|\s)',hit['section'])
        if match:
            prefix = tuple(match[1].split('.'))
            tree = headings.setdefault(hit['version_id'],{})
            tree[prefix]=hit['section']
            parents=[title for key,title in tree.items() if len(key)<len(prefix) and prefix[:len(key)]==key]
            hit=hit | {'section_context':' / '.join(parents+[hit['section']])}

        topic = topic_score(hit,plan)
        if topic is None: continue
        lines = list(informative_lines(hit))
        if plan.facet == 'routes' and re.search(r'\bruta\s+\d+\s*[-–:]',plain(hit['section'])):
            lines.append(hit['section'])
        expanded = []
        for line in lines:
            if plan.facet in {'modality','return'}:
                expanded.extend(re.split(r'(?<=[.!?])\s+(?=[A-ZÁÉÍÓÚÑ])',line))
            else:
                expanded.append(line)
        for line in expanded:
            score = field_score(line,hit,plan)
            if not score: continue
            overlap = len(set(tokens(line)) & (set(plan.terms) - {'como','que','puedo','solicito','cuesta','cuanto'}))
            # For amounts, prefer a matching concept over neighbouring amounts.
            if plan.facet == 'price' and 'examen' not in plan.terms:
                concept = line.split('|',1)[0]
                if not set(tokens(concept)) & (set(plan.terms) - {'cuesta','precio','costo','cuanto','pago'}): continue
            ranked.append(((topic,score,overlap),hit,line))
    if plan.facet == 'price' and not plan.topic and not any('|' in row[2] for row in ranked):
        return None  # Unstructured amounts still use the bounded sentence reader.
    if not ranked: return [], plan
    ranked.sort(key=lambda row:row[0], reverse=True)
    best, best_hit, _ = ranked[0]
    if plan.facet == 'price':
        amounts = set()
        for score,hit,line in ranked:
            if score!=best: continue
            match=re.search(r'\$\s*([\d,.]+)|([\d,.]+)\s*(?:pesos|mxn)',line,re.I)
            if match:
                try: amounts.add(Decimal(next(v for v in match.groups() if v).replace(',','')))
                except InvalidOperation: pass
        if len(amounts)>1:
            return [], Plan('ambiguous_price',plan.topic,plan.terms,plan.career)

    # Keep the list's document and section together, rather than combining unrelated rows.
    selected = [(h,line) for score,h,line in ranked
                if h['version_id']==best_hit['version_id'] and h['section']==best_hit['section'] and score[:2]==best[:2]]
    if plan.facet == 'requirements' and plan.topic == 'admision' and not plan.terms & {'registro','preinscripcion','pre'}:
        selected = [(h,line) for score,h,line in ranked if h['version_id']==best_hit['version_id'] and score[1]>=5]
        if any('expediente' in plain(h['section']) for h,line in selected):
            selected = [(h,line) for h,line in selected if 'documentos para la pre' not in plain(h['section'])]
    if plan.facet == 'routes':
        # The authoritative overview may list all routes in one sentence.
        selected = [(h,line) for score,h,line in ranked if score[:2]==best[:2] and h['version_id']==best_hit['version_id']]
    if plan.facet == 'purpose':
        selected = [(h,line) for score,h,line in ranked
                    if score[0]==best[0] and score[1]>=3 and h['version_id']==best_hit['version_id']]
    if plan.facet == 'faculty':
        number = re.search(r'\b(\d+)\b',question)
        count = int(number[1]) if number else 3
        selected = selected[:min(max(count,1),8)]
    if plan.facet in {'location','hours','payment','return','price','modality','purpose'}:
        selected = selected[:12] if plan.facet == 'purpose' else selected[:3] if plan.facet == 'modality' else selected[:1]
    if plan.facet == 'procedure' and plan.topic == 'becas':
        for score,h,line in ranked:
            if h['version_id']==best_hit['version_id'] and re.search(r'solicita atencion|acude a|solicita en',plain(line)):
                selected.append((h,line))
    # Preserve source order for steps and lists.
    selected.sort(key=lambda row:(row[0]['ordinal'],row[0]['text'].find(row[1])))
    unique,seen={},set()
    for h,line in selected:
        if plain(line) in seen: continue
        seen.add(plain(line));unique.setdefault(h['chunk_id'],(h,[]))[1].append(line)
    if len(unique)>8 or sum(len(line) for _,lines in unique.values() for line in lines)>6000:
        return [], Plan('need_narrow',plan.topic,plan.terms,plan.career)
    return [(h,(h['section']+'\n' if plan.facet=='requirements' and len(unique)>1 else '')+'\n'.join(lines)) for h,lines in unique.values()][:8], plan


def readable_row(line, facet=None):
    if facet in {"faculty_profile", "curriculum"}:
        return line
    cells=line.split('|')
    if len(cells)>1 and all(':' in cell for cell in cells):
        values=[cell.split(':',1)[1].strip() for cell in cells]
        if facet == 'faculty': return values[0]+(' — '+values[1] if len(values)>1 and '@' in values[1] else '')
        if facet in {'location','hours'}:
            pattern = r'edificio|planta|ubicad|avenida' if facet == 'location' else r'\d{1,2}:\d{2}'
            details = [value for value in values if re.search(pattern,plain(value))]
            if details: return values[0]+': '+'; '.join(dict.fromkeys(details))
        # Currency rows carry the concept, amount, and sometimes UMA as a distinct column.
        if len(values)>=2 and re.match(r'\$\s*\d',values[1]): return values[0]+': '+values[1]
        return '; '.join(cell.strip() for cell in cells)
    return line


def conditional_procedure(hits, question):
    """Use published conditional section labels to clarify an unspecified application type."""
    plan = plan_question(question)
    if plan.facet != 'procedure' or plan.topic != 'becas': return None
    if plan.terms & {'ingreso','reinscripcion','tsu','continuidad','renovar','externa','externas'}: return None
    choices = []
    for hit in hits:
        if 'beca' in plain(hit['title']) and re.match(r'^\d+\.\d+\.',hit['section']):
            title = re.sub(r'^\d+(?:\.\d+)*\.?\s*','',hit['section'])
            if title not in choices: choices.append(title)
    return choices if len(choices)>1 else None
