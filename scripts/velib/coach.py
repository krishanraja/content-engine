"""ve coach: a teleprompter coach that listens. It replays a recorded take through a streaming recogniser, follows him
line by line through the approved script, and flags each line he skipped, fumbled or drifted from, with a take log.

Voice-fleet research, V03 (4 Dec 2026): Teleprompter's VoiceGlide already scrolls with his voice, so the only new value
is flagging skipped, fumbled or drifting lines as he goes, plus a per-line take log. Ruling (Krish, 2026-12-04): do all of
the voice-fleet work and merge everything to main with updated docs.

What it does, all local and free:

  - the script is split into lines the way narration_diff reads it (a line ends at . ? !), from the teleprompter text he
    read or the signed script words (script.words.json);
  - a recogniser turns the take's sound into timed words as it plays, chunk by chunk, as a live coach would hear them.
    Three sit behind one interface (`Recognizer`):
      sherpa     sherpa-onnx's streaming Zipformer transducer, an optional dependency (`pip install sherpa-onnx`, with a
                 model folder holding tokens.txt and the encoder, decoder and joiner .onnx files). It is the one built for
                 a live coach: hotwords from his lexicon need a transducer (Moonshine has none);
      whisper    the faster-whisper the listen pass uses (velib/hear.py), when sherpa-onnx is not installed. It is not
                 streaming: the whole take is heard first, so its latency means nothing and only its words are compared;
      record     the take record's own clock (aligner A, the forced alignment ve ingest wrote). Free and instant; it is the
                 reference a streaming recogniser is measured against;
  - a tracker follows a cursor through the script as each word arrives: a word found a little ahead moves the cursor (the
    script words between are not said), a word found behind it in the same line is a restart, a hesitation (um, uh) is a
    hesitation, and anything else is a word he added. When the cursor leaves a line, that line is judged and, if it went
    wrong, flagged at that moment, as the coach would tell him;
  - verdicts per line: `skipped` (under half of its words said), `fumbled` (a restart, a hesitation, or added words over a
    third of the line), `drifting` (said, but under 85% of its words in order: a paraphrase), else `ok`.

The pass bar (V03's one-week test) is checked on real takes later, with `evaluate`: recall of the lines that truly went
wrong (at least 80%), false alarms a minute (at most 1) and the real-time factor (under 0.5: processing time over audio
time). The truth is a reviewer's labels (`--labels`, a JSON list of line numbers, or {"lines": [...]}) or, failing those,
the same tracker run over the take record's clock (`--against record`).

It is advisory only. It writes coach.<take>.json and coach.<take>.md in the piece's ve folder, bound to the media's and the
script's sha256. Conform never reads it as a decision, nothing here edits a cut, and Teleprompter is never written to.
"""
from __future__ import annotations

import json
import re
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Iterable, Iterator, Protocol

from . import lexicon
from .common import sha256_file, write_json

_POST_PACK = str(Path(__file__).resolve().parents[1] / 'post-pack')
if _POST_PACK not in sys.path:
    sys.path.insert(0, _POST_PACK)
import narration_diff  # noqa: E402

SCHEMA = 've-coach/1'
RATE = 16000
CHUNK_S = 0.1
LOOKAHEAD = 12            # script tokens ahead of the cursor a heard word may move it to
STOPWORD_JUMP = 3         # a common word moves the cursor no further than this (a "the" far ahead is not his place)
SKIP_BELOW = 0.5          # share of a line's words said, under which the line was skipped
DRIFT_BELOW = 0.85        # share said in order, under which the line drifted (a paraphrase)
EXTRA_SHARE = 1 / 3       # added words over this share of the line make it fumbled
PASS_BAR = {'recall_min': 0.8, 'false_alarms_per_min_max': 1.0, 'rtf_max': 0.5}
STOPWORDS = frozenset('a an and are as at be but by for from has have i if in is it its of on or so that the their then '
                      'there this to was we were what when which who will with you your'.split())
