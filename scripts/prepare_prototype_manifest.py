"""Prepare a hash-bound import manifest for the completed prototype PDFs."""
import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def prepare(output):
    control = json.loads((ROOT / 'docs/rag-sources/document-control.json').read_text())
    rows = []
    now = datetime.now(timezone.utc).isoformat()
    # The importer confines local_path to the manifest directory.
    pdf_root = ROOT / 'runtime/rag-pdfs'
    if output.parent.resolve() != pdf_root.resolve():
        raise ValueError('El manifiesto debe guardarse junto a los PDF en runtime/rag-pdfs/')
    for doc in control['documents']:
        source = ROOT / 'docs/rag-sources' / doc['source_file']
        if sha256(source.read_bytes()).hexdigest() != doc['source_sha256']:
            raise ValueError(f'Fuente modificada sin actualizar su control: {source.name}')
        pdf = pdf_root / (source.stem + '.pdf')
        if not pdf.read_bytes().startswith(b'%PDF-'):
            raise ValueError(f'PDF inválido: {pdf.name}')
        rows.append({
            'local_path': pdf.name, 'sha256': sha256(pdf.read_bytes()).hexdigest(),
            'title': doc['title'], 'period': doc['applicable_period'],
            'publisher': 'Equipo del prototipo Kiosco UPV',
            'source_url': 'https://github.com/ZapataFrame/turing-agent/blob/main/docs/rag-sources/' + source.name,
            'source_type': 'synthetic_demo', 'retrieved_at': now, 'validity': 'unknown',
            'prototype_scope': '0015-prototype-document-corpus',
            'document_id': doc['document_id'], 'version': doc['version'],
            'source_sha256': doc['source_sha256'],
            'completion_manifest': doc['completion_provenance']['manifest'],
        })
    output.write_text(''.join(json.dumps(row, ensure_ascii=False) + '\n' for row in rows))
    return len(rows)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT / 'runtime/rag-pdfs/prototype-manifest.jsonl')
    args = parser.parse_args()
    print(f'{prepare(args.output)} documentos preparados en {args.output}')
