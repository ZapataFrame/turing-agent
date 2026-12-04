"""Prepare pinned Whisper weights explicitly; never invoked by conversation requests."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]


def sha256_file(path):
    hasher = hashlib.sha256()
    with path.open('rb') as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b''):
            hasher.update(chunk)
    return hasher.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--from-directory', type=Path, help='Reuse an existing model after checking every hash')
    parser.add_argument('--output', type=Path, default=ROOT / 'runtime/voices/whisper-base')
    args = parser.parse_args()
    manifest = json.loads((ROOT / 'tools/speech-input/model.json').read_text(encoding='utf-8'))
    args.output.mkdir(parents=True, exist_ok=True)
    for item in manifest['files']:
        target = args.output / item['name']
        if target.is_file() and sha256_file(target) == item['sha256']:
            continue
        pending = target.with_suffix(target.suffix + '.partial')
        try:
            if args.from_directory:
                shutil.copyfile(args.from_directory / item['name'], pending)
            else:
                url = f"https://huggingface.co/{manifest['repo']}/resolve/{manifest['revision']}/{item['name']}"
                with urlopen(url, timeout=90) as response, pending.open('wb') as output:
                    remaining = item['bytes'] + 1
                    while remaining:
                        data = response.read(min(1024 * 1024, remaining))
                        if not data:
                            break
                        output.write(data)
                        remaining -= len(data)
            if pending.stat().st_size != item['bytes'] or sha256_file(pending) != item['sha256']:
                raise ValueError('Model size or SHA-256 mismatch: ' + item['name'])
            pending.replace(target)
        finally:
            pending.unlink(missing_ok=True)
    print('Whisper base: archivos y SHA-256 verificados.')


if __name__ == '__main__':
    main()