VERDICTS = ('ok', 'skipped', 'fumbled', 'drifting')


# ------------------------------------------------------------------ the script

def script_lines_from_text(text: str) -> list[dict]:
    """Script tokens ({'c', 'w', 'line'}) from the teleprompter text, a line per sentence (narration_diff.script_tokens)."""
    out = []
    for tok in narration_diff.script_tokens(text):
        if tok['c']:
            out.append({'c': tok['c'], 'w': tok['w'], 'line': tok['sent']})
    # Renumber lines 1.. in order: narration_diff counts a paragraph break as a sentence too.
    seen: dict[int, int] = {}
    for tok in out:
        tok['line'] = seen.setdefault(tok['line'], len(seen) + 1)
    return out


def script_text_from_words(doc: dict) -> str:
    """The signed script words (script.words.json) as one text, so a line still ends at . ? !"""
    words = doc.get('words') if isinstance(doc, dict) else doc
    return ' '.join(str(w.get('word') or w.get('text') or '') for w in words or [])


def load_script(path: str | Path) -> tuple[list[dict], str]:
    """Script tokens and the file's sha256, from a .json (signed script words) or a text file (what he read)."""
    path = Path(path)
    raw = path.read_text(encoding='utf-8-sig')
    text = script_text_from_words(json.loads(raw)) if path.suffix == '.json' else raw
    tokens = script_lines_from_text(text)
    if not tokens:
        raise ValueError(f'{path}: no script words')
    return tokens, sha256_file(path)


def line_texts(tokens: list[dict]) -> dict[int, str]:
    out: dict[int, list[str]] = {}
    for tok in tokens:
        out.setdefault(tok['line'], []).append(tok['w'])
    return {n: ' '.join(ws) for n, ws in out.items()}


# ------------------------------------------------------------------ the recognisers

class Recognizer(Protocol):
    """Timed words as a take plays. Each word is {'text', 's', 'e', 'at_s'}: its span in the take and the audio time at
    which the recogniser gave it (the coach could have spoken then). `streaming` says whether at_s means anything."""
    name: str
    streaming: bool

    def words(self, samples, rate: int = RATE, chunk_s: float = CHUNK_S) -> Iterator[dict]: ...


class RecordRecognizer:
    """The take record's clock (aligner A): the reference, free and instant."""
    streaming = False

    def __init__(self, record: dict):
        self.record = record
        self.name = f"record:{record['aligners']['a']['name']}"

    def words(self, samples=None, rate: int = RATE, chunk_s: float = CHUNK_S) -> Iterator[dict]:
        for w in self.record['aligners']['a']['words']:
            yield {'text': w['text'], 's': float(w['onset_s']), 'e': float(w['end_s']), 'at_s': float(w['end_s'])}


class WhisperRecognizer:
    """faster-whisper, as the listen pass runs it (velib/hear.py): the fallback when sherpa-onnx is not installed. Not
    streaming: the take is heard whole, so only its words and its real-time factor are compared."""
    streaming = False

    def __init__(self, model: str = 'small', hotwords: str | None = None):
        self.model, self.hotwords = model, hotwords
        self.name = f'whisper:{model}'

    def words(self, samples, rate: int = RATE, chunk_s: float = CHUNK_S) -> Iterator[dict]:
        from faster_whisper import WhisperModel  # noqa: PLC0415
        segments, _info = WhisperModel(self.model, device='cpu', compute_type='int8').transcribe(
            samples, language='en', word_timestamps=True, vad_filter=False, hotwords=self.hotwords or None,
            condition_on_previous_text=False)
        for seg in segments:
            for w in seg.words or []:
                yield {'text': w.word.strip(), 's': float(w.start), 'e': float(w.end), 'at_s': float(w.end)}


