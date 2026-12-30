"""The News Bill in the cut: its quiet caption and the look a spec asks for (Ruling, Krish, 2026-12-25: "The rest you can
upgrade", approved from rendered pictures). The look is opt-in (config/look.json): a spec that does not name it compiles
to exactly the props it always did, and nothing here may recommend or default to it."""
from __future__ import annotations

import copy
import json
import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from velib import compile as ve_compile, lab, lint as ve_lint  # noqa: E402

FIXTURE = ROOT / 'fixtures/ve/my-test-19s'
THEMES = json.loads((ROOT / 'config/caption-themes.json').read_text(encoding='utf-8'))
STYLE = 'news-bill-quiet'


def fixture():
    spec = json.loads((FIXTURE / 'spec-v5.json').read_text(encoding='utf-8'))
    words = [dict(w, end_s=w['onset_s'] + .2) for w in json.loads((FIXTURE / 'words.frames.json').read_text(encoding='utf-8'))]
    return spec, words


class LookInACutTest(unittest.TestCase):
    def test_a_new_spec_names_its_look_and_a_signed_or_older_one_is_left_alone(self):
        from velib import lint
        cfg = json.loads((ROOT / 'config/look.json').read_text(encoding='utf-8'))
        self.assertEqual(cfg['default'], 'news-bill')
        self.assertRegex(lint.look_named_problems({'publish_day': '2026-12-28'})[0], 'look.named .*"news-bill", the default, or "v5" by name')
        for spec in ({'publish_day': '2026-12-25'}, {}, {'publish_day': '2027-01-04', 'signed': {'by': 'Krish'}},
                     {'publish_day': '2027-01-04', 'style': {'look': 'v5'}}, {'publish_day': '2027-01-04', 'style': {'look': 'news-bill'}}):
            self.assertEqual(lint.look_named_problems(spec), [], spec)

    def test_a_spec_with_no_look_is_v5_and_an_unknown_look_is_refused(self):
        self.assertEqual(ve_compile.spec_look({}), 'v5')
        self.assertEqual(ve_compile.spec_look({'style': {}}), 'v5')
        self.assertEqual(ve_compile.spec_look({'style': {'look': 'news-bill'}}), 'news-bill')
        self.assertEqual(ve_compile.spec_look({'style': {'look': 'legacy'}}), 'v5')
        with self.assertRaisesRegex(ValueError, "style.look: Unknown look 'bold'"):
            ve_compile.spec_look({'style': {'look': 'bold'}})

    def test_a_cut_that_does_not_ask_compiles_as_it_always_did(self):
        spec, words = fixture()
        plain = ve_compile.compile_cut(copy.deepcopy(spec), 'proof-tall', words, FIXTURE)
        self.assertNotIn('look', plain)
        self.assertEqual(plain.get('captionTheme'), 'house-v5')
        named = copy.deepcopy(spec)
        named.setdefault('style', {})['look'] = 'v5'
        self.assertEqual(json.dumps(ve_compile.compile_cut(named, 'proof-tall', words, FIXTURE)), json.dumps(plain))

    def test_a_cut_that_asks_takes_the_look_and_its_quiet_caption_paged_short(self):
        spec, words = fixture()
        spec.setdefault('style', {})['look'] = 'news-bill'
        props = ve_compile.compile_cut(spec, 'proof-tall', words, FIXTURE)
        self.assertEqual(props['look'], 'news-bill')
        self.assertEqual(props['captionTheme'], STYLE)
        self.assertTrue(all(1 <= len(page['words']) <= ve_compile.CAPTION_MAX_WORDS[STYLE] for page in props['captions']))
        # a caption style he picked for the piece still wins over the look's own
        picked = copy.deepcopy(spec)
        picked['style']['captions'] = {'theme': 'outfit-quiet', 'reason': 'his pick for this piece'}
        self.assertEqual(ve_compile.compile_cut(picked, 'proof-tall', words, FIXTURE)['captionTheme'], 'outfit-quiet')

    def test_the_looks_caption_never_reaches_a_cut_that_did_not_ask_for_the_look(self):
        plain, words = fixture()
        for where in ('style', 'brand'):
            spec = copy.deepcopy(plain)
            if where == 'style':
                spec.setdefault('style', {})['captions'] = {'theme': STYLE, 'reason': 'named without the look'}
            else:
                spec['brand']['caption_theme'] = STYLE
            with self.assertRaisesRegex(ValueError, 'set style.look to news-bill, or pick another caption style'):
                ve_compile.compile_cut(copy.deepcopy(spec), 'proof-tall', words, FIXTURE)
            self.assertTrue([p for p in ve_lint.motion_lints(spec) if p.startswith('captions.look ') and 'set style.look' in p], where)
            asked = copy.deepcopy(spec)
            asked.setdefault('style', {})['look'] = 'news-bill'
            self.assertEqual(ve_compile.compile_cut(copy.deepcopy(asked), 'proof-tall', words, FIXTURE)['captionTheme'], STYLE)
            self.assertFalse([p for p in ve_lint.motion_lints(asked) if p.startswith('captions.look ')], where)
        self.assertFalse([p for p in ve_lint.motion_lints(plain) if p.startswith('captions.look ')])

    def test_news_bill_options_follow_the_look_and_preserve_the_transcript(self):
        for theme in ('news-bill-column', 'news-bill-turn', 'news-bill-underline'):
            for via_board in (True, False):
                spec, words = fixture()
                style = spec.setdefault('style', {})
                if via_board:
                    spec['brand']['caption_theme'] = theme
                else:
                    style['captions'] = {'theme': theme, 'reason': 'a test of the two caption routes'}
                with self.assertRaisesRegex(ValueError, 'set style.look to news-bill'):
                    ve_compile.compile_cut(copy.deepcopy(spec), 'proof-tall', words, FIXTURE)
                self.assertTrue(any(p.startswith('captions.look ') for p in ve_lint.motion_lints(spec)))
                style['look'] = 'news-bill'
                props = ve_compile.compile_cut(spec, 'proof-tall', words, FIXTURE)
                self.assertEqual(props['captionTheme'], theme)
                self.assertFalse(any(p.startswith(('captions.look ', 'captions.word_default ')) for p in ve_lint.motion_lints(spec)))
                baseline, _ = fixture()
                baseline.setdefault('style', {})['look'] = 'news-bill'
                self.assertEqual(props['captions'], ve_compile.compile_cut(baseline, 'proof-tall', words, FIXTURE)['captions'])
                self.assertEqual(ve_compile.caption_families(theme), ['epunda'])
                self.assertEqual(THEMES[theme]['look'], 'news-bill')

    def test_the_look_and_one_typeface_are_refused_together(self):
        spec, words = fixture()
        spec.setdefault('style', {}).update({'look': 'news-bill', 'layout': {'mode': 'house', 'one_typeface': True, 'reason': 'test'}})
        with self.assertRaisesRegex(ValueError, 'one_typeface sets every role in one family, Outfit, but style.look news-bill'):
            ve_compile.compile_cut(spec, 'proof-tall', words, FIXTURE)


