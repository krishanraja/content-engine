"""The edge-case register and the matrix (roadmap Step 5, 1 Dec 2026; Krish: "Ensuring that every possible imaginable edge
case is taken care of and accounted for").

- register(): config/ve/edge-cases.json, every case with its detector, its behaviour and the test that proves it (or
  `open`, with the plan for a detector; never counted as handled).
- missing_tests(): guarded cases whose named test does not exist (tests/ve_edge_cases_test.py fails on any).
- matrix(): every video type (story type x cuts x picture source) against every take (framing x ground), each through
  `ve match` (velib/matcher.py) on the live recipe bank: a recipe, the approved fallback, or a named refusal. No cell is
  ever left without an outcome.
- report(): the register and the matrix as Markdown, for Krish."""
from __future__ import annotations

import itertools
import re
from pathlib import Path

from .common import CONFIG, ROOT, load_json

CUT_SETS = (('short',), ('long',), ('short', 'long'))


def register() -> dict:
    return load_json(CONFIG / 'edge-cases.json')


def missing_tests(cases: list[dict] | None = None) -> list[str]:
    out = []
    for case in cases if cases is not None else register()['cases']:
        if case.get('status') != 'guarded':
            continue
        ref = case.get('test') or ''
        path, _, name = ref.partition('::')
        file = ROOT / path
        if not name or not file.is_file() or not re.search(rf'^\s+def {re.escape(name)}\(', file.read_text(encoding='utf-8'), re.M):
            out.append(f'{case["id"]}: its test {ref or "(none)"} does not exist')
    return out


def _spec(content: str, cuts: tuple[str, ...], source: str) -> dict:
    from . import matcher  # noqa: PLC0415
    aspects = {k: v['aspect'] for k, v in matcher.types()['cuts'].items()}
    take = 'take' if source == 'take' else None
    spec = {'format': 'voice-led-pictures' if source == 'voiceover' else 'face-with-proof', 'brand': {'series': None},
            'style': {'content': content}, 'objects': [], 'assets': [],
            'cuts': {c: {'aspect': aspects[c], 'take': take, 'beats': [{'id': 'b0', 'uses': []}]} for c in cuts}}
    if source == 'voiceover':
        spec['assets'].append({'id': 'voice', 'kind': 'voice'})
    return spec


def matrix(bank: dict | None = None, used: dict | None = None) -> list[dict]:
    """Every cell: {content, cuts, source, framing, ground, pick, fallback, refusal}."""
    from . import matcher  # noqa: PLC0415
    cfg = matcher.types()
    bank = matcher.recipes() if bank is None else bank
    used = {} if used is None else used
    rows = []
    for content, cuts, source in itertools.product(matcher.story_types(), CUT_SETS, list(cfg['sources'])):
        takes = list(itertools.product(cfg['framing']['values'], cfg['ground']['values'])) if source == 'take' else [(None, None)]
        for framing, ground in takes:
            probes = {'take': {'framing': framing, 'ground': ground}} if source == 'take' else {}
            result = matcher.match(_spec(content, cuts, source), probes, used=used, bank=bank)
            rows.append({'content': content, 'cuts': '+'.join(cuts), 'source': source, 'framing': framing, 'ground': ground,
                         'pick': result['pick'], 'fallback': result['fallback'],
                         'refusal': None if result['pick'] else result['reason']})
    return rows


def report(rows: list[dict] | None = None) -> str:
    reg = register()
    rows = matrix() if rows is None else rows
    cases = reg['cases']
    guarded = [c for c in cases if c['status'] == 'guarded']
    lines = ['# The edge-case register and matrix', '',
             f'{len(cases)} cases: {len(guarded)} guarded by a named test, {len(cases) - len(guarded)} open with a plan. '
             f'The matrix runs {len(rows)} combinations of video type and take through `ve match`.', '',
             '## Open cases (no detector yet)', '']
    lines += [f'- **{c["case"]}** ({c["id"]}): {c.get("plan", "")}' for c in cases if c['status'] != 'guarded']
    lines += ['', '## Guarded cases', '', '| Case | What the engine does | Proved by |', '|---|---|---|']
    lines += [f'| {c["case"]} | {c["behaviour"]} | `{c["test"].split("::")[-1]}` |' for c in guarded]
    picks: dict[str, int] = {}
    for row in rows:
        key = row['pick'] or 'refused'
        picks[key] = picks.get(key, 0) + 1
    lines += ['', '## The matrix', '', '| Outcome | Cells |', '|---|---|']
    lines += [f'| {k} | {v} |' for k, v in sorted(picks.items(), key=lambda kv: -kv[1])]
    lines += ['', '| Source | Framing | Ground | Cuts | Pick |', '|---|---|---|---|---|']
    seen = set()
    for row in rows:
        key = (row['source'], row['framing'], row['ground'], row['cuts'])
        if key in seen:
            continue
        seen.add(key)
        lines.append(f'| {row["source"]} | {row["framing"] or "-"} | {row["ground"] or "-"} | {row["cuts"]} | '
                     f'{row["pick"] or "refused: " + str(row["refusal"])} |')
    return '\n'.join(lines) + '\n'


def write_report(path: Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(report(), encoding='utf-8')
    return path