def model_files(model_dir: str | Path) -> dict:
    """tokens.txt and the encoder, decoder and joiner of a streaming Zipformer transducer in one folder (an int8 file is
    preferred where both are present)."""
    folder = Path(model_dir)
    if not folder.is_dir():
        raise ValueError(f'{folder}: no sherpa-onnx model folder (download a streaming Zipformer transducer)')
    out = {'tokens': folder / 'tokens.txt'}
    for part in ('encoder', 'decoder', 'joiner'):
        found = sorted(folder.glob(f'{part}*.onnx'), key=lambda p: ('int8' not in p.name, p.name))
        if not found:
            raise ValueError(f'{folder}: no {part}*.onnx (a streaming Zipformer transducer has an encoder, decoder and joiner)')
        out[part] = found[0]
    if not out['tokens'].is_file():
        raise ValueError(f'{folder}: no tokens.txt')
    return out


def tokens_to_words(tokens: list[str], times: list[float], offset: float) -> list[dict]:
    """sherpa's BPE pieces and their start times into words: a piece starting with the word mark (U+2581) or a space
    begins a word. A word ends where the next begins, or 0.3 s after its last piece."""
    words: list[dict] = []
    for piece, t in zip(tokens, times):
        starts = piece.startswith(('▁', ' ')) or not words
        text = piece.lstrip('▁ ')
        if starts:
            if text:
                words.append({'text': text, 's': round(offset + t, 3), 'e': round(offset + t + 0.3, 3)})
        elif text:
            words[-1]['text'] += text
            words[-1]['e'] = round(offset + t + 0.3, 3)
    for a, b in zip(words, words[1:]):
        a['e'] = min(a['e'], b['s'])
    return words


class SherpaRecognizer:
    """sherpa-onnx's streaming Zipformer transducer, fed the take a chunk at a time. Optional: sherpa-onnx is imported only
    here. Words are given when an endpoint closes a stretch of speech (or the take ends), at the audio time it closed."""
    streaming = True

    def __init__(self, model_dir: str | Path, hotwords: str | None = None, threads: int = 2):
        self.files = model_files(model_dir)
        self.hotwords, self.threads = hotwords, threads
        self.name = f'sherpa:{Path(model_dir).name}'

    def _recognizer(self, hotwords_file: str | None):
        import sherpa_onnx  # noqa: PLC0415
        f = self.files
        kwargs = dict(tokens=str(f['tokens']), encoder=str(f['encoder']), decoder=str(f['decoder']), joiner=str(f['joiner']),
                      num_threads=self.threads, sample_rate=RATE, feature_dim=80, enable_endpoint_detection=True,
                      rule1_min_trailing_silence=1.2, rule2_min_trailing_silence=0.6, rule3_min_utterance_length=20)
        if hotwords_file:
            kwargs.update(decoding_method='modified_beam_search', hotwords_file=hotwords_file, hotwords_score=1.5)
        return sherpa_onnx.OnlineRecognizer.from_transducer(**kwargs)

    def words(self, samples, rate: int = RATE, chunk_s: float = CHUNK_S) -> Iterator[dict]:
        import tempfile  # noqa: PLC0415
        import numpy as np  # noqa: PLC0415
        hot = None
        if self.hotwords:
            hot = tempfile.NamedTemporaryFile('w', suffix='.txt', delete=False, encoding='utf-8')
            hot.write('\n'.join(self.hotwords.split()) + '\n')
            hot.close()
        rec = self._recognizer(hot.name if hot else None)
        stream = rec.create_stream()
        x = np.asarray(samples, dtype=np.float32)
        step = max(1, int(round(chunk_s * rate)))
        offset, fed = 0.0, 0

        def flush(at_s: float) -> list[dict]:
            result = rec.get_result_all(stream) if hasattr(rec, 'get_result_all') else None
            toks = list(getattr(result, 'tokens', []) or [])
            times = list(getattr(result, 'timestamps', []) or [])
            return [{**w, 'at_s': round(at_s, 3)} for w in tokens_to_words(toks, times, offset)]

        try:
            for start in range(0, len(x), step):
                stream.accept_waveform(rate, x[start:start + step])
                fed = min(len(x), start + step)
                while rec.is_ready(stream):
                    rec.decode_stream(stream)
                if rec.is_endpoint(stream):
                    now = fed / rate
                    yield from flush(now)
                    rec.reset(stream)
                    offset = now
            stream.accept_waveform(rate, np.zeros(int(0.5 * rate), dtype=np.float32))
            stream.input_finished()
            while rec.is_ready(stream):
                rec.decode_stream(stream)
            yield from flush(len(x) / rate)
        finally:
            if hot:
                Path(hot.name).unlink(missing_ok=True)


