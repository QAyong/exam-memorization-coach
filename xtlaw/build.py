"""Build a reproducible XTLaw skill from a fixed list of public resources."""
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
NAME = 'exam-memorization-coach'
RESOURCES = ['SKILL.md', 'references/civil-service.md', 'references/law.md',
             'scripts/export_anki.py', 'scripts/search_memory.py']


def build(tag=None):
    manifest = (ROOT / 'xtlaw/extension.json').read_bytes()
    version = json.loads(manifest)['version']
    if not re.fullmatch(r'(0|[1-9]\d*)(\.(0|[1-9]\d*)){2}', version, re.ASCII):
        raise ValueError('Expected a stable x.y.z version')
    if tag is not None and tag != 'v' + version:
        raise ValueError('Release tag must match xtlaw/extension.json')
    files = {'extension.json': manifest, 'LICENSE': (ROOT / 'LICENSE').read_bytes()}
    files['icon.svg'] = (ROOT / 'xtlaw/icon.svg').read_bytes()
    for resource in RESOURCES:
        files[f'{NAME}/{resource}'] = (ROOT / resource).read_bytes()
    if not files[f'{NAME}/SKILL.md'].startswith(f'---\nname: {NAME}\n'.encode()):
        raise ValueError('Unexpected skill name or line endings')
    output = ROOT / 'dist' / f'{NAME}-{version}.lexora-extension'
    output.parent.mkdir(exist_ok=True)
    with ZipFile(output, 'w') as package:
        for path, data in files.items():
            entry = ZipInfo(path)
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            package.writestr(entry, data)
    print(output)


if __name__ == '__main__':
    build(*sys.argv[1:])
