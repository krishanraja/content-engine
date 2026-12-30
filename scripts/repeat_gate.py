#!/usr/bin/env python3
"""The repeat gate: every maker runs it on a finished asset before the asset is handed to Krish. It checks the asset
against every correction he gave twice or more (taste-engine's taste_repeat_checks, the latest whole week, for the
venture), and every hand-off refuses an asset with no passing receipt.

Ruling (Krish, 2026-12-07): the repeat gate stops an asset only when a deterministic check fails for a correction traced
to his own words; everything else is flagged, never stopped.

    python3 scripts/repeat_gate.py --format carousel --venture publication --piece <id> \\
        --files card-1.png card-2.png --receipt <folder>/repeat-gate.json [--layout layout.json] [--qc qc.<cut>.json] \\
        [--words words.txt] [--no-log]
    python3 scripts/repeat_gate.py --self-test     # synthetic pictures, made here, prove every check can fail and pass
    python3 scripts/repeat_gate.py --check         # the map is whole; lists repeated corrections with no check (CI)

For each repeated correction that applies to the format (config/repeat-checks.json):

    a deterministic check fails, the correction is traced to his words (linked_by 'evidence')   fail, blocked, exit 1
    a deterministic check fails, linked by layer or not linked                                   flagged, not blocked
    every check that applies passes                                                              pass
    no check applies or one could not run, the format has a critic                               judge: pending, and
                                                                                                 repeat-judge.md is
                                                                                                 written beside the
                                                                                                 receipt for it
    no check applies or one could not run, no critic                                             flag: flagged

A correction with no entry in the map is still checked, by the critic or as a flag. The rows are read live from the
engine (GET /api/repeat-gate); when that is unreachable, from the `repeats` section of config/rejection-floor.json if it
has one; else the asset was not checked against them, and the gate says so: exit 3 and a receipt that hands it off
with that as a flag, never as a pass of any correction (the ruling above: only a failed deterministic check traced to
his words stops an asset; an unread list is flagged). Each run's
rows are posted to POST /api/repeat-gate when it is reachable; a failed post never fails the hand-off, and the gate
says so.

The same live read carries Krish's in-force instructions for the venture (the view taste_in_force: the lasting
instructions he typed, in his exact words; Ruling, Krish, 2026-12-30). After the verdicts the gate prints the ones that
match the format, marked as said by him and in force, for the maker and the critic to hold the asset to. They are never
a check and never change a verdict or the receipt. In a GitHub Actions log, which is public, only their count is
printed; when the view is not there yet or the live read failed, nothing is printed and the gate runs as before.

On a carousel the gate also reads the finish of every picture, whatever corrections the week holds
(config/repeat-checks.json `finish`; scripts/carousel_layout.py finish_flags): type cut off at the edge of the picture,
one word alone on the last line of a block of type, and type outside the safe box. Each is named with its file, kept
on the receipt as `preflight` and shown on the hand-off as a flag. None of them stops an asset: they are a reading of
pixels, and the ruling above stops an asset only for a failed check traced to his own words.

The receipt binds each asset's sha256 and lists every correction's mode and verdict. Hand-offs read it through
handoff_problems(): a blocked receipt always refuses; from the map's `from` date a missing or failed one refuses too;
a flag passes and is shown on the hand-off.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
for p in (HERE, HERE / 'post-pack'):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))
import repeat_checks  # noqa: E402

SCHEMA = 'repeat-gate/1'
FLOOR = ROOT / 'config' / 'rejection-floor.json'
ROUTE = '/api/repeat-gate'
ORDER = {'pass': 0, 'pending': 1, 'flagged': 2, 'fail': 3}


class RowsUnreadable(Exception):
    """Neither the live list nor the floor's copy could be read: the gate passes nothing."""


# ---------------------------------------------------------------------------------------------------------- the rows

def _live(venture: str, fetch=None) -> dict:
    if fetch is None:
        if not os.environ.get('ENGINE_OPERATOR_TOKEN'):
            raise ValueError('no engine operator key in this session')
        import board_web
        fetch = board_web.call
    answer = fetch('GET', f'{ROUTE}?venture={venture}')
    if not isinstance(answer, dict) or answer.get('ok') is not True or not isinstance(answer.get('rows'), list):
        raise ValueError('the engine did not answer with the repeat list')
    return answer