def recognizer(kind: str, *, record: dict | None = None, model_dir: str | Path | None = None, whisper: str = 'small',
               hotwords: str | None = None) -> Recognizer:
    """The recogniser named, or for `auto`: sherpa when sherpa-onnx is installed and a model folder is given, else the
    listen pass's faster-whisper."""
    if kind == 'record':
        if record is None:
            raise ValueError('--recognizer record needs the take record')
        return RecordRecognizer(record)
    if kind in ('sherpa', 'auto'):
        try:
            import sherpa_onnx  # noqa: F401, PLC0415
            have = True
        except ImportError:
            have = False
        if have and model_dir:
            return SherpaRecognizer(model_dir, hotwords)
        if kind == 'sherpa':
            raise ValueError('--recognizer sherpa needs sherpa-onnx installed (pip install sherpa-onnx) and --model-dir'
                             if not have else '--recognizer sherpa needs --model-dir, a streaming Zipformer transducer folder')
    return WhisperRecognizer(whisper, hotwords)


# ------------------------------------------------------------------ following him through the script

@dataclass
class Line:
    number: int
    text: str
    size: int
    said: int = 0
    extras: list[str] = field(default_factory=list)
    hesitations: int = 0
    restarts: int = 0
    from_s: float | None = None
    to_s: float | None = None


def _judge(line: Line) -> tuple[str, list[str]]:
    share = line.said / line.size if line.size else 1.0
    why = []
    if share < SKIP_BELOW:
        return 'skipped', [f'{line.said} of {line.size} words said']
    if line.restarts:
        why.append(f'{line.restarts} restart(s)')
    if line.hesitations:
        why.append(f'{line.hesitations} hesitation(s)')
    if line.size and len(line.extras) / line.size > EXTRA_SHARE:
        why.append(f'{len(line.extras)} added word(s): ' + ' '.join(line.extras[:6]))
    if why:
        return 'fumbled', why
    if share < DRIFT_BELOW:
        return 'drifting', [f'{line.said} of {line.size} words said in order; the rest was his own']
    return 'ok', []


