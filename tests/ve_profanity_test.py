"""Bleep profanity (Ruling, Krish, 2026-12-01: "bleep profanity"): config/ve/profanity.json, scripts/velib/profanity.py."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

from velib import profanity  # noqa: E402


class ProfanityTest(unittest.TestCase):
    def test_listed_words_and_stems_match_without_case_or_punctuation(self):
        for word in ('fuck', 'Fucking,', 'SHIT!', '"bullshit"', 'motherfuckers', 'wankers'):
            self.assertTrue(profanity.is_profane(word), word)
        for word in ('shift', 'Dickens', 'cocktail', 'assess', 'scrap', 'pass', ''):
            self.assertFalse(profanity.is_profane(word), word)

    def test_on_screen_it_shows_its_first_letter_and_asterisks(self):
        self.assertEqual(profanity.mask('fucking,'), 'f******,')
        self.assertEqual(profanity.mask('Shit!'), 'S***!')
        self.assertEqual(profanity.mask('forwarding'), 'forwarding')

    def test_the_word_is_silenced_and_a_tone_fills_its_span_and_nothing_else_changes(self):
        sr = profanity.SR
        voice = 0.3 * np.ones((sr, 2))
        words = [{'w': 0, 'word': 'this', 'onset_s': 0.1, 'end_s': 0.3}, {'w': 1, 'word': 'shit', 'onset_s': 0.4, 'end_s': 0.6}]
        found = profanity.spans(words)
        self.assertEqual([(round(a, 2), round(b, 2), w) for a, b, w in found], [(0.37, 0.63, 'shit')])
        out = profanity.bleep(voice, found)
        inside = out[int(0.45 * sr):int(0.55 * sr), 0]
        self.assertFalse(np.allclose(inside, 0.3))                       # his voice is gone under the word
        amp = 10 ** (profanity.settings()['tone_dbfs'] / 20)
        self.assertAlmostEqual(float(np.max(np.abs(inside))), amp, places=2)   # the tone, at its level
        self.assertTrue(np.allclose(out[:int(0.36 * sr)], 0.3))           # before it, untouched
        self.assertTrue(np.allclose(out[int(0.64 * sr):], 0.3))           # after it, untouched
        self.assertLess(abs(out[int(0.37 * sr), 0]), 0.01)               # ramps in: no click


if __name__ == '__main__':
    unittest.main()


class CompileMasksTest(unittest.TestCase):
    def test_a_profane_word_never_reaches_the_screen_unmasked(self):
        import copy
        import json
        from velib.compile import compile_cut
        fixture = ROOT / 'fixtures/ve/why-ladder-v5'
        spec = json.loads((fixture / 'spec.json').read_text(encoding='utf-8'))
        spec['brand'].pop('caption_theme', None)
        cut_id, cut = next(iter(spec['cuts'].items()))
        script = ' '.join(b['point'] for b in cut['beats']).split()
        script[3] = 'fucking'
        words = [dict(w=i, text=w, onset_s=i * .36, end_s=(i + 1) * .36) for i, w in enumerate(script)]
        props = compile_cut(copy.deepcopy(spec), cut_id, words, fixture)
        shown = json.dumps(props)
        self.assertNotIn('fucking', shown)
        self.assertIn('f******', shown)
