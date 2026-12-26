#!/usr/bin/env python3
"""Try the page checks of `ve qc --page` on cuts that were already made, and write one table.

A new check becomes a refusal only after it has been run on three past cuts, one of them with a known fault, and has
caught the fault without false alarms (config/ve/page-checks.json; docs/ve/STATUS.md). This script is that trial for the
four page rows. It takes the compiled props of past cuts (docs/plans/<piece>/ve/props.<cut>.json are committed), opens
each cut's own page in the browser, runs the checks and writes what each found.

    python3 scripts/ve/page_trial.py docs/plans/<piece>/ve/props.<cut>.json [more props ...] [--out <folder>]
    python3 scripts/ve/page_trial.py <props ...> --stand-in      # where the cut's media is not on this machine

A cut's recording, sound and pictures are never committed, so on most machines they are missing. With --stand-in each
missing file is replaced by a plain grey clip, silence or a plain grey picture, and a brand mark or logo that the
repository holds is taken from the repository. The page's own words and layout are then read exactly as in the real
cut, so the layout, reading-time and text-size rows are a fair trial. The contrast row is not: text drawn over his
footage is measured against grey instead. The table says, for every cut, how many files were stand-ins.

Without --stand-in a cut with missing media is skipped and named. Nothing is rendered, filed or sent, and no file of
any piece is changed: each cut's props are copied to the output folder before a path in them is touched.
"""
from __future__ import annotations

import argparse
import copy
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts'))
from velib import qc_page  # noqa: E402
from velib.common import ffmpeg, load_json, write_json  # noqa: E402

VIDEO, SOUND, PICTURE = ('.mp4', '.mov', '.webm', '.mkv'), ('.wav', '.mp3', '.m4a', '.aac'), ('.png', '.jpg', '.jpeg', '.webp')


def media_fields(props: dict) -> list[tuple[dict | list, str | int, str]]:
    """Every place the props name a media file: (holder, key, path). The same walk ve-render.mjs stages."""
    found = []

    def walk(value):
        if isinstance(value, dict):
            for key, item in value.items():
                if key in ('src', 'logoSrc') and isinstance(item, str):
                    found.append((value, key, item))
                else:
                    walk(item)
        elif isinstance(value, list):
            for item in value:
                walk(item)

    walk(props)
    tiles = ((props.get('layout') or {}).get('ground') or {}).get('tiles') if isinstance((props.get('layout') or {}).get('ground'), dict) else None
    for index, tile in enumerate(tiles or []):
        if isinstance(tile, str):
            found.append((tiles, index, tile))
    return found


def in_repository(path: str, root: Path = ROOT) -> Path | None:
    """The repository's own copy of a staged file: the part of the path after an `assets/src/` staging folder, or after
    the last `assets/`, when the repository holds that file."""
    plain = path.replace('\\', '/')
    for marker in ('/assets/src/', '/src/'):
        if marker in plain:
            candidate = root / plain.split(marker, 1)[1]
            if candidate.is_file():
                return candidate
    if '/assets/' in plain:
        candidate = root / 'assets' / plain.rsplit('/assets/', 1)[1]
        if candidate.is_file():
            return candidate
    return None


def stand_in(kind: str, folder: Path, seconds: float, size: tuple[int, int]) -> Path:
    """One plain grey clip, one silent sound and one plain grey picture, made once per cut."""
    folder.mkdir(parents=True, exist_ok=True)
    if kind == 'video':
        out = folder / 'stand-in.mp4'
        if not out.is_file():
            subprocess.run([ffmpeg(), '-v', 'error', '-y', '-f', 'lavfi', '-i', f'color=c=0x808080:s={size[0]}x{size[1]}:r=30:d={seconds:.2f}',
                            '-pix_fmt', 'yuv420p', '-c:v', 'libx264', '-crf', '30', str(out)], check=True)
    elif kind == 'sound':
        out = folder / 'stand-in.wav'
        if not out.is_file():
            subprocess.run([ffmpeg(), '-v', 'error', '-y', '-f', 'lavfi', '-i', 'anullsrc=r=48000:cl=mono', '-t', f'{seconds:.2f}', str(out)], check=True)
    else:
        out = folder / 'stand-in.png'
        if not out.is_file():
            from PIL import Image  # noqa: PLC0415
            Image.new('RGB', size, (128, 128, 128)).save(out)
    return out