class Tracker:
    """Follows a cursor through the script tokens as heard words arrive; calls `on_flag` the moment a line he has left
    went wrong."""

    def __init__(self, tokens: list[dict], on_flag: Callable[[dict], None] | None = None):
        self.tokens = tokens
        texts = line_texts(tokens)
        sizes: dict[int, int] = {}
        for tok in tokens:
            sizes[tok['line']] = sizes.get(tok['line'], 0) + 1
        self.lines = {n: Line(n, texts[n], sizes[n]) for n in sorted(sizes)}
        self.cursor = 0
        self.done: set[int] = set()
        self.flags: list[dict] = []
        self.on_flag = on_flag
        self.last_at = 0.0

    def _current(self) -> Line:
        index = min(self.cursor, len(self.tokens) - 1)
        return self.lines[self.tokens[index]['line']]

    def _close_before(self, line_number: int, at_s: float) -> None:
        for n, line in self.lines.items():
            if n < line_number and n not in self.done:
                self.done.add(n)
                verdict, why = _judge(line)
                if verdict != 'ok':
                    flag = {'line': n, 'verdict': verdict, 'why': why, 'at_s': round(at_s, 3), 'text': line.text}
                    self.flags.append(flag)
                    if self.on_flag:
                        self.on_flag(flag)

    def hear(self, word: dict) -> None:
        self.last_at = max(self.last_at, float(word.get('at_s', word['e'])))
        heard = narration_diff.spoken_tokens([{'w': word['text'], 's': word['s'], 'e': word['e']}])
        bare = re.sub(r'[^a-z]', '', word['text'].lower())
        if bare in lexicon.HESITATIONS:
            line = self._current()
            line.hesitations += 1
            return
        for tok in heard:
            self._step(tok['c'], word)

    def _step(self, c: str, word: dict) -> None:
        if self.cursor >= len(self.tokens):
            self._current().extras.append(c)
            return
        here = self.tokens[self.cursor]['line']
        limit = min(len(self.tokens), self.cursor + LOOKAHEAD)
        found = None
        for j in range(self.cursor, limit):
            if self.tokens[j]['c'] == c:
                if j - self.cursor > STOPWORD_JUMP and c in STOPWORDS:
                    continue
                found = j
                break
        if found is None:
            # Behind the cursor in the same line: he went back over words already said.
            line_start = next(i for i, t in enumerate(self.tokens) if t['line'] == here)
            if any(self.tokens[j]['c'] == c for j in range(line_start, self.cursor)) and c not in STOPWORDS:
                self.lines[here].restarts += 1
                return
            self.lines[here].extras.append(c)
            return
        new_line = self.tokens[found]['line']
        if new_line != here:
            self._close_before(new_line, float(word.get('at_s', word['e'])))
        line = self.lines[new_line]
        line.said += 1
        line.from_s = word['s'] if line.from_s is None else line.from_s
        line.to_s = word['e']
        self.cursor = found + 1

    def finish(self) -> None:
        self._close_before(max(self.lines) + 1, self.last_at)

    def log(self) -> list[dict]:
        out = []
        flagged = {f['line']: f for f in self.flags}
        for n, line in self.lines.items():
            verdict, why = _judge(line)
            row = {'line': n, 'text': line.text, 'words': line.size, 'said': line.said, 'added': line.extras,
                   'hesitations': line.hesitations, 'restarts': line.restarts, 'from_s': line.from_s, 'to_s': line.to_s,
                   'verdict': verdict, 'why': why}
            if n in flagged:
                row['flagged_at_s'] = flagged[n]['at_s']
                if line.to_s is not None:
                    row['latency_s'] = round(flagged[n]['at_s'] - line.to_s, 3)
            out.append(row)
        return out


def follow(tokens: list[dict], words: Iterable[dict], on_flag: Callable[[dict], None] | None = None) -> Tracker:
    tracker = Tracker(tokens, on_flag)
    for word in words:
        tracker.hear(word)
    tracker.finish()
    return tracker


# ------------------------------------------------------------------ the pass bar

def flagged_lines(log: list[dict]) -> set[int]:
    return {row['line'] for row in log if row['verdict'] != 'ok'}


def load_labels(path: str | Path) -> set[int]:
    doc = json.loads(Path(path).read_text(encoding='utf-8-sig'))
    lines = doc.get('lines') if isinstance(doc, dict) else doc
    if not isinstance(lines, list) or not all(isinstance(n, int) for n in lines):
        raise ValueError(f'{path}: labels are a list of line numbers, or {{"lines": [...]}}')
    return set(lines)


def evaluate(flagged: set[int], truth: set[int], duration_s: float, processing_s: float) -> dict:
    """Recall of the lines that truly went wrong, false alarms a minute and the real-time factor, against the pass bar."""
    hits = flagged & truth
    false = flagged - truth
    minutes = max(duration_s, 1e-9) / 60
    recall = (len(hits) / len(truth)) if truth else None
    fa_min = len(false) / minutes
    rtf = processing_s / max(duration_s, 1e-9)
    checks = {
        'recall': recall is None or recall >= PASS_BAR['recall_min'],
        'false_alarms_per_min': fa_min <= PASS_BAR['false_alarms_per_min_max'],
        'rtf': rtf < PASS_BAR['rtf_max'],
    }
    return {'truth': sorted(truth), 'flagged': sorted(flagged), 'missed': sorted(truth - flagged), 'false_alarms': sorted(false),
            'recall': None if recall is None else round(recall, 3), 'false_alarms_per_min': round(fa_min, 3),
            'rtf': round(rtf, 3), 'pass_bar': PASS_BAR, 'checks': checks, 'passes': all(checks.values())}


