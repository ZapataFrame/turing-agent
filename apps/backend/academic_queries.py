"""Resolve programme names and read explicit academic facts from PDF table rows."""
import re
import unicodedata


def plain(text):
    return ''.join(c for c in unicodedata.normalize('NFKD', text.casefold()) if not unicodedata.combining(c))


# Vocabulary only: durations, subjects and placement periods come from PDF passages.
PROGRAMS = {
    'Ingeniería Mecatrónica': ('mecatronica', 'im'),
    'Ingeniería en Tecnologías de la Información e Innovación Digital':
        ('tecnologias de la informacion', 'ti e innovacion digital', 'itiid', 'iti', 'ti'),
    'Ingeniería en Manufactura Avanzada': ('manufactura avanzada', 'tecnologias de manufactura', 'ima', 'itm'),
    'Ingeniería en Sistemas Automotrices': ('sistemas automotrices', 'isa'),
    'Licenciatura en Administración': ('administracion', 'la'),
    'Licenciatura en Comercio Internacional y Aduanas': ('comercio internacional', 'lcia'),
}
ORDINALS = ('propedeutico', 'primer', 'segundo', 'tercer', 'cuarto', 'quinto', 'sexto', 'septimo', 'octavo', 'noveno', 'decimo')


def programme(text):
    text = plain(text)
    found = {name for name, aliases in PROGRAMS.items()
             if any(re.search(r'\b' + re.escape(alias) + r'\b', text)
                    for alias in aliases if alias != 'la')}
    return next(iter(found)) if len(found) == 1 else None


def quarter(text):
    text = plain(text)
    for number, word in enumerate(ORDINALS):
        if re.search(r'\b' + word + r'(?:o|a)?\s+cuatrimestre\b', text):
            return number
    match = re.search(r'\b(?:cuatrimestre\s+(\d{1,2})|(\d{1,2})\s*[.º°oa]*\s+cuatrimestre)\b', text)
    return int(next(x for x in match.groups() if x)) if match else None


def intent(text):
    text = plain(text)
    if re.search(r'\b(curso|taller)\b', text):
        return None
    if re.search(r'\bestadias?\b', text) and re.search(r'cuatrimestre|cuando|periodo',text):
        return 'placement'
    if re.search(r'\b(materias|asignaturas)\b', text) and quarter(text) is not None:
        return 'subjects'
    if re.search(r'\b(dura|duran|duracion)\b', text) or ('cuantos' in text and 'cuatrimestres' in text):
        return 'duration'
    return None


def academic_answer(matches, question):
    name, kind = programme(question), intent(question)
    if not name or not kind:
        return None
    # One supported answer may cite multiple rows. Never mix versions or programmes.
    groups = {}
    for fragment, doc in matches:
        if programme(doc['title']) == name:
            groups.setdefault((doc['document_id'], doc['version']), []).append((fragment, doc))
    answers = []
    for rows in groups.values():
        values, refs, current = [], {}, None
        for fragment, doc in rows:
            for line in doc['content'].splitlines():
                if kind == 'duration':
                    match = re.search(r'(?:Campo:\s*)?Duración(?: y estructura)?\s*(?:\|\s*Información del programa)?\s*:\s*(.+)', line, re.I)
                    if match and re.search(r'\d+\s+(?:años?|meses|cuatrimestres)', match[1], re.I):
                        values.append(match[1].strip()); refs[fragment] = doc
                    continue
                match = re.match(r'Asignatura\s*/\s*Componente:\s*([^|]+)', line, re.I)
                if not match:
                    continue
                value = match[1].strip()
                if 'subtotal' in plain(value) and quarter(value) is not None:
                    current = quarter(value)
                    continue
                if kind == 'subjects' and current == quarter(question):
                    values.append(value); refs[fragment] = doc
                elif kind == 'placement' and current is not None and plain(value).startswith('estadia'):
                    values.append(str(current)); refs[fragment] = doc
        values = list(dict.fromkeys(values))
        if not values or len(refs) > 8:
            continue
        if kind == 'duration':
            if len(values) != 1:
                continue
            text = f'La duración de {name} es {values[0]}'
        elif kind == 'subjects':
            text = f'En {name}, las asignaturas del cuatrimestre {quarter(question)} son:\n' + '\n'.join('- ' + value for value in values)
        else:
            text = f'En {name}, las estadías se realizan en los cuatrimestres ' + ' y '.join(values) + '.'
        answers.append((text, refs))
    return answers[0] if len(answers) == 1 else None


def clean_table_line(line):
    """Collapse a merged cell repeated under each column by the extractor."""
    cells = line.split('|')
    if len(cells) > 1 and all(':' in cell for cell in cells):
        values = [cell.split(':', 1)[1].strip() for cell in cells]
        if len({plain(value) for value in values}) == 1:
            return values[0]
    return line


ABBREVIATIONS = {
    alias: name for name, aliases in PROGRAMS.items()
    for alias in aliases if ' ' not in alias and alias not in {'la', 'mecatronica', 'administracion'}
}


def expand_programme_abbreviations(text):
    """Expand whole programme tokens for every query, without changing ordinary articles."""
    pattern = r'\b(?:' + '|'.join(sorted(map(re.escape, ABBREVIATIONS), key=len, reverse=True)) + r')\b'

    def replace(match):
        word = match[0]
        # Lowercase «ti» is also a personal pronoun: «¿y para ti?».
        if word == 'ti' and re.search(r'\bpara\s+$', text[:match.start()], re.I):
            return word
        return ABBREVIATIONS[word.casefold()]

    text = re.sub(pattern, replace, text, flags=re.I)
    # LA is accepted as an explicit uppercase acronym in a career context.
    text = re.sub(r'\b((?i:de|en|carrera))\s+LA(?=\s*(?:[?¿.,;!]|$))',
                  lambda m: m[1] + ' Licenciatura en Administración', text)
    return text
