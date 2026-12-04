"""The clone gate's consumer: a take the clone generated is not ingested or filed when krish-clone's gate report marks it
fail.

Voice-fleet research, V02 (4 Dec 2026): gate every clone take before Krish hears it. krish-clone owns the judge (`clone
gate`, its speaker match and delivery profile; built in that repository, on his home computer, since face and voice media
never leave his machines). This repository only reads the verdict it writes. Ruling (Krish, 2026-12-04): do all of the
voice-fleet work and merge everything to main with updated docs.

It is off unless a report is present: with no clone-gate.json in the piece's ve folder (or none given), nothing changes.
It never generates, regenerates or scores anything.

The report (krish-clone's `clone gate` output, copied beside the piece as <ve dir>/clone-gate.json):

    {
      "schema": "krish-clone-gate/1",
      "generated_at": "2026-12-04T10:00:00Z",              optional
      "takes": [
        {"sha256": "<64 hex: the bytes of the take's .wav>", "file": "vo-1.wav", "verdict": "pass" | "fail",
         "reasons": ["speaker match 0.41 under 0.62", ...]}   reasons optional
      ]
    }

krish-clone's own summary file, `gate-report.json` (`"format": "krish-clone.gate-report/1"`), is read as it is: its
`gated` list carries the same file, sha256, verdict and reasons for every take, so it can be copied in unchanged.

A take is matched by the sha256 of its bytes, never by its name. `verdict` may also be given as `"pass": true|false`. A
take the report does not name is ungated: it is reported, not refused, so a report about other takes never blocks one.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

REPORT_FILE = 'clone-gate.json'
SCHEMAS = ('krish-clone-gate/1',)
KRISH_CLONE_FORMAT = 'krish-clone.gate-report/1'
SHA = re.compile(r'^[0-9a-f]{64}$')


def load(path: str | Path) -> dict:
    """The report, checked: a known schema and every take with a sha256 and a pass or fail verdict."""
    path = Path(path)
    doc = json.loads(path.read_text(encoding='utf-8-sig'))
    if isinstance(doc, dict) and doc.get('format') == KRISH_CLONE_FORMAT:
        if not isinstance(doc.get('gated'), list):
            raise ValueError(f'{path}: a {KRISH_CLONE_FORMAT} summary with no gated list; rerun `clone gate` with '
                             'a krish-clone that writes each take\'s sha256')
        doc = {**doc, 'schema': SCHEMAS[0], 'takes': doc['gated']}
    if not isinstance(doc, dict) or doc.get('schema') not in SCHEMAS:
        raise ValueError(f"{path}: not a clone gate report (schema {', '.join(SCHEMAS)} or format {KRISH_CLONE_FORMAT})")
    takes = doc.get('takes')
    if not isinstance(takes, list):
        raise ValueError(f'{path}: takes must be a list')
    out = []
    for index, take in enumerate(takes):
        sha = str((take or {}).get('sha256') or '').lower()
        if not SHA.match(sha):
            raise ValueError(f'{path}: takes.{index}.sha256 is not a sha256')
        verdict = take.get('verdict')
        if verdict is None and isinstance(take.get('pass'), bool):
            verdict = 'pass' if take['pass'] else 'fail'
        if verdict not in ('pass', 'fail'):
            raise ValueError(f'{path}: takes.{index}.verdict must be pass or fail')
        out.append({'sha256': sha, 'file': take.get('file'), 'verdict': verdict,
                    'reasons': [str(r) for r in take.get('reasons') or []]})
    return {**doc, 'takes': out, 'path': str(path)}


def find(ve_dir: str | Path, given: str | Path | None = None) -> dict | None:
    """The report given, else <ve dir>/clone-gate.json, else None (the gate is off)."""
    if given:
        return load(given)
    path = Path(ve_dir) / REPORT_FILE
    return load(path) if path.is_file() else None


def verdict(report: dict | None, sha256: str) -> dict | None:
    """The report's entry for these bytes, or None when there is no report or it does not name them."""
    if not report:
        return None
    sha = str(sha256).lower()
    return next((t for t in report['takes'] if t['sha256'] == sha), None)


def problem(report: dict | None, sha256: str, what: str) -> str | None:
    """Why `what` (a take or a cut's voice) may not go on, or None. Only a fail refuses."""
    entry = verdict(report, sha256)
    if entry is None or entry['verdict'] == 'pass':
        return None
    why = '; '.join(entry['reasons']) or 'no reason given'
    return (f"{what} (sha256 {str(sha256)[:12]}) failed krish-clone's clone gate ({why}; {report['path']}): it is not "
            'ingested or filed; regenerate it only with his yes and a credit booking (ve voice clone)')


def cut_problems(spec: dict, cut: str, ve_dir: str | Path, report: dict | None = None) -> list[str]:
    """For filing: the cut's voice, when it is a generated (clone) voice the gate report marks fail."""
    report = report if report is not None else find(ve_dir)
    if not report:
        return []
    take = (spec.get('cuts') or {}).get(cut, {}).get('take')
    voices = [a for a in spec.get('assets') or [] if a.get('kind') == 'voice' and a.get('id') == take and a.get('sha256')]
    out = []
    for voice in voices:
        found = problem(report, voice['sha256'], f"the clone voice {voice['id']}")
        if found:
            out.append(f'clone gate: {found}')
    return out


def status(report: dict | None, sha256: str) -> str:
    """One line on the take's gate, for printing."""
    if not report:
        return 'clone gate: off (no clone-gate.json)'
    entry = verdict(report, sha256)
    if entry is None:
        return f"clone gate: {report['path']} does not name these bytes (sha256 {str(sha256)[:12]}); ungated"
    return f"clone gate: {entry['verdict']}" + (f" ({'; '.join(entry['reasons'])})" if entry['reasons'] else '')