def localise(props: dict, props_path: Path, folder: Path, allow_stand_in: bool) -> tuple[dict, dict]:
    """A copy of the props whose media all exist here, and a note of what was swapped. Raises ValueError naming the
    missing files when stand-ins are not allowed."""
    trial = copy.deepcopy(props)
    note = {'media': 0, 'present': 0, 'from_repository': 0, 'stand_in': 0, 'dropped': []}
    # A sting is checked byte for byte before a page opens, so a missing one cannot be stood in for: it is left out.
    # The cut's own frames do not move (the props stay on the cut's clock).
    for holder, key in ((trial, 'sting'), (trial.get('ending') or {}, 'sting')):
        clip = holder.get(key)
        if isinstance(clip, dict) and not (props_path.parent / clip.get('src', '')).is_file() and not Path(clip.get('src', '')).is_file():
            if not allow_stand_in:
                raise ValueError(f"missing media: {clip.get('src')}")
            holder.pop(key)
            note['dropped'].append('sting')
    seconds = trial['durationFrames'] / float(trial.get('fps') or 30) + 2
    size = (1080, 1920) if trial.get('aspect') == '9:16' else (1920, 1080)
    missing = []
    for holder, key, path in media_fields(trial):
        if path.startswith(('http://', 'https://')):
            continue
        note['media'] += 1
        local = Path(path) if Path(path).is_absolute() else props_path.parent / path
        if local.is_file():
            holder[key] = str(local)
            note['present'] += 1
            continue
        held = in_repository(path)
        if held is not None:
            holder[key] = str(held)
            note['from_repository'] += 1
            continue
        suffix = Path(path.replace('\\', '/')).suffix.lower()
        kind = 'video' if suffix in VIDEO else 'sound' if suffix in SOUND else 'picture' if suffix in PICTURE else None
        if not allow_stand_in or kind is None:
            missing.append(path)
            continue
        holder[key] = str(stand_in(kind, folder / 'stand-ins', seconds, size))
        note['stand_in'] += 1
    if missing:
        raise ValueError(f'missing media ({len(missing)} file(s), first: {missing[0]}); give --stand-in to read the page without it')
    return trial, note


def try_cut(props_path: Path, out: Path, allow_stand_in: bool, cfg: dict) -> dict:
    name = f'{props_path.parent.parent.name}.{props_path.stem.removeprefix("props.")}'
    row = {'cut': name, 'props': str(props_path)}
    try:
        folder = out / name
        trial, note = localise(load_json(props_path), props_path, folder, allow_stand_in)
        local = write_json(folder / 'props.json', trial)
        plan = qc_page.plan(trial['durationFrames'], trial.get('fps') or 30, cfg, trial.get('beats'), trial.get('events'))
        audit = qc_page.read(local, plan, folder, cfg=cfg, last_frame=int(trial['durationFrames']) - 1)
        rows = qc_page.rows(audit, folder, cfg, trial.get('captions'))
        write_json(folder / 'page-findings.json', qc_page.findings_doc(audit, rows))
        qc_page.clear_shots(folder)
        row.update(status='read', media=note, moments=len(audit['samples']),
                   rows={k: {'pass': v['pass'], 'value': v['value'], 'first': [
                       {a: f.get(a) for a in ('code', 'grade', 'text', 'frames', 'held_s', 'needs_s', 'px_per_1080', 'worst_ratio') if f.get(a) is not None}
                       for f in v.get('findings', [])[:5]]} for k, v in rows.items()})
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
        row.update(status='not read', reason=str(error)[:400])
    return row


def table(rows: list[dict]) -> str:
    lines = ['| Cut | Media | Layout (fails, listed) | Contrast (fails, listed) | Reading hold (too short) | '
             'Word limit (moments over) | Text size (too small) |',
             '|---|---|---|---|---|---|---|']
    for row in rows:
        if row['status'] != 'read':
            lines.append(f"| {row['cut']} | not read: {row['reason'][:120]} | | | | | |")
            continue
        m, r = row['media'], row['rows']
        media = f"{m['present']} real, {m['from_repository']} from the repository, {m['stand_in']} stand-in" + (', sting left out' if m['dropped'] else '')
        contrast = f"{r['page.contrast']['value']['failing']}, {r['page.contrast']['value']['listed']}" + (' (not valid over stand-in footage)' if m['stand_in'] else '')
        hold, size = r['page.reading_hold']['value'], r['page.text_size']['value']
        # Both ways the reading-hold row can fail are shown: lines gone too soon, and moments with too many words on one card.
        crowded = f"{hold['moments_over_word_limit']} moments" + (f", up to {hold['most_words_at_once']} words" if hold.get('most_words_at_once') else '')
        small = f"{size['too_small']} of {size['texts']} texts"
        if size.get('too_small_only_if_scaled_by_width') is not None:      # a wide cut: the floor's scaling is an open question
            small += (f" at {size['floor_px_on_this_page']:g} px; {size['too_small_only_if_scaled_by_width']} more if the floor is "
                      f"{size['floor_px_if_scaled_by_width']:g} px (open question for Krish)")
        lines.append(f"| {row['cut']} | {media} | {r['page.layout']['value']['failing']}, {r['page.layout']['value']['listed']} | {contrast} | "
                     f"{hold['too_short']} of {hold['lines']} lines | {crowded} | {small} |")
    return '\n'.join(lines)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description='Try the page checks on past cuts and write one table.')
    parser.add_argument('props', nargs='+')
    parser.add_argument('--out', default=str(ROOT / '.cache' / 've' / 'page-trial'))
    parser.add_argument('--stand-in', action='store_true', help='replace media that is not on this machine with plain grey stand-ins')
    args = parser.parse_args(argv)
    out, cfg = Path(args.out), qc_page.config()
    rows = [try_cut(Path(p).resolve(), out, args.stand_in, cfg) for p in args.props]
    write_json(out / 'trial.json', {'schema': 've-page-trial/1', 'stand_in': args.stand_in, 'cuts': rows})
    text = table(rows)
    (out / 'trial.md').write_text(text + '\n', encoding='utf-8')
    print(text)
    print(f'page trial: {sum(1 for r in rows if r["status"] == "read")} of {len(rows)} cut(s) read -> {out / "trial.json"}')
    return 0 if all(r['status'] == 'read' for r in rows) else 1


if __name__ == '__main__':
    raise SystemExit(main())
