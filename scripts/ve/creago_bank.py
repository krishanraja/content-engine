#!/usr/bin/env python3
"""Creago's styles as ordinary motion styles in the bank (config/style-references.json), so the board's Pick a style,
the ranking, ve lint, compile and the cards treat them like every house style; only the renderer differs.

  python scripts/ve/creago_bank.py import   write the curated styles of config/ve/creago-styles.json into the bank
  python scripts/ve/creago_bank.py check    fail when the bank and the snapshot (or the render host) disagree
  python scripts/ve/creago_bank.py still <creago-cNNN> <render.mp4> [--at SECONDS]
                                            cut the board's 540x960 still from a Creago render of that style into
                                            .cache/ve/creago/stills, with stills.json beside it (source creago), for
                                            python scripts/ve.py lab still --layer motion --module <id> --file <it>

A Creago style renders on the one home computer that holds the Creago client (config/ve/tools.json `creago.host`;
Krish, 2026-12-03: "Home computer"), never in a cloud container. Until a host is registered its route carries
`needs_host`, which the board shows as "Coming soon" and lint refuses, exactly as `needs_device` does. Re-running
import after the host is set clears it. Krish's verdicts and trials on an entry are kept across imports.
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STYLES = ROOT / 'config' / 'style-references.json'
SNAPSHOT = ROOT / 'config' / 've' / 'creago-styles.json'
TOOLS = ROOT / 'config' / 've' / 'tools.json'
STILLS = ROOT / '.cache' / 've' / 'creago' / 'stills'
STILLS_MANIFEST = 'stills.json'
STILL_W, STILL_H = 540, 960

RENDERER = 'creago'
NEEDS_HOST = 'needs_host'
# What each Creago category draws, in the bank's motion_point_types.
POINTS = {
    'Explainer': ['mechanism', 'system', 'sequence'],
    'Data': ['number', 'comparison'],
    '3D': ['product', 'mechanism', 'system'],
    'Type': ['claim', 'quote'],
    'Launch': ['product', 'transformation'],
    'Story': ['claim', 'mood'],
    'Character': ['mood'],
    'Art': ['mood'],
}
# Held by every Creago style, whatever its own look: the house frame stays the house frame.
RULES = [
    'Creago draws the plate for a beat; ve composes it with the brand open and close (config/brand-palette.json), '
    'his captions, the music bed and the transitions, so the cut looks like every other house cut',
    'the plate carries the style\'s own picture; brand colour roles (config/ve/brand-tokens.json) win where they differ',
    'every picture shows the mechanism the voice names, on the word that names it',
]
AVOID = [
    'on-screen words that repeat what he says',
    'a Creago voice, music or captions inside the plate (ve owns sound and captions)',
    'a logo, a real person\'s face or a brand mark Creago invented',
]
# Fields Krish's presses write into an entry (creative_direction.style_verdict); import never overwrites them.
KEPT = ('krish_verdict', 'krish_liked_words', 'trials', 'picks', 'verdicts')


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding='utf-8'))


def bank_id(creago_id: str) -> str:
    return f'creago-{creago_id.lower()}'


def host(tools: dict | None = None) -> str | None:
    tools = load(TOOLS) if tools is None else tools
    value = ((tools.get('tools') or {}).get(RENDERER) or {}).get('host')
    return value if isinstance(value, str) and value.strip() else None


def entry(style: dict, has_host: bool, old: dict | None = None) -> dict:
    """One bank entry for a curated Creago style."""
    credit = style['credit']
    out = {
        'id': bank_id(style['id']),
        'layer': 'motion',
        'name': style['name'],
        'how': style['one_line'],
        'from': f"Creago {style['id']}, after {credit['maker']} ({credit['url']})",
        'renderer': RENDERER,
        'creago_id': style['id'],
        'credit': {'maker': credit['maker'], 'handle': credit['handle'], 'url': credit['url']},
        'example_request': style['example_request'],
        'fits': 'sometimes',
        'point_types': POINTS.get(style['category'], ['mood']),
        'formats': ['long_video', 'short_video'],
        've_route': [RENDERER] if has_host else [RENDERER, NEEDS_HOST],
        'rules': RULES,
        'avoid': AVOID,
        'krish_verdict': 'untested',
    }
    for key in KEPT:
        if old and key in old:
            out[key] = old[key]
    return out


def built_bank(data: dict, snapshot: dict, has_host: bool) -> dict:
    """The bank with its Creago entries rebuilt from the snapshot: house entries untouched and in place, the Creago
    ones after them in the snapshot's curated order."""
    by_id = {s['id']: s for s in snapshot['styles']}
    old = {m['id']: m for m in data.get('bank') or [] if m.get('renderer') == RENDERER}
    house = [m for m in data.get('bank') or [] if m.get('renderer') != RENDERER]
    creago = []
    for cid in snapshot['curated']:
        style = by_id.get(cid)
        if not style or not style.get('credit') or not style.get('one_line'):
            raise ValueError(f'{cid} is curated but has no credit or one line in {SNAPSHOT.name}: read it with creago_style first')
        creago.append(entry(style, has_host, old.get(bank_id(cid))))
    return {**data, 'bank': house + creago}


def _close(text: str, start: int) -> int:
    """The index of the bracket that closes the one opening at `start`, strings respected."""
    depth, i, in_str = 0, start, False
    while i < len(text):
        ch = text[i]
        if in_str:
            if ch == '\\':
                i += 1
            elif ch == '"':
                in_str = False
        elif ch == '"':
            in_str = True
        elif ch in '{[':
            depth += 1
        elif ch in '}]':
            depth -= 1
            if depth == 0:
                return i
        i += 1
    raise ValueError('unbalanced JSON')


