#!/usr/bin/env python3
"""Every file, test and npm script the gate records name is there.

    python3 scripts/check_named_files.py              config/critic-calibration.json, config/gates.json, config/failures.json
    python3 scripts/check_named_files.py --self-test  a missing name planted in each place one can stand

config/critic-calibration.json named a test that was never committed for eight weeks, so the Critic's calibration read
as tested by a file nobody had. Read here, in every string of the three files:
  - a path under one of the repository's own top folders (a pattern with * must match something)
  - a Python test named as a module, tests.name_test.Class.method: the file, and the class and method in it
  - npm run <script>
Left out: a guard's `was`, which lists the files it replaced; `krish`, his own words, which nobody may edit to clear a
check; a name that follows another repository's; and the names in GONE. "scripts/captions" in a sentence can be two
words, so outside a field that holds one path a name counts when it has a file extension, a closing slash or a *.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RECORDS = ('config/critic-calibration.json', 'config/gates.json', 'config/failures.json')
# Files the records tell the story of, deleted on purpose. A name that comes back, or that no record speaks of any
# more, leaves this list.
GONE = {
    'fixtures/ve/design-lock/face-with-proof/': 'four frames deleted for good on Krish\'s words of 18 Nov 2026 (stills-from-rejected-thu5-take)',
    'apps/renderer/src/engine/mocks/face-with-proof.tsx': 'deleted with those frames (stills-from-rejected-thu5-take)',
}
# Folders are part of a name only when the text before them is not: a home computer's path or a Drive path is no name here.
PATH = re.compile(r'(?<![\w/.%~:\\-])((?:\.?[\w-]+/)+[\w.@*{}-]*[\w*}/-])')
SKIPPED = ('was', 'krish')
ONE_PATH = ('.file', '.repo_path')
# "ai-harness's `docs/x.md`" is a file there and not here.
ELSEWHERE = re.compile(r"""(?:krishanraja/(?!content-engine\b)[\w.-]+|\b(?:(?:an)?other\ repositor(?:y|ies)|ai-harness|answers-engine|content-watcher
    |control[ -]cent(?:er|re)|divergence-engine|filearchives|ghostwriter|growth(?:-makeyourmindup)?|humour-engine|inspirationhouse
    |krish-clone|makeyourmindup|mindmake|strategist|taste-engine))(?:['\u2019]s)?[\s`"'(:]*\Z""", re.I | re.X)
MODULE = re.compile(r'(?<![\w/.])tests((?:\.\w+)+)')
NPM = re.compile(r'\bnpm run ([\w:.-]*\w)')


def strings(node, where=''):
    """Every string in a record with where it stands, less the fields in SKIPPED."""
    if isinstance(node, dict):
        for key, value in node.items():
            if key not in SKIPPED:
                yield from strings(value, f'{where}.{key}' if where else key)
    elif isinstance(node, list):
        for i, value in enumerate(node):
            yield from strings(value, f'{where}[{value["id"] if isinstance(value, dict) and value.get("id") else i}]')
    elif isinstance(node, str):
        yield where, node


def tops(root: Path) -> set[str]:
    out = subprocess.run(['git', 'ls-files', '--cached', '--others', '--exclude-standard'], cwd=root, capture_output=True, text=True, check=True).stdout
    return {line.split('/', 1)[0] for line in out.splitlines() if '/' in line}


def path_there(root: Path, name: str) -> bool:
    return any(root.glob(name.rstrip('/'))) if '*' in name else (root / name).exists()


def module_missing(root: Path, dotted: str) -> str | None:
    """What of tests.name_test.Class.method is not there: the file, or a name the file does not define."""
    parts = dotted.strip('.').split('.')
    file = root / 'tests' / f'{parts[0]}.py'
    if not file.is_file():
        return f'tests/{parts[0]}.py'
    text = file.read_text(encoding='utf-8')
    for part in parts[1:]:
        if not re.search(rf'\b(?:class|def)\s+{re.escape(part)}\b', text):
            return f'{part} in tests/{parts[0]}.py'
    return None


def missing(root: Path = ROOT, records=RECORDS, gone=GONE) -> tuple[list[str], int]:
    """(each name that is not there and where it is named, how many names were read)."""
    folders, out, count, spoken = tops(root), [], 0, set()
    scripts = json.loads((root / 'package.json').read_text(encoding='utf-8')).get('scripts', {})
    for record in records:
        for where, text in strings(json.loads((root / record).read_text(encoding='utf-8'))):
            for found in PATH.finditer(text):
                name = found.group(1)
                if name.split('/', 1)[0] not in folders or ELSEWHERE.search(text[:found.start()]):
                    continue
                if not (where.endswith(ONE_PATH) or re.search(r'\.\w+$|/$|\*', name)):
                    continue
                count += 1
                if name in gone:
                    spoken.add(name)
                elif not path_there(root, name):
                    out.append(f'{record}, {where}: {name}')
            for dotted in MODULE.findall(text):
                count += 1
                lost = None if dotted == '.py' else module_missing(root, dotted)
                if lost:
                    out.append(f'{record}, {where}: {lost}')
            for script in NPM.findall(text):
                count += 1
                if script not in scripts:
                    out.append(f'{record}, {where}: npm run {script}')
    for name, why in gone.items():
        if (root / name).exists():
            out.append(f'scripts/check_named_files.py, GONE: {name} is back ({why})')
        elif name not in spoken:
            out.append(f'scripts/check_named_files.py, GONE: no record names {name} any more')
    return out, count


def self_test() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for name, body in {'package.json': '{"scripts": {"check:real": "x"}}', 'scripts/real.py': '',
                           'tests/real_test.py': 'class Real:\n    def test_it(self): pass\n'}.items():
            (root / name).parent.mkdir(parents=True, exist_ok=True)
            (root / name).write_text(body, encoding='utf-8')
        subprocess.run(['git', 'init', '-q'], cwd=root, check=True)

        def lost(row, gone=()):
            (root / 'record.json').write_text(json.dumps({'failures': [{'id': 'F0', **row}]}), encoding='utf-8')
            return missing(root, ('record.json',), {name: 'why' for name in gone})[0]

        for row in ({'test': 'tests/real_test.py (what it covers)'}, {'test': 'python3 scripts/real.py --self-test'},
                    {'test': 'python3 -m unittest tests.real_test.Real.test_it'}, {'test': 'npm run check:real'},
                    {'what': 'scripts/*.py'}, {'guards': [{'was': ['scripts/retired.py']}]},
                    {'krish': 'scripts/planted.py is wrong'}, {'what': 'He said the scripts/captions were off, and tests/looks too'},
                    {'what': "another repository's `scripts/planted.py`"}, {'what': 'krishanraja/ai-harness scripts/planted.py'},
                    {'what': "ai-harness's `tests/planted_test.py`"}, {'where': '3 Posts/scripts/a.py, %HOME%/scripts/b.py and https://example.com/scripts/c.py'}):
            assert lost(row) == [], (row, lost(row))
        for row, name in (({'test': 'tests/planted_test.py (what it covers)'}, 'tests/planted_test.py'),
                          ({'guards': [{'file': 'scripts/planted.py'}]}, 'scripts/planted.py'),
                          ({'guards': [{'file': 'scripts/planted'}]}, 'scripts/planted'),
                          ({'what': 'the folder scripts/planted/ holds it'}, 'scripts/planted/'),
                          ({'what': "ai-harness's rule, kept in scripts/planted.py"}, 'scripts/planted.py'),
                          ({'what': 'scripts/planted-*.py'}, 'scripts/planted-*.py'),
                          ({'test': 'python3 -m unittest tests.planted_test'}, 'tests/planted_test.py'),
                          ({'test': 'python3 -m unittest tests.real_test.Planted'}, 'Planted in tests/real_test.py'),
                          ({'test': 'npm run check:planted'}, 'npm run check:planted')):
            found = lost(row)
            assert len(found) == 1 and found[0].endswith(name) and 'F0' in found[0], (row, found)
        assert lost({'what': 'scripts/told.py was deleted'}, ['scripts/told.py']) == []
        assert 'any more' in lost({'what': 'nothing'}, ['scripts/told.py'])[0]
        assert 'is back' in lost({'what': 'scripts/real.py'}, ['scripts/real.py'])[0]
    print('named files self-test: ok')


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if '--self-test' in argv:
        self_test()
        return 0
    out, count = missing()
    if out:
        print(f'{len(out)} name(s) in the gate records that are not there:\n  ' + '\n  '.join(out))
        return 1
    print(f'named files: {count} names in {", ".join(RECORDS)}, all there')
    return 0


if __name__ == '__main__':
    sys.exit(main())