class QuietCaptionTest(unittest.TestCase):
    def test_it_is_described_for_the_board_last_and_recommended_in_his_own_words(self):
        names = [k for k in THEMES if not k.startswith('_')]
        self.assertEqual(names[-1], STYLE)
        entry = THEMES[STYLE]
        self.assertTrue(entry['name'] and entry['line'] and entry['rules'])
        self.assertIn('put everything live', entry['recommended_why'])
        self.assertEqual(entry['look'], 'news-bill', 'the board offers it only on a piece in this look')
        told = ' '.join([entry['name'], entry['line'], *entry['rules']])
        self.assertNotIn('\u2014', told)
        self.assertIn('Ruling, Krish, 2026-12-25', told)
        self.assertEqual([k for k, v in THEMES.items() if isinstance(v, dict) and 'recommended_why' in v], ['art-directed', STYLE])

    def test_it_is_one_family_the_looks_own_and_one_typeface_refuses_it(self):
        self.assertEqual(ve_compile.caption_families(STYLE), ['epunda'])
        with self.assertRaisesRegex(ValueError, 'news-bill-quiet is set in Epunda Slab'):
            ve_compile.one_typeface(STYLE)
        self.assertTrue(ve_compile.one_typeface('outfit-quiet'))

    def test_it_pages_two_or_three_words_as_the_pictures_do(self):
        self.assertEqual(ve_compile.CAPTION_MAX_WORDS[STYLE], ve_compile.CAPTION_MAX_WORDS['outfit-quiet'])
        self.assertEqual(ve_compile.CAPTION_LONG_PAGE[STYLE], ve_compile.CAPTION_LONG_PAGE['outfit-quiet'])
        self.assertEqual(ve_compile.LOOK_CAPTION, {'v5': 'house-v5', 'news-bill': STYLE})
        said = [{'w': i, 'text': t, 'atFrame': i * 8} for i, t in enumerate(['they', 'were', 'ranked', 'by', 'AI', 'use', 'and', 'they', 'gamed', 'it'])]
        groups = ve_compile._caption_groups(said, '9:16', (), False, ve_compile.CAPTION_MAX_WORDS[STYLE], ve_compile.CAPTION_LONG_PAGE[STYLE])
        self.assertTrue(all(2 <= len(g) <= 4 for g in groups))
        self.assertEqual([r['text'] for g in groups for r in g], [r['text'] for r in said])

    def test_it_needs_no_reading_of_the_wall_behind_it(self):
        tone = json.loads((ROOT / 'config/ve/caption-tone.json').read_text(encoding='utf-8'))
        self.assertNotIn(STYLE, tone['themes'], 'its block is its ground: ink on the series colour, whatever is behind')

    def test_it_is_measured_steady_on_one_word_pages(self):
        measured = json.loads((ROOT / 'config/ve/caption-steady.json').read_text(encoding='utf-8'))['styles'][STYLE]
        self.assertEqual((measured['x_anchor_spread_px'], measured['y_anchor_spread_px'], measured['anchor_moves']), (0, 0, False))

    def test_the_style_lab_can_draw_it_for_his_rating_and_only_asks_for_a_registered_look(self):
        self.assertEqual(lab.check_looks(), [])
        item = next(i for i in lab.config()['looks']['items'] if i['id'] == 'just-him-news-bill')
        self.assertEqual(item['override']['style.look'], 'news-bill')
        self.assertEqual(item['override']['style.captions.theme'], STYLE)
        self.assertEqual(item['sample'], {'layer': 'captions', 'id': STYLE})
        self.assertIsNone(lab._override_problem('style.look', 'news-bill'))
        self.assertIn('cannot be', lab._override_problem('style.look', 'bold'))
        samples = json.loads((ROOT / 'config/ve/style-samples.json').read_text(encoding='utf-8'))
        self.assertEqual(samples['captions'][STYLE], '', 'no sample of his take is shown on the board')
        self.assertIn('just-him-news-bill', samples['waiting']['captions'][STYLE])

    def test_the_text_face_ships_with_its_licence(self):
        fonts = ROOT / 'assets/fonts/makeyourmindup'
        self.assertTrue((fonts / 'EpundaSlab-Variable.ttf').is_file())
        self.assertIn('SIL OPEN FONT LICENSE', (fonts / 'OFL-Epunda-Slab.txt').read_text(encoding='utf-8'))
        source = (ROOT / 'apps/renderer/src/engine/captions/styles/news-bill-quiet.tsx').read_text(encoding='utf-8')
        for banned in ('italic', 'skew', 'uppercase', 'borderRadius', 'boxShadow', 'textShadow', 'gradient', 'blur('):
            self.assertNotIn(banned, source.split('*/', 1)[1] if banned == 'italic' else source.replace('BrandFrame TAKE_HALO', ''), banned)


if __name__ == '__main__':
    unittest.main()