def block(m: dict, indent: str = '    ') -> str:
    """One entry in the bank file's own hand layout: one key a line, values inline (creative_direction's layout)."""
    pad = indent + '  '
    return indent + '{\n' + ',\n'.join(f'{pad}{json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}' for k, v in m.items()) \
        + '\n' + indent + '}'


def write_text(text: str, new: dict) -> str:
    """The bank file with only its Creago blocks rewritten, every house entry left byte for byte."""
    data = json.loads(text)
    for m in [x for x in data.get('bank') or [] if x.get('renderer') == RENDERER]:
        hit = re.search(r',\s*\n[ \t]*(\{)\s*\n\s*"id": ' + re.escape(json.dumps(m['id'])) + r',', text)
        if not hit:
            return json.dumps(new, indent=2, ensure_ascii=False) + '\n'
        text = text[:hit.start()] + text[_close(text, hit.start(1)) + 1:]
    opening = text.index('[', text.index('"bank":'))
    end = _close(text, opening)
    body = text[:end].rstrip()
    creago = [m for m in new['bank'] if m.get('renderer') == RENDERER]
    if creago:
        body += ',\n' + ',\n'.join(block(m) for m in creago)
    out = body + '\n  ' + text[end:]
    return out if json.loads(out) == new else json.dumps(new, indent=2, ensure_ascii=False) + '\n'


def problems(data: dict, snapshot: dict, tools: dict) -> list[str]:
    want = built_bank(data, snapshot, host(tools) is not None)
    if want != data:
        return ['config/style-references.json differs from config/ve/creago-styles.json and the creago host in '
                'config/ve/tools.json: run python scripts/ve/creago_bank.py import']
    return []


def still(style_id: str, video: Path, at: float = 2.0, out: Path = STILLS, data: dict | None = None,
          run=subprocess.run) -> dict:
    """The board's still of a Creago style: one 540x960 JPEG cut from a Creago render of it (made on its home computer,
    never a frame of his recordings), with stills.json beside it (source creago) naming the style, its Creago id and the
    file's sha256, which ve lab still checks before it records the still. Nothing here files or commits it."""
    data = load(STYLES) if data is None else data
    module = next((m for m in data.get('bank') or [] if m.get('id') == style_id), None)
    if not module or module.get('renderer') != RENDERER:
        raise ValueError(f'{style_id} is not a Creago style in config/style-references.json')
    if NEEDS_HOST in (module.get('ve_route') or []):
        raise ValueError(f'{style_id} waits on its home computer: set creago.host in config/ve/tools.json and run import first')
    video = Path(video)
    if not video.is_file():
        raise ValueError(f'{video}: no such render')
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    jpeg = out / f'motion-{style_id}.jpg'
    exe = shutil.which('ffmpeg')
    if not exe:
        raise ValueError('ffmpeg is not on PATH')
    run([exe, '-y', '-loglevel', 'error', '-ss', f'{at:.3f}', '-i', str(video), '-frames:v', '1',
         '-vf', f'scale={STILL_W}:{STILL_H}:force_original_aspect_ratio=increase,crop={STILL_W}:{STILL_H}',
         '-q:v', '3', str(jpeg)], check=True)
    manifest = out / STILLS_MANIFEST
    doc = load(manifest) if manifest.is_file() else {}
    if doc.get('source') not in (None, RENDERER):
        raise ValueError(f'{manifest} belongs to another source ({doc.get("source")}): use an empty folder')
    rows = [r for r in doc.get('stills') or [] if not (r.get('layer') == 'motion' and r.get('id') == style_id)]
    rows.append({'layer': 'motion', 'id': style_id, 'creago_id': module['creago_id'], 'path': str(jpeg),
                 'sha256': hashlib.sha256(jpeg.read_bytes()).hexdigest(), 'from': video.name, 'at': at})
    doc = {'schema': 've-lab-stills/1', 'source': RENDERER, 'stills': rows}
    manifest.write_text(json.dumps(doc, indent=2) + '\n', encoding='utf-8', newline='\n')
    return doc


def main(argv: list[str]) -> int:
    cmd = argv[1] if len(argv) > 1 else 'check'
    text = STYLES.read_text(encoding='utf-8')
    data, snapshot, tools = json.loads(text), load(SNAPSHOT), load(TOOLS)
    if cmd == 'import':
        new = built_bank(data, snapshot, host(tools) is not None)
        # LF on every host: the bank is LF in the repo, and the home computer (lorimer) is Windows.
        STYLES.write_text(write_text(text, new), encoding='utf-8', newline='\n')
        n = sum(1 for m in new['bank'] if m.get('renderer') == RENDERER)
        print(f'{n} Creago styles in the bank; host: {host(tools) or "none yet (Coming soon)"}')
        return 0
    if cmd == 'check':
        found = problems(data, snapshot, tools)
        for p in found:
            print(p)
        return 1 if found else 0
    if cmd == 'still' and len(argv) >= 4:
        at = float(argv[argv.index('--at') + 1]) if '--at' in argv else 2.0
        doc = still(argv[2], Path(argv[3]), at, data=data)
        print(next(r['path'] for r in doc['stills'] if r['id'] == argv[2]))
        return 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv))
