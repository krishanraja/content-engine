"""Bleep profanity (Ruling, Krish, 2026-12-01: "bleep profanity"; config/ve/profanity.json).

- is_profane(word): the word, without case or punctuation, is a listed word or starts with a listed stem.
- mask(text): first letter and asterisks ("f***"), the punctuation around it kept; any other text unchanged.
- spans(words): (start_s, end_s, word) of every profane word on the words' own clock, padded by pad_s.
- bleep(samples, spans): the samples silenced inside each span and a tone laid in its place, with short ramps so the
  cut never clicks. Pure, so tests measure it without a file; ve premix applies it to the dialogue before the mix."""
from __future__ import annotations

import re

import numpy as np

from .common import CONFIG, load_json

SR = 48000
_CORE = re.compile(r"^([^A-Za-z]*)([A-Za-z']+)([^A-Za-z]*)$")


def settings() -> dict:
    return load_json(CONFIG / 'profanity.json')


def _core(word: str) -> str:
    return re.sub(r"[^a-z]", '', str(word).lower())


def is_profane(word: str, cfg: dict | None = None) -> bool:
    cfg = cfg or settings()
    core = _core(word)
    return bool(core) and (core in cfg['words'] or any(core.startswith(stem) for stem in cfg['stems']))


def mask(text: str, cfg: dict | None = None) -> str:
    if not is_profane(text, cfg):
        return text
    found = _CORE.match(str(text))
    if not found:
        return text
    lead, body, tail = found.groups()
    return f'{lead}{body[0]}{"*" * (len(body) - 1)}{tail}'


def spans(words: list[dict], cfg: dict | None = None) -> list[tuple[float, float, str]]:
    cfg = cfg or settings()
    pad = float(cfg['pad_s'])
    out = []
    for word in words:
        text = word.get('word', word.get('text', ''))
        if isinstance(text, str) and is_profane(text, cfg):
            out.append((max(0.0, float(word['onset_s']) - pad), float(word['end_s']) + pad, text))
    return out


def bleep(samples: np.ndarray, found: list[tuple[float, float, str]], cfg: dict | None = None, sr: int = SR) -> np.ndarray:
    """(n,) or (n, channels) float samples with each span silenced and the tone laid in its place."""
    cfg = cfg or settings()
    out = np.array(samples, dtype=np.float64, copy=True)
    amp = 10 ** (float(cfg['tone_dbfs']) / 20)
    ramp = max(1, int(float(cfg['ramp_s']) * sr))
    for start_s, end_s, _word in found:
        a, b = max(0, int(start_s * sr)), min(len(out), int(round(end_s * sr)))
        if b <= a:
            continue
        n = b - a
        env = np.ones(n)
        k = min(ramp, n // 2)
        if k:
            env[:k] = np.linspace(0, 1, k)
            env[-k:] = np.linspace(1, 0, k)
        tone = amp * np.sin(2 * np.pi * float(cfg['tone_hz']) * np.arange(n) / sr) * env
        out[a:b] = (tone[:, None] if out.ndim == 2 else tone)
    return out