def _fallback(venture: str, floor_path: Path = FLOOR) -> dict | None:
    """The floor's copy (config/rejection-floor.json `repeats`), when the rejections engine wrote one."""
    try:
        data = json.loads(Path(floor_path).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None
    section = data.get('repeats') if isinstance(data, dict) else None
    if isinstance(section, dict) and isinstance(section.get(venture), dict):
        section = section[venture]
    if isinstance(section, list):
        section = {'rows': section}
    if not isinstance(section, dict) or not isinstance(section.get('rows'), list):
        return None
    rows = [r for r in section['rows'] if isinstance(r, dict) and r.get('venture', venture) == venture]
    return {'week_start': section.get('week_start'), 'rows': rows}


IN_FORCE: dict = {'rows': [], 'more': 0}  # his in-force instructions, as the last live read answered them


def load_rows(venture: str, *, fetch=None, floor_path: Path = FLOOR) -> tuple[list[dict], str, str | None, str]:
    """The latest whole week's rows: live, else the floor's copy, else RowsUnreadable. Returns (rows, source, week,
    why the live read failed, or ''). A live answer's in-force instructions are kept in IN_FORCE for in_force_notice()."""
    IN_FORCE.update(rows=[], more=0)
    try:
        answer = _live(venture, fetch)
        if isinstance(answer.get('in_force'), list):
            IN_FORCE.update(rows=answer['in_force'], more=answer.get('in_force_more') if isinstance(answer.get('in_force_more'), int) else 0)
        return answer['rows'], 'live', answer.get('week_start'), ''
    except Exception as error:  # noqa: BLE001  any failure of the live read falls back, never passes
        why = f'{type(error).__name__}: {error}'
    copy = _fallback(venture, floor_path)
    if copy is None:
        raise RowsUnreadable(f'the live repeat list could not be read ({why}) and config/rejection-floor.json has no '
                             '`repeats` section')
    return copy['rows'], 'fallback', copy.get('week_start'), why


def in_force_notice(fmt: str, *, public_log: bool | None = None) -> list[str]:
    """The lines the gate prints for his in-force instructions that match the format (scripts/floor.py words them).
    In a public log, only the count. Never raises: these lines are a reminder, never a check."""
    try:
        import floor
        if public_log is None:
            public_log = os.environ.get('GITHUB_ACTIONS') == 'true'
        return floor.in_force_lines(IN_FORCE['rows'], fmt, IN_FORCE['more'], words=not public_log)
    except Exception:  # noqa: BLE001  a reminder that cannot be worded never fails the gate
        return []


def rows_sha(rows: list[dict]) -> str:
    return hashlib.sha256(json.dumps(rows, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


# ---------------------------------------------------------------------------------------------------------- the gate

def applies(slug: str, fmt: str, cfg: dict) -> bool:
    f = cfg['formats'][fmt]
    prefixes = f.get('slug_prefixes')
    if prefixes and not any(slug.startswith(p) for p in prefixes):
        return False
    entry = cfg['slugs'].get(slug)
    return entry is None or fmt in entry.get('formats', [])


def _verdict_for(results: list[dict], row: dict, fmt: str, cfg: dict) -> tuple[str, str, bool, str]:
    """(mode, verdict, blocked, detail) for one asset and one correction, from the results of the checks that apply."""
    critic = cfg['formats'][fmt].get('critic')
    failed = [r for r in results if r['result'] == 'fail']
    unmeasured = [r for r in results if r['result'] == 'unmeasured']
    if failed:
        detail = '; '.join(f"{r['check']}: {r['detail']}" for r in failed)
        if row.get('linked_by') == 'evidence':
            return 'deterministic', 'fail', True, detail
        return 'deterministic', 'flagged', False, f'{detail} (linked by {row.get("linked_by") or "none"}, so flagged, not stopped)'
    if results and not unmeasured:
        return 'deterministic', 'pass', False, '; '.join(f"{r['check']}: {r['detail']}" for r in results)
    why = ('; '.join(f"{r['check']}: {r['detail']}" for r in unmeasured) if unmeasured
           else 'no deterministic check measures it on this asset')
    if critic:
        return 'judge', 'pending', False, f'{why}: the {critic} answers it (repeat-judge.md)'
    return 'flag', 'flagged', False, f'{why}: no critic for this format, so flagged for Krish'


def finish_flags(fmt: str, files: list, cfg: dict, ctx: dict) -> list[str]:
    """The finish of each picture, read whatever correction is being checked (config/repeat-checks.json `finish`):
    type cut off at the edge, one word alone on a last line, type outside the safe box, each named with its file.
    Flags only, never a verdict; a picture the measure cannot read adds nothing here (its own checks say so)."""
    if fmt not in ((cfg.get('finish') or {}).get('formats') or []):
        return []
    out = []
    for f in files:
        if repeat_checks.kind_of(f) != 'image':
            continue
        try:
            import carousel_layout
            measured = repeat_checks._layout(f, ctx)
            if 'error' not in measured:
                out += carousel_layout.finish_flags(Path(f).name, measured)
        except Exception:  # noqa: BLE001  a flag that cannot be read never fails the gate
            continue
    return out


def run_gate(fmt: str, venture: str, piece: str | None, files: list, rows: list[dict], *, cfg: dict | None = None,
             layout: dict | None = None, qc: dict | None = None, words: str | None = None, ctx_extra: dict | None = None,
             source: str = 'live', week_start: str | None = None) -> dict:
    cfg = cfg or repeat_checks.config()
    if fmt not in cfg['formats']:
        raise ValueError(f'unknown format "{fmt}": one of {", ".join(cfg["formats"])}')
    files = [Path(f) for f in files]
    shas = {str(f): repeat_checks.sha256_file(f) for f in files}
    ctx = {'format': fmt, 'sha': shas, 'layout_receipt': layout, 'qc': qc,
           'words': {str(f): words for f in files} if words else {}, **(ctx_extra or {})}
    slugs = []
    seen = set()
    for row in sorted(rows, key=lambda r: (-int(r.get('evidence_count') or 0), str(r.get('slug')))):
        slug = str(row.get('slug') or '')
        if not slug or slug in seen or not applies(slug, fmt, cfg):
            continue
        seen.add(slug)
        entry = cfg['slugs'].get(slug) or {}
        per_asset = []
        for f in files:
            kind = repeat_checks.kind_of(f)
            wanted = [c for c in entry.get('checks', []) if kind in cfg['checks'][c]['kinds']
                      or (c == 'hype' and ctx['words'].get(str(f)))]
            results = [repeat_checks.run(c, f, cfg, ctx) for c in wanted]
            mode, verdict, blocked, detail = _verdict_for(results, row, fmt, cfg)
            per_asset.append({'file': f.name, 'sha256': shas[str(f)], 'mode': mode, 'verdict': verdict,
                              'blocked': blocked, 'detail': detail, 'checks': results})
        worst = max(per_asset, key=lambda a: (ORDER[a['verdict']], a['blocked'])) if per_asset else None
        slugs.append({'slug': slug, 'evidence_count': row.get('evidence_count'), 'linked_by': row.get('linked_by'),
                      'standard_ids': row.get('standard_ids') or [], 'how_to_check': row.get('how_to_check'),
                      'judge': entry.get('judge') or f'Does this asset still carry the correction "{slug}"?',
                      'configured': bool(entry), 'mode': worst['mode'] if worst else 'flag',
                      'verdict': worst['verdict'] if worst else 'flagged', 'blocked': any(a['blocked'] for a in per_asset),
                      'detail': worst['detail'] if worst else 'no asset given', 'assets': per_asset})
    blocked = [s['slug'] for s in slugs if s['blocked']]
    return {
        'schema': SCHEMA, 'made_by': 'repeat_gate', 'venture': venture, 'piece': piece, 'format': fmt,
        'ran_at': dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds'), 'source': source,
        'week_start': week_start, 'rows_sha256': rows_sha(rows), 'ruling': cfg.get('ruling'),
        'assets': [{'file': f.name, 'sha256': shas[str(f)]} for f in files],
        'slugs': slugs, 'blocked': blocked,
        'flags': [f"{s['slug']}: {s['verdict']} ({s['mode']})" for s in slugs if s['verdict'] in ('flagged', 'pending')],
        'preflight': finish_flags(fmt, files, cfg, ctx),
        'passed': not blocked,
    }


def judge_card(receipt: dict, cfg: dict | None = None) -> str | None:
    """The critic's card: every correction no check could settle, with its question and how to check it."""
    cfg = cfg or repeat_checks.config()
    pending = [s for s in receipt['slugs'] if s['mode'] == 'judge']
    if not pending:
        return None
    critic = cfg['formats'][receipt['format']].get('critic')
    lines = [f"# Repeat gate: for the {critic}", '',
             f"Piece {receipt.get('piece') or '(none)'}, format {receipt['format']}, venture {receipt['venture']}. "
             'These are corrections Krish gave twice or more that no deterministic check settled on these files. '
             'Answer each yes or no with the file and what you saw; a no goes back to the maker before the hand-off.', '',
             '## Files', ''] + [f"- {a['file']} sha256 {a['sha256']}" for a in receipt['assets']] + ['']
    for s in pending:
        lines += [f"## {s['slug']} (given {s.get('evidence_count')} times, linked by {s.get('linked_by')})", '',
                  f"Question: {s['judge']}", '']
        if s.get('how_to_check'):
            lines += [f"How to check: {s['how_to_check']}", '']
        lines += [f"Why it is here: {s['detail']}", '']
    return '\n'.join(lines)


def log_runs(receipt: dict, fetch=None) -> tuple[bool, str]:
    """One repeat_gate_runs row per asset and correction. Never raises: a failed post is said, never a failed hand-off."""
    runs = [{'venture': receipt['venture'], 'piece': receipt.get('piece'), 'format': receipt['format'],
             'asset_sha256': a['sha256'], 'slug': s['slug'], 'mode': a['mode'], 'verdict': a['verdict'],
             'blocked': a['blocked'], 'detail': a['detail'][:2000]} for s in receipt['slugs'] for a in s['assets']]
    if not runs:
        return True, 'nothing to log'
    try:
        if fetch is None:
            if not os.environ.get('ENGINE_OPERATOR_TOKEN'):
                raise ValueError('no engine operator key in this session')
            import board_web
            fetch = board_web.call
        written = 0
        for i in range(0, len(runs), 200):
            answer = fetch('POST', ROUTE, {'runs': runs[i:i + 200]})
            if not isinstance(answer, dict) or answer.get('ok') is not True:
                raise ValueError('the engine refused the runs')
            written += int(answer.get('written') or 0)
        return True, f'{written} row(s) logged'
    except Exception as error:  # noqa: BLE001
        return False, f'{type(error).__name__}: {error}'


def write_receipt(receipt: dict, out: Path, cfg: dict | None = None) -> Path | None:
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    card = judge_card(receipt, cfg) if receipt.get('slugs') else None
    # Beside the receipt: repeat-judge.md, or repeat-judge.<cut>.md beside repeat-gate.<cut>.json (one per cut of a piece).
    name = (cfg or repeat_checks.config())['judge_card']
    if out.name.startswith('repeat-gate.') and out.name != 'repeat-gate.json':
        name = 'repeat-judge.' + out.name[len('repeat-gate.'):].removesuffix('.json') + '.md'
    card_path = out.parent / name
    if card:
        card_path.write_text(card, encoding='utf-8')
        receipt['judge_card'] = card_path.name
    out.write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    return card_path if card else None


# ----------------------------------------------------------------------------------------------------- the hand-offs

def binds(date: str | None, cfg: dict | None = None) -> bool:
    """A missing receipt refuses for a piece dated from the map's `from`, or with no date at all."""
    if not date:
        return True
    return str(date)[:10] >= (cfg or repeat_checks.config())['from']


def read_receipt(where) -> dict | None:
    if isinstance(where, dict):
        return where
    if where is None:
        return None
    if not isinstance(where, (str, Path)):
        return None
    p = Path(where)
    if p.is_dir():
        p = p / repeat_checks.config()['receipt_file']
    def unique(pairs):
        fields = dict(pairs)
        if len(fields) != len(pairs):
            raise ValueError('duplicate field in repeat check')
        return fields

    try:
        value = json.loads(p.read_text(encoding='utf-8'), object_pairs_hook=unique)
        return value if isinstance(value, dict) else None
    except (OSError, ValueError, RecursionError):
        return None


def file_handoff(receipt, files, *, fmt, piece, need=True):
    """Check a complete maker run. A shared image can have different corrections in two formats.

    files maps each expected basename to its digest. The order of the command line is immaterial.
    The critic and live service may still have work to do, even when these records agree.
    """
    if not isinstance(receipt, dict) or receipt.get('schema') != SCHEMA:
        return handoff_problems(None, need=need)
    invalid = [f'Incomplete or inconsistent {fmt} repeat receipt. Run the check again for this piece.']
    slugs, flags = receipt.get('slugs'), receipt.get('flags')

    def stopped(item):
        return isinstance(item, dict) and (item.get('blocked') or item.get('verdict') == 'fail')

    def contains_stop(row):
        assets = row.get('assets') if isinstance(row, dict) else None
        return stopped(row) or (isinstance(assets, list) and any(map(stopped, assets)))

    if receipt.get('blocked') or (isinstance(slugs, list) and any(map(contains_stop, slugs))):
        # A stopped run never clears an earlier piece, even before the hand-off cutover.
        return ['the repeat gate stopped it. Check the blocked corrections in repeat-gate.json'], []
    if not need:
        return [], flags if isinstance(flags, list) else []
    if receipt.get('made_by') != 'repeat_gate' or receipt.get('passed') is not True or receipt.get('blocked') != []:
        return invalid, []
    cfg = repeat_checks.config()
    if fmt not in cfg['formats'] or receipt.get('format') != fmt or receipt.get('venture') != cfg['venture']:
        return [f'The repeat gate receipt is for another format or venture. Run --format {fmt} for this publication.'], []
    if piece and receipt.get('piece') != piece:
        return ['The repeat gate receipt belongs to another piece. Run it with --piece for this piece.'], []

    def same_files(assets):
        return (isinstance(assets, list) and len(assets) == len(files)
                and all(isinstance(a, dict) and isinstance(a.get('file'), str) for a in assets)
                and {a['file']: a.get('sha256') for a in assets} == files)

    if not files or not same_files(receipt.get('assets')):
        return ['the repeat gate receipt is for other bytes or filenames. Recheck all files together.'], []
    if not isinstance(slugs, list) or not isinstance(flags, list) or not all(isinstance(f, str) for f in flags):
        return invalid, []
    if receipt.get('unread') is True:
        # The 7 December ruling permits a genuinely unread list, always with a visible flag.
        if slugs or receipt.get('source') is not None or not receipt.get('error'):
            return invalid, []
        return [], ['The corrections list was unavailable. No repeated corrections were checked.']
    if 'unread' in receipt or receipt.get('source') not in ('live', 'fallback') or receipt.get('error'):
        return invalid, []
    expected_flags = []
    seen = set()
    for row in slugs:
        if (not isinstance(row, dict) or not isinstance(row.get('slug'), str) or not row['slug']
                or row['slug'] in seen or row.get('blocked') is not False or not applies(row['slug'], fmt, cfg)
                or not same_files(row.get('assets'))):
            return invalid, []
        seen.add(row['slug'])
        for asset in row['assets']:
            checks = asset.get('checks')
            if not isinstance(checks, list) or any(
                    not isinstance(c, dict) or c.get('result') not in ('pass', 'fail', 'unmeasured')
                    or not isinstance(c.get('check'), str) or not isinstance(c.get('detail'), str) for c in checks):
                return invalid, []
            mode, verdict, blocked, _ = _verdict_for(checks, row, fmt, cfg)
            if (blocked or asset.get('blocked') is not False
                    or (asset.get('mode'), asset.get('verdict')) != (mode, verdict)):
                return invalid, []
        worst = max(row['assets'], key=lambda a: ORDER[a['verdict']])
        if (row.get('verdict'), row.get('mode')) != (worst['verdict'], worst.get('mode')):
            return invalid, []
        if row['verdict'] != 'pass':
            expected_flags.append(f"{row['slug']}: {row['verdict']} ({row['mode']})")
    if flags != expected_flags:
        return invalid, []
    return [], flags + _finish(receipt)


def _finish(receipt: dict) -> list[str]:
    """The receipt's finish flags as a hand-off shows them: flags, never a refusal."""
    found = receipt.get('preflight') if isinstance(receipt, dict) else None
    return [f'finish: {p}' for p in found if isinstance(p, str)] if isinstance(found, list) else []


def handoff_problems(where, shas=(), *, need: bool = True) -> tuple[list[str], list[str]]:
    """(problems, flags) for a hand-off. A blocked receipt always refuses; a missing, unreadable, failed or unbound one
    refuses when `need`; a flagged or pending correction passes and comes back as a flag to show on the hand-off."""
    receipt = read_receipt(where)
    if receipt is None or receipt.get('schema') != SCHEMA:
        return ([('no repeat gate receipt: run python3 scripts/repeat_gate.py --format <maker> --venture publication '
                  '--piece <id> --files <the files> --receipt <folder>/repeat-gate.json')] if need else []), []
    problems, flags = [], list(receipt.get('flags') or []) + _finish(receipt)
    if receipt.get('blocked'):
        stopped = [s for s in receipt.get('slugs') or [] if s.get('blocked')]
        problems.append('the repeat gate stopped it: ' + '; '.join(f"{s['slug']} ({s.get('detail')})" for s in stopped)
                        if stopped else 'the repeat gate stopped it: ' + ', '.join(receipt['blocked']))
        return problems, flags
    if need and receipt.get('passed') is not True:
        problems.append('the repeat gate did not pass it: ' + str(receipt.get('error') or 'no verdict'))
    bound = {a.get('sha256') for a in receipt.get('assets') or []}
    other = [s for s in shas if s and s not in bound]
    if need and other:
        problems.append(f'the repeat gate receipt is for other bytes: {len(other)} file(s) here were not checked; run it '
                        'again on these files')
    return problems, flags


# ------------------------------------------------------------------------------------------------------------- check

def check(cfg: dict | None = None, rows: list[dict] | None = None) -> tuple[list[str], list[str]]:
    """(problems, notes): the map is whole (every slug names checks that exist, formats that exist and a judge
    question; every check has a measure), and the repeated corrections with no deterministic check, listed."""
    cfg = cfg or repeat_checks.config()
    problems, notes = [], []
    for name in ('from', 'venture', 'receipt_file', 'judge_card', 'formats', 'checks', 'slugs'):
        if name not in cfg:
            problems.append(f'config/repeat-checks.json has no "{name}"')
    if problems:
        return problems, notes
    for name, c in cfg['checks'].items():
        if name not in repeat_checks.MEASURES:
            problems.append(f'check "{name}" has no measure in scripts/repeat_checks.py')
        for key, value in c.items():
            if key.endswith('bar') and isinstance(value, str) and '#' in value:
                try:
                    repeat_checks.bar(value)
                except (OSError, ValueError, KeyError) as error:
                    problems.append(f'check "{name}" names a bar that does not resolve: {value} ({error})')
    for name, f in cfg['formats'].items():
        if f.get('export') and f['export'] not in cfg.get('export', {}):
            problems.append(f'format "{name}" names an export size that is not in "export"')
    for slug, entry in cfg['slugs'].items():
        for c in entry.get('checks', []):
            if c not in cfg['checks']:
                problems.append(f'{slug} names a check that does not exist: {c}')
        for f in entry.get('formats', []):
            if f not in cfg['formats']:
                problems.append(f'{slug} names a format that does not exist: {f}')
        if not entry.get('judge'):
            problems.append(f'{slug} has no judge question for the critic')
        if not entry.get('checks'):
            notes.append(f'{slug}: no deterministic check; the critic answers it, or it is flagged')
    for row in rows or []:
        slug = row.get('slug')
        if slug and slug not in cfg['slugs']:
            notes.append(f'{slug} (repeated {row.get("evidence_count")} times): no entry in the map; judged or flagged by default')
    return problems, notes


# --------------------------------------------------------------------------------------------------------- self-test

def _cards(folder: Path) -> dict:
    """Synthetic cards, drawn here: a clean one, and one for each fault."""
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
    colours = repeat_checks._palette_colours()
    dark = min(colours, key=sum)

    def card(px=56, step=58, ground=dark, ink=(250, 250, 250), top=1230, size=(1080, 1350)):
        im = Image.new('RGB', size, ground)
        d = ImageDraw.Draw(im)
        font = ImageFont.load_default(size=px)
        y = 110
        while y < top - px:
            text = 'THE QUICK BROWN FOX JUMPS'
            d.text(((size[0] - d.textlength(text, font=font)) / 2, y), text, fill=ink, font=font)
            y += step
        return im

    made = {
        'clean': card(),
        'blurred': card().filter(ImageFilter.GaussianBlur(9)),
        'tiny': card(px=18, step=24),
        'low_contrast': card(ground=(100, 100, 100), ink=(185, 185, 185)),
        'off_palette': card(ground=(20, 200, 40)),
        'dead': card(top=400),
        'upscaled': card().resize((540, 675), Image.LANCZOS).resize((1080, 1350), Image.BICUBIC),
        'small': card().resize((720, 900), Image.LANCZOS),
    }
    out = {}
    for name, im in made.items():
        p = folder / f'{name}.png'
        im.save(p)
        out[name] = p
    return out


def self_test() -> int:
    cfg = repeat_checks.config()
    failures = []

    def expect(label, got, want):
        if got != want:
            failures.append(f'{label}: got {got!r}, want {want!r}')

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        cards = _cards(tmp)
        sha = {str(p): repeat_checks.sha256_file(p) for p in cards.values()}
        ctx = {'format': 'carousel', 'sha': sha}
        run = lambda check, name, extra=None: repeat_checks.run(check, cards[name], cfg, {**ctx, **(extra or {})})['result']  # noqa: E731

        # Every deterministic check can pass and can fail.
        for check_name, bad in [('sharpness', 'blurred'), ('text_height', 'tiny'), ('contrast', 'low_contrast'),
                                ('palette', 'off_palette'), ('dead_space', 'dead'), ('export_size', 'upscaled')]:
            expect(f'{check_name} on the clean card', run(check_name, 'clean'), 'pass')
            expect(f'{check_name} on the {bad} card', run(check_name, bad), 'fail')
        expect('export_size on the small card', run('export_size', 'small'), 'fail')
        layout = lambda fonts, px=44, c=9.0: {'files': [{'file': 'clean.png', 'fonts': fonts, 'min_text_px': px,  # noqa: E731
                                                         'canvas_width': 1080, 'min_contrast': c}]}
        expect('fonts, brand faces', run('fonts', 'clean', {'layout_receipt': layout(['Anton', 'Outfit'])}), 'pass')
        expect('fonts, an outside face', run('fonts', 'clean', {'layout_receipt': layout(['Comic Sans MS'])}), 'fail')
        expect('fonts with no receipt', run('fonts', 'clean'), 'unmeasured')
        expect('text_height from a receipt', run('text_height', 'clean', {'layout_receipt': layout(['Anton'], px=20)}), 'fail')
        expect('contrast from a receipt', run('contrast', 'clean', {'layout_receipt': layout(['Anton'], c=2.1)}), 'fail')

        video = tmp / 'cut.mp4'
        video.write_bytes(b'not really a video, only bytes to bind')
        vsha = repeat_checks.sha256_file(video)
        vctx = {'format': 'short_video', 'sha': {str(video): vsha}}
        rows_ok = {n: {'pass': True} for c in ('captions', 'joins', 'audio') for n in cfg['checks'][c]['rows']}
        for c in ('captions', 'joins', 'audio'):
            first = cfg['checks'][c]['rows'][0]
            ok = repeat_checks.run(c, video, cfg, {**vctx, 'qc': {'sha256': vsha, 'checks': rows_ok}})['result']
            bad = repeat_checks.run(c, video, cfg, {**vctx, 'qc': {'sha256': vsha, 'checks': {**rows_ok, first: {'pass': False}}}})['result']
            other = repeat_checks.run(c, video, cfg, {**vctx, 'qc': {'sha256': '0' * 64, 'checks': rows_ok}})['result']
            expect(f'{c} on a passing qc', ok, 'pass')
            expect(f'{c} on a failing qc', bad, 'fail')
            expect(f'{c} on a qc of other bytes', other, 'unmeasured')
        for found, want in [([], 'pass'), (['below the floor: cuts per minute 2 (his references 9 .. 30) is below every '
                                            'reference he keeps'], 'fail'), (['below the floor: pace not measured (x)'], 'unmeasured')]:
            got = repeat_checks.run('pace', video, cfg, {**vctx, 'pace_problems': lambda *a, f=found: f})['result']
            expect(f'pace with {found[:1]}', got, want)
        words = tmp / 'edition.txt'
        words.write_text('A plain week of news.', encoding='utf-8')
        wctx = {'format': 'edition', 'sha': {str(words): repeat_checks.sha256_file(words)}}
        for vetoes, want in [([], 'pass'), (['"game-changing" is on the kill list'], 'fail'),
                             (['the kill list could not run (node missing)'], 'unmeasured')]:
            got = repeat_checks.run('hype', words, cfg, {**wctx, 'kill': lambda t, v=vetoes: v})['result']
            expect(f'hype with {vetoes[:1]}', got, want)

        # The gate's outcomes.
        row = lambda slug, linked='evidence', n=3: {'venture': 'publication', 'slug': slug, 'evidence_count': n,  # noqa: E731
                                                    'linked_by': linked, 'standard_ids': [], 'how_to_check': None}
        gate = lambda name, rows, fmt='carousel', **kw: run_gate(fmt, 'publication', 'self-test', [cards[name]], rows, cfg=cfg, **kw)  # noqa: E731
        r = gate('blurred', [row('graphics.clarity')])
        expect('blurred, traced to his words: blocked', (r['passed'], r['slugs'][0]['verdict']), (False, 'fail'))
        r = gate('blurred', [row('graphics.clarity', 'layer')])
        expect('blurred, linked by layer: flagged', (r['passed'], r['slugs'][0]['verdict']), (True, 'flagged'))
        r = gate('clean', [row('graphics.clarity')])
        expect('clean, traced to his words: pass', (r['passed'], r['slugs'][0]['verdict']), (True, 'pass'))
        r = gate('clean', [row('graphics.motion_design')], fmt='short_video')
        expect('no check, a critic: pending', (r['slugs'][0]['mode'], r['slugs'][0]['verdict']), ('judge', 'pending'))
        r = gate('clean', [row('tone.sounds_like_him')], fmt='edition')
        expect('an edition reads tone only', r['slugs'][0]['slug'] if r['slugs'] else None, 'tone.sounds_like_him')
        r = gate('clean', [row('graphics.clarity')], fmt='edition')
        expect('an edition skips graphics', r['slugs'], [])
        r = gate('clean', [row('graphics.brand_new_thing')], fmt='meme')
        expect('an unmapped slug, no critic: flag', (r['slugs'][0]['mode'], r['slugs'][0]['verdict']), ('flag', 'flagged'))
        r = gate('clean', [row('graphics.brand_new_thing')])
        expect('an unmapped slug, a critic: judge', r['slugs'][0]['mode'], 'judge')

        # The receipt binds the bytes; a hand-off refuses a blocked, missing or unbound receipt and shows a flag.
        out = tmp / 'r' / 'repeat-gate.json'
        r = gate('clean', [row('graphics.motion_design')], fmt='short_video')
        write_receipt(r, out, cfg)
        expect('the judge card is written beside the receipt', (out.parent / cfg['judge_card']).is_file(), True)
        problems, flags = handoff_problems(out, [sha[str(cards['clean'])]])
        expect('a pending receipt hands off with a flag', (problems, len(flags)), ([], 1))
        problems, _ = handoff_problems(out, [sha[str(cards['blurred'])]])
        expect('a receipt for other bytes refuses', len(problems), 1)
        problems, _ = handoff_problems(None, [])
        expect('no receipt refuses', len(problems), 1)
        expect('no receipt before the date passes', handoff_problems(None, [], need=False)[0], [])
        problems, _ = handoff_problems(gate('blurred', [row('graphics.clarity')]), [], need=False)
        expect('a blocked receipt refuses whatever the date', len(problems), 1)

        # The rows: live, else the floor's copy, else not checked (flagged, exit 3).
        def down(*_a, **_k):
            raise OSError('unreachable')
        floor = tmp / 'floor.json'
        floor.write_text(json.dumps({'repeats': {'week_start': '2026-11-30', 'rows': [row('graphics.clarity')]}}), encoding='utf-8')
        rows, source, _, _ = load_rows('publication', fetch=lambda *_a: {'ok': True, 'rows': [row('tone.no_hype')], 'week_start': '2026-11-30'}, floor_path=floor)
        expect('live first', (source, rows[0]['slug']), ('live', 'tone.no_hype'))
        rows, source, _, _ = load_rows('publication', fetch=down, floor_path=floor)
        expect('the floor copy when live is down', (source, rows[0]['slug']), ('fallback', 'graphics.clarity'))
        floor.write_text('{}', encoding='utf-8')
        try:
            load_rows('publication', fetch=down, floor_path=floor)
            failures.append('no rows anywhere: should be unreadable')
        except RowsUnreadable:
            pass
        expect('a failed log never raises', log_runs(gate('clean', [row('graphics.clarity')]), fetch=down)[0], False)

    problems, _ = check(cfg)
    failures += problems
    if failures:
        print('repeat gate self-test: FAIL')
        for f in failures:
            print('  ' + f)
        return 1
    print('repeat gate self-test: every check failed a faulty synthetic card and passed a clean one; blocked, flagged, '
          'judged, unmapped, hash binding, hand-off and the live, floor and not-checked order all held')
    return 0


# -------------------------------------------------------------------------------------------------------------- main

def main(argv=None, *, fetch=None, floor_path: Path = FLOOR, out=print) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--format')
    ap.add_argument('--venture', default=None)
    ap.add_argument('--piece')
    ap.add_argument('--files', nargs='+')
    ap.add_argument('--receipt')
    ap.add_argument('--layout', help="the maker's layout receipt (faces used, smallest type, contrast per file)")
    ap.add_argument('--qc', help="the cut's ve qc report (qc.<cut>.json)")
    ap.add_argument('--words', help='a text file of the words on a picture or in a cut, for the copy checks')
    ap.add_argument('--no-log', action='store_true', help='do not post the runs to the engine')
    ap.add_argument('--self-test', action='store_true')
    ap.add_argument('--check', action='store_true')
    a = ap.parse_args(argv)
    cfg = repeat_checks.config()
    if a.self_test:
        return self_test()
    if a.check:
        problems, notes = check(cfg)
        for n in notes:
            out('note: ' + n)
        for p in problems:
            out('problem: ' + p)
        out(f'repeat gate map: {"FAIL" if problems else "OK"} ({len(cfg["slugs"])} corrections mapped, '
            f'{sum(1 for s in cfg["slugs"].values() if s.get("checks"))} with a deterministic check, {len(notes)} without)')
        return 1 if problems else 0
    if not (a.format and a.files and a.receipt):
        ap.error('--format, --files and --receipt are needed (or --self-test, --check)')
    venture = a.venture or cfg['venture']
    for f in a.files:
        if not Path(f).is_file():
            ap.error(f'no such file: {f}')
    read = lambda p: json.loads(Path(p).read_text(encoding='utf-8')) if p else None  # noqa: E731
    words = Path(a.words).read_text(encoding='utf-8') if a.words else None
    try:
        rows, source, week, why = load_rows(venture, fetch=fetch, floor_path=floor_path)
    except RowsUnreadable as error:
        receipt = {'schema': SCHEMA, 'made_by': 'repeat_gate', 'venture': venture, 'piece': a.piece, 'format': a.format,
                   'ran_at': dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds'), 'source': None,
                   'assets': [{'file': Path(f).name, 'sha256': repeat_checks.sha256_file(f)} for f in a.files],
                   'slugs': [], 'blocked': [],
                   'flags': [f'not checked against his repeated corrections: {error}'],
                   'passed': True, 'unread': True, 'error': str(error)}
        Path(a.receipt).parent.mkdir(parents=True, exist_ok=True)
        Path(a.receipt).write_text(json.dumps(receipt, indent=2) + '\n', encoding='utf-8')
        # Ruling (Krish, 2026-12-07): only a failed deterministic check traced to his words stops an asset; an unread
        # list is flagged on the hand-off, never a stop and never a pass of any correction.
        out(f'repeat gate: NOT CHECKED: {error}. The asset hands off with this as a flag; no correction was checked (exit 3).')
        return 3
    if why:
        out(f'repeat gate: the live list was not reachable ({why}); read the floor\'s copy of week {week}')
    receipt = run_gate(a.format, venture, a.piece, a.files, rows, cfg=cfg, layout=read(a.layout), qc=read(a.qc),
                       words=words, source=source, week_start=week)
    if a.no_log:
        receipt['logged'], note = False, 'not logged (--no-log)'
    else:
        receipt['logged'], note = log_runs(receipt, fetch)
        if not receipt['logged']:
            note = f'the runs were not logged ({note}); the hand-off is not affected'
    card = write_receipt(receipt, Path(a.receipt), cfg)
    for s in receipt['slugs']:
        out(f"  {s['slug']} (x{s.get('evidence_count')}, {s.get('linked_by')}): {s['mode']} {s['verdict']}"
            + (' BLOCKED' if s['blocked'] else '') + f" | {s['detail'][:240]}")
    if card:
        out(f'  the critic\'s card: {card}')
    for flag in receipt.get('preflight') or []:
        out(f'  finish (flagged, never stopped): {flag}')
    for line in in_force_notice(a.format):
        out(line)
    out(f"repeat gate: {'BLOCKED' if receipt['blocked'] else 'passed'} ({len(receipt['slugs'])} repeated correction(s) for "
        f"{a.format}, source {source}, {len(receipt['flags'])} flag(s)); {note}; receipt {a.receipt}")
    return 1 if receipt['blocked'] else 0


if __name__ == '__main__':
    sys.exit(main())
