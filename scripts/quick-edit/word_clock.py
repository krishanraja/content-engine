"""word_clock: one reader for every shape a word clock has here, shared by clip_finder.py and word_editor.py.

  {"w": " So", "s": 0.1, "e": 0.5}                          quick-edit and snackable
  {"w": 12, "word": "So", "onset_s": 0.1, "end_s": 0.5}     ve conform (words.<cut>.json; w is the signed script's index)
  {"word"|"text": "So", "start"|"onset_s": .., "end"|"end_s": ..}   whisper and edit_pass, and a ve take's aligner

A piece whisper split off a word (".ai", "%") is joined back to the word before it, so no cut lands inside a word.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path


class ClockError(Exception):
    pass


def sha256_file(path) -> str:
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def _raw(data, aligner):
    if isinstance(data, dict) and isinstance(data.get('aligners'), dict):
        return data['aligners'][aligner]['words']
    if isinstance(data, dict) and isinstance(data.get('segments'), list) and 'words' not in data:
        return [w for seg in data['segments'] for w in seg.get('words') or []]
    return data.get('words') if isinstance(data, dict) else data


def read(data, aligner='a') -> list[dict]:
    """[{n, w, s, e, last_n, script_w}]: n and last_n are 1-based entries of the file, as snackable.py counts them;
    script_w is the word's index in the signed script when the clock carries one, else None."""
    raw = _raw(data, aligner)
    if not isinstance(raw, list) or not raw:
        raise ClockError('no words in this clock')
    out = []
    for n, w in enumerate(raw, 1):
        text = next((w[k] for k in ('word', 'text', 'w') if isinstance(w.get(k), str)), None)
        start = next((w[k] for k in ('onset_s', 'start', 's') if w.get(k) is not None), None)
        end = next((w[k] for k in ('end_s', 'end', 'e') if w.get(k) is not None), None)
        if text is None or start is None or end is None:
            raise ClockError(f'word {n} needs its text, its start and its end')
        start, end = float(start), float(end)
        if end < start or (out and start < out[-1]['s']):
            raise ClockError(f'word {n}: the clock runs backwards')
        clean = text.strip()
        index = w['w'] if type(w.get('w')) is int else None
        if out and index is None and clean and not clean[0].isalnum() and clean[0] in '.%,!?;:' and start - out[-1]['e'] < 0.08:
            out[-1].update(w=out[-1]['w'] + clean, e=end, last_n=n)
            continue
        out.append({'n': n, 'last_n': n, 'w': clean, 's': start, 'e': end, 'script_w': index})
    return out


def load(path, aligner='a') -> list[dict]:
    return read(json.loads(Path(path).read_text(encoding='utf-8')), aligner)


def script_length(path) -> int:
    data = json.loads(Path(path).read_text(encoding='utf-8'))
    return len(data['words'] if isinstance(data, dict) else data)


def remove_ranges(kept, length: int, why: str) -> list[dict]:
    """The signed script's words that are not kept, as the spec's edit.remove ranges (from_w and to_w inclusive, why)."""
    kept = set(kept)
    if any(w is None or not 0 <= w < length for w in kept):
        raise ClockError('a kept word is not in the signed script: this clock and this script are not the same cut')
    out = []
    for w in range(length):
        if w in kept:
            continue
        if out and out[-1]['to_w'] == w - 1:
            out[-1]['to_w'] = w
        else:
            out.append({'from_w': w, 'to_w': w, 'why': why})
    return out