# ------------------------------------------------------------------ one take

def run(tokens: list[dict], rec: Recognizer, samples=None, *, duration_s: float, rate: int = RATE,
        chunk_s: float = CHUNK_S, on_flag: Callable[[dict], None] | None = None, clock: Callable[[], float] = time.perf_counter) -> dict:
    """Replay the take through the recogniser and follow it; the take log, the flags and the time it took."""
    started = clock()
    tracker = follow(tokens, rec.words(samples, rate, chunk_s), on_flag)
    processing = clock() - started
    return {'recognizer': rec.name, 'streaming': rec.streaming, 'duration_s': round(duration_s, 3),
            'processing_s': round(processing, 3), 'rtf': round(processing / max(duration_s, 1e-9), 3),
            'flags': tracker.flags, 'log': tracker.log()}


def report(result: dict, *, take: str, media_sha256: str, script_file: str, script_sha256: str,
           truth: set[int] | None = None, truth_source: str | None = None) -> dict:
    doc = {'schema': SCHEMA, 'advisory': True, 'take': take, 'media_sha256': media_sha256, 'script': script_file,
           'script_sha256': script_sha256, **result,
           'counts': {v: sum(1 for row in result['log'] if row['verdict'] == v) for v in VERDICTS}}
    if truth is not None:
        doc['evaluation'] = {'truth_source': truth_source,
                             **evaluate(flagged_lines(result['log']), truth, result['duration_s'], result['processing_s'])}
    return doc


def markdown(doc: dict) -> str:
    out = [f"# Coach: take {doc['take']}", '',
           f"Recogniser {doc['recognizer']} ({'streaming' if doc['streaming'] else 'not streaming: latency not measured'}); "
           f"{doc['duration_s']} s of audio in {doc['processing_s']} s (real-time factor {doc['rtf']}). Advisory only: conform "
           'never reads this as a decision.', '',
           '| Line | Verdict | Said | At | Why | Text |', '|---|---|---|---|---|---|']
    for row in doc['log']:
        at = narration_diff.clock(row['from_s']) if row['from_s'] is not None else '·'
        out.append(f"| {row['line']} | {row['verdict']} | {row['said']}/{row['words']} | {at} | {'; '.join(row['why']) or '·'} | "
                   f"{row['text'].replace('|', chr(92) + '|')} |")
    ev = doc.get('evaluation')
    if ev:
        recall = 'n/a (no line truly went wrong)' if ev['recall'] is None else ev['recall']
        out += ['', f"## Against {ev['truth_source']}", '',
                f"Recall {recall} (bar {ev['pass_bar']['recall_min']}), false alarms {ev['false_alarms_per_min']} a minute "
                f"(bar {ev['pass_bar']['false_alarms_per_min_max']}), real-time factor {ev['rtf']} (bar under "
                f"{ev['pass_bar']['rtf_max']}): {'passes' if ev['passes'] else 'does not pass'}.",
                f"Missed lines {ev['missed'] or 'none'}; false alarms on lines {ev['false_alarms'] or 'none'}."]
    return '\n'.join(out) + '\n'


def write(doc: dict, ve_dir: str | Path) -> tuple[Path, Path]:
    ve_dir = Path(ve_dir)
    json_path = write_json(ve_dir / f"coach.{doc['take']}.json", doc)
    md_path = ve_dir / f"coach.{doc['take']}.md"
    md_path.write_text(markdown(doc), encoding='utf-8')
    return Path(json_path), md_path
