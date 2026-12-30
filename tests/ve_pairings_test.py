"""The local picker only selects styling. Evidence and approval stay with the piece."""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from velib import pairings  # noqa: E402
from velib.common import load_json, run, write_json  # noqa: E402


def example():
    """One sourced stat and its existing cues, taken from the engine fixture."""
    spec = load_json(ROOT / 'fixtures/ve/my-test-19s/spec-v5.json')
    spec.update(publish_day='2026-12-30', style={'look': 'news-bill'})
    spec['audio']['master'] = 'take'
    spec['objects'] = [dict(next(o for o in spec['objects'] if o['obj'] == 'runs'), params={})]
    for cut in spec['cuts'].values():
        cut['take'] = 'presenter.mp4'
        beat = cut['beats'][-1]
        beat.update(shot='band', uses=['runs'], events=[e for e in beat['events'] if e['obj'] == 'runs'])
        beat['span']['from_w'] = beat['events'][0]['at_w']
        cut['beats'] = [beat]
    return spec


class PairingsTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.spec = example()
        self.source = write_json(self.folder / 'spec.json', self.spec)
        self.out = self.folder / 'draft.json'
        self.id = 'show-the-number'

    def assert_presenter_band(self, spec):
        fixture = ROOT / 'fixtures/ve/my-test-19s'
        words = [dict(w, end_s=w['onset_s'] + 0.2) for w in load_json(fixture / 'words.frames.json')]
        for cut_id in spec['cuts']:
            props = pairings.renderer.compile_cut(spec, cut_id, words, fixture, matte=None)
            self.assertEqual((props['layout']['mode'], props['captionPlacement']), ('band', 'seam'))
            self.assertEqual(Path(props['segments'][0]['src']).name, 'presenter.mp4')

    def test_band_needs_a_presenter_even_on_excerpts(self):
        self.spec['audio']['master'] = 'vo'
        for name in ('show-the-number', 'the-drop', 'in-writing'):
            item, self.spec['style'] = pairings.choice(name, {'9:16', '16:9'})
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, 'audio.master take'):
                pairings.check(self.spec, item, self.folder)
        self.spec['audio']['master'] = 'take'
        item, self.spec['style'] = pairings.choice(self.id, {'9:16', '16:9'})
        self.spec['cuts']['proof-wide']['beats'][0]['face'] = 'off'
        with self.assertRaisesRegex(ValueError, 'visible band'):
            pairings.check(self.spec, item, self.folder)

    def test_real_cli_applies_both_shapes_preserving_every_source_field_outside_style(self):
        result = run([sys.executable, 'scripts/ve.py', 'lab', 'pair', self.id,
                      '--spec', str(self.source), '--out', str(self.out)])
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('Recipe undecided', result.stdout)
        self.assertEqual(self.spec, load_json(self.source))
        draft = load_json(self.out)
        self.assert_presenter_band(draft)
        self.assertEqual({**draft, 'style': self.spec['style']}, self.spec)
        self.assertEqual(draft['style']['motion']['module'], 'measure-line')
        self.assertNotIn('experiment', draft['style'])
        with self.assertRaisesRegex(ValueError, 'never replaced'):
            pairings.write_draft(self.id, self.source, self.out)
        self.assertEqual(load_json(self.out), draft)

    def test_export_chooses_only_a_registered_matching_style(self):
        for item in load_json(ROOT / 'config/ve/pairings.json')['pairings']:
            for aspect in item['layouts']:
                _, style = pairings.choice(item['id'], {aspect})
                record = dict(schema='ve-pairing/1', id=item['id'], aspect=aspect, style=style, reference=item['refs'])
                target = str(write_json(self.folder / 'export.json', record))
                self.assertEqual(pairings.choice(target, {aspect}), (item, style))
        with self.assertRaisesRegex(ValueError, 'aspect'):
            pairings.choice(target, {'9:16', '16:9'})
        for key, value in [('schema', 'other'), ('signed', True), ('id', 'unregistered'), ('style', {**style, 'experiment': True})]:
            write_json(target, {**record, key: value})
            with self.subTest(field=key), self.assertRaises(ValueError):
                pairings.choice(target, {aspect})

    def test_export_metadata_never_reaches_the_piece(self):
        del self.spec['cuts']['proof-wide']
        self.spec['style']['experiment'] = {'name': 'qa', 'reason': 'a draft for review'}
        write_json(self.source, self.spec)
        _, style = pairings.choice(self.id, {'9:16'})
        target = write_json(self.folder / 'preset.json', {
            'schema': 've-pairing/1', 'id': self.id, 'aspect': '9:16', 'style': style,
            'reference': {'signed': True, 'datasets': [{'id': 'sample'}]},
        })
        pairings.write_draft(str(target), self.source, self.out)
        self.assertEqual(load_json(self.out), {**self.spec, 'style': {**self.spec['style'], **style}})

    def test_no_signed_frozen_legacy_or_conflicting_source(self):
        for change in [{'signed': {'by': 'Krish'}}, {'approvals': [{}]}, {'locked': True},
                       {'publish_day': '2026-12-27'}, {'style': {}}, {'style': {'look': 'v5'}},
                       {'style': {'look': 'news-bill', 'layout': {'one_typeface': True}}},
                       {'style': {'look': 'news-bill', 'layout': {'cuts': {'proof-wide': 'pillar'}}}}]:
            write_json(self.source, {**self.spec, **change})
            with self.subTest(change=change), self.assertRaises(ValueError):
                pairings.write_draft(self.id, self.source, self.out)
            self.assertFalse(self.out.exists())
        write_json(self.source, self.spec)
        write_json(self.folder / 've/engine.json', {})
        with self.assertRaisesRegex(ValueError, 'locked'):
            pairings.write_draft(self.id, self.source, self.out)
        self.assertFalse(self.out.exists())

    def test_style_checks_even_for_an_excerpt_or_an_experiment(self):
        item, style = pairings.choice(self.id, {'9:16', '16:9'})
        self.spec['style'] = {**style, 'experiment': {'name': 'review'}}
        pairings.check(self.spec, item, self.folder)
        self.spec['style']['recipe'] = 'just-him-clean'
        with self.assertRaisesRegex(ValueError, 'recipe'):
            pairings.check(self.spec, item, self.folder)
        del self.spec['style']['recipe']
        beat = self.spec['cuts']['proof-wide']['beats'][0]
        beat['shot'] = 'stage'
        with self.assertRaisesRegex(ValueError, 'grammar.staging'):
            pairings.check(self.spec, item, self.folder)
        beat['shot'] = 'band'
        beat['events'].pop()
        with self.assertRaisesRegex(ValueError, 'count_to'):
            pairings.check(self.spec, item, self.folder)

    def test_drop_requires_two_real_decreasing_values_on_the_same_object(self):
        item, style = pairings.choice('the-drop', {'9:16', '16:9'})
        self.spec['style'] = style
        data = self.spec['datasets'][-1]
        data.update(denominator=None, rows=[dict(label='old', value=30), dict(label='new', value=10)])
        for cut in self.spec['cuts'].values():
            cues = cut['beats'][0]['events']
            cues[1]['to_state'] = 'old'
            cues.append(dict(cues[1], at_w=51, to_state='new'))
        write_json(self.source, self.spec)
        pairings.write_draft('the-drop', self.source, self.out)
        draft = load_json(self.out)
        self.assert_presenter_band(draft)
        self.assertTrue(draft['objects'][0]['params'].pop('ghost'))
        self.assertEqual(draft, self.spec)
        self.assertEqual(load_json(self.source), self.spec)
        data['rows'][1]['value'] = 40
        with self.assertRaisesRegex(ValueError, 'decreasing'):
            pairings.check(self.spec, item, self.folder)
        data['rows'][1]['value'] = 10
        self.spec['cuts']['proof-wide']['beats'][0]['events'][2]['to_state'] = 'missing'
        with self.assertRaisesRegex(ValueError, 'row label'):
            pairings.check(self.spec, item, self.folder)

    def test_quote_needs_a_real_label(self):
        item, style = pairings.choice('in-writing', {'9:16', '16:9'})
        self.spec['style'] = style
        for cut in self.spec['cuts'].values():
            cut['beats'][0]['point'] = 'The contract limits use to this project.'
            cut['beats'][0]['events'].pop()
        obj = self.spec['objects'][0]
        obj.update(device='quote_card', params=dict(quote='Two uses.', label='Licence', at=dict(x=0, y=0, w=400)))
        pairings.check(self.spec, item, self.folder)
        self.assert_presenter_band(self.spec)
        obj['params']['label'] = ' '
        with self.assertRaisesRegex(ValueError, 'source label'):
            pairings.check(self.spec, item, self.folder)

    def test_speech_options_are_tall_and_keep_devices_out(self):
        with self.assertRaisesRegex(ValueError, 'aspects'):
            pairings.choice('key-word', {'16:9'})
        del self.spec['cuts']['proof-wide']
        beat = self.spec['cuts']['proof-tall']['beats'][0]
        beat.update(uses=[], events=[], shot='anchor', layout='P1', point='The price is in the small print.')
        self.spec['cuts']['proof-tall']['captions']['emphasis'] = [49]
        for name in ('key-word', 'the-reversal', 'straight-talk'):
            item, self.spec['style'] = pairings.choice(name, {'9:16'})
            pairings.check(self.spec, item, self.folder)
        self.spec['cuts']['proof-tall']['captions']['emphasis'] = []
        with self.assertRaisesRegex(ValueError, 'story.hook_event'):
            pairings.check(self.spec, item, self.folder)
        beat['uses'] = ['runs']
        with self.assertRaisesRegex(ValueError, 'speech-only'):
            pairings.check(self.spec, item, self.folder)
        item, self.spec['style'] = pairings.choice('the-reversal', {'9:16'})
        self.spec['objects'][0]['device'] = 'video_wall'
        with self.assertRaisesRegex(ValueError, 'harmony.one_loud_thing'):
            pairings.check(self.spec, item, self.folder)


if __name__ == '__main__':
    unittest.main()
