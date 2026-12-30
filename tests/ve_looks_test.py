"""The looks bank (29 Nov 2026): every look the engine can draw has a sample or says what waits for one, and ve lab looks
renders each from config/ve/lab.json looks on his newest take. Krish, 29 Nov 2026: "I want one that cuts out my
background and puts me over a full-screen canvas, and then I want a few where the captions intersect with my real-world
head and background". Renderer, compile and contract mocked; no media."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from velib import lab  # noqa: E402

SAMPLES = json.loads((ROOT / 'config/ve/style-samples.json').read_text(encoding='utf-8'))
SHIPPED = json.loads((ROOT / 'config/ve/lab.json').read_text(encoding='utf-8'))


def by_id(items: list[dict], look_id: str) -> dict:
    return next(i for i in items if i['id'] == look_id)


def has_sample_or_note(layer: str, key: str) -> bool:
    value = (SAMPLES.get(layer) or {}).get(key)
    if value:
        return value == f"/api/board/sign-offs?file={SAMPLES['drive'][layer][key]}"
    return bool(((SAMPLES.get('waiting') or {}).get(layer) or {}).get(key))


class CatalogueTest(unittest.TestCase):
    def test_every_drawable_staging_and_aspect_has_a_sample_or_a_waiting_note(self):
        ids = lab.staging_ids()
        self.assertIn('canvas@9:16', ids)
        self.assertIn('canvas@16:9', ids)
        self.assertNotIn('anchor@16:9', ids, 'anchor is refused on 16:9 (shot-grammar.json wide_refused)')
        self.assertEqual(set(SAMPLES['staging']), set(ids))
        for key in ids:
            self.assertTrue(has_sample_or_note('staging', key), key)

    def test_every_caption_style_has_a_sample_or_a_waiting_note(self):
        themes = lab.caption_themes()
        # news-bill-quiet, the News Bill look's caption, joined the list last on 25 Dec 2026 (Ruling, Krish, 2026-12-25).
        self.assertEqual(themes[-8:], ['depth-split', 'depth-dek', 'depth-chip', 'outfit-quiet', 'news-bill-column', 'news-bill-turn', 'news-bill-underline', 'news-bill-quiet'])
        for theme in themes:
            if theme == 'house-v5':
                continue   # the house caption, drawn on every cut with no style picked: nothing waits for a sample
            self.assertTrue(has_sample_or_note('captions', theme), theme)

    def test_every_built_finish_has_a_sample_or_a_waiting_note_and_no_blur_or_rim(self):
        self.assertEqual(lab.finish_ids(), ['finish-classy'])
        bank = json.loads((ROOT / 'config/ve/treatments.json').read_text(encoding='utf-8'))
        steps = {s['primitive'] for s in bank['treatments']['finish-classy']['recipe']}
        self.assertTrue(steps.isdisjoint({'gaussian-blur', 'rim-light'}), 'the green fire look he rejected')
        for key in lab.finish_ids():
            self.assertTrue(has_sample_or_note('finish', key), key)

    def test_the_new_recipes_wait_for_his_rating(self):
        for name in ('canvas-type-wall', 'canvas-echo', 'depth-captions-v2'):
            recipe = json.loads((ROOT / 'config/ve/recipes' / f'{name}.json').read_text(encoding='utf-8'))
            self.assertIsNone(recipe['rated'], f'{name}: only his words rate a recipe (ve recipe rate)')
            self.assertTrue(set(recipe['caption_themes']) <= set(lab.caption_themes()), name)
        rows = {r['id']: r for r in lab.catalogue()['recipes']}
        self.assertEqual(rows['depth-captions-v2']['status'], 'unrated')
        self.assertEqual(rows['canvas-type-wall']['staging'], 'canvas')

    def test_the_catalogue_joins_every_staging_caption_style_finish_and_recipe(self):
        doc = lab.catalogue()
        self.assertEqual([r['id'] for r in doc['stagings']], lab.staging_ids())
        self.assertEqual([r['id'] for r in doc['captions']], lab.caption_themes())
        self.assertEqual([r['id'] for r in doc['finishes']], ['finish-classy'])
        self.assertEqual({r['id'] for r in doc['recipes']}, {p.stem for p in (ROOT / 'config/ve/recipes').glob('*.json')})
        retired = {r['id'] for r in doc['captions'] if r['status'] == 'retired'}
        self.assertIn('pop', retired)
        done = subprocess.run([sys.executable, str(ROOT / 'scripts' / 've.py'), 'looks'], capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        for word in ('canvas@9:16', 'depth-chip', 'finish-classy', 'depth-captions-v2'):
            self.assertIn(word, done.stdout)


class FinishTest(unittest.TestCase):
    def test_style_finish_reaches_props_with_only_its_three_flags(self):
        from velib.compile import finish_props
        self.assertIsNone(finish_props({}))
        self.assertIsNone(finish_props({'style': {'finish': {'lift': False}}}))
        self.assertEqual(finish_props({'style': {'finish': {'lift': True, 'vignette': True, 'glow': False}}}),
                         {'lift': True, 'vignette': True})
        for bad in ({'blur': True}, {'lift': 'yes'}, 'classy'):
            with self.assertRaisesRegex(ValueError, 'style.finish takes only'):
                finish_props({'style': {'finish': bad}})


class WindowTest(unittest.TestCase):
    def test_type_behind_him_and_the_impact_pushes_move_with_the_window(self):
        from velib import proof
        page = {'fromFrame': 0, 'toFrame': 400, 'words': [{'text': 'x', 'atFrame': 120}]}
        hit = {'w': 3, 'word': 'x', 'fromFrame': 130, 'peakFrame': 140, 'holdTo': 150, 'toFrame': 160}
        props = {'durationFrames': 400, 'beats': [{'id': 'b', 'fromFrame': 0, 'toFrame': 400}], 'captions': [page],
                 'audio': {'stem': {'src': 'a.wav'}, 'sfx': []},
                 'depth': [{'kind': 'number', 'fromFrame': 90, 'atFrame': 110, 'toFrame': 200},
                           {'kind': 'number', 'fromFrame': 300, 'atFrame': 300, 'toFrame': 350}],
                 'impact': {'pushEase': 'easeOutCubic', 'releaseEase': 'easeInOutCubic', 'joins': [50, 140, 380],
                            'hits': [hit, {**hit, 'fromFrame': 240, 'peakFrame': 250, 'holdTo': 255, 'toFrame': 262}]}}
        out = proof.window_props(props, 100, 250)
        self.assertEqual(out['depth'], [{'kind': 'number', 'fromFrame': 0, 'atFrame': 10, 'toFrame': 100}])
        self.assertEqual([(h['fromFrame'], h['peakFrame'], h['holdTo'], h['toFrame']) for h in out['impact']['hits']], [(30, 40, 50, 60)])
        self.assertEqual(out['impact']['joins'], [40])
        self.assertNotIn('impact', proof.window_props(props, 145, 255), 'a push cut by the window is dropped whole')


class LooksConfigTest(unittest.TestCase):
    def test_the_shipped_looks_hold(self):
        self.assertEqual(lab.check_looks(SHIPPED), [])
        items = SHIPPED['looks']['items']
        ids = [i['id'] for i in items]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertTrue({'band', 'stage', 'anchor', 'tray', 'pillar', 'legacy-split', 'legacy-window', 'canvas-type-wall',
                         'canvas-type-wall-wide', 'canvas-echo-grid', 'depth-split', 'depth-dek', 'depth-chip', 'finish-classy',
                         'matte-compare', 'just-him'} <= set(ids))
        # the final slate (29 Nov 2026): the depth captions and just-him are shown with no devices, on the takes named
        for look in ('depth-split', 'depth-dek', 'depth-chip', 'just-him'):
            self.assertIs(by_id(items, look)['devices'], False, look)
        self.assertEqual(set(by_id(items, 'just-him')['takes']), {'close-1128', 'wide-1129', 'walk-1129'})
        self.assertEqual(by_id(items, 'anchor')['world']['text'], '2')
        words = {t['id']: t.get('ground_word') for t in lab.look_takes(SHIPPED['looks'])}
        self.assertEqual(words, {'close-1128': 'DIFFERENT', 'wide-1129': 'READ', 'walk-1129': None})
        self.assertTrue(all(i['kind'] in lab.LOOK_KINDS for i in items))
        by = {i['id']: i for i in items}
        self.assertEqual(by['matte-compare']['override'], by['canvas-type-wall']['override'])
        self.assertEqual((by['matte-compare']['engine'], by['canvas-type-wall']['engine']), ('mediapipe', 'rvm'))
        self.assertEqual(by['tray']['override']['style.captions.placement'], 'upper')

    def test_the_looks_render_on_a_list_of_takes(self):
        takes = lab.look_takes(SHIPPED['looks'])
        self.assertEqual(takes[0]['id'], 'close-1128')
        self.assertEqual(takes[0]['piece_dir'], 'docs/ve/lab/pieces/looks-2026-11-29/ve')
        for take in takes:
            self.assertTrue(set(lab.TAKE_KEYS) <= set(take), take['id'])
        self.assertNotIn('take', SHIPPED['looks'], 'one take is a list of one, so the wider take is just another entry')
        older = {'take': {'name': 'a.mp4', 'sha256': 'a' * 64}, 'piece_dir': 'p', 'assets_dir': 'a', 'window_frames': {'short': [0, 150]}}
        self.assertEqual(lab.look_takes(older)[0]['id'], 'take')

    def test_the_regression_take_stays_retired_and_its_next_step_stays(self):
        gone = SHIPPED['retired_takes'][0]
        self.assertEqual(SHIPPED['take']['sha256'], gone['sha256'])
        self.assertIn('character.ai or ai music', gone['next'])

    def test_faults_are_named(self):
        bad = json.loads(json.dumps(SHIPPED))
        items = bad['looks']['items']
        items.append(dict(items[0]))
        items.append({**items[0], 'id': 'odd', 'kind': 'whatever'})
        items.append({**items[0], 'id': 'nopath', 'override': {'style.nothing': 1}})
        items.append({**items[0], 'id': 'badtheme', 'override': {'style.captions.theme': 'comic-sans'}})
        items.append({**items[0], 'id': 'badengine', 'engine': 'sam'})
        items.append({**items[0], 'id': 'badcut', 'cut': 'medium'})
        items.append({**items[0], 'id': 'badlayout', 'kind': 'beat_layout', 'override': {'layout': 'TILT'}})
        items.append({**items[0], 'id': 'badsample', 'sample': {'layer': 'staging', 'id': 'anchor@16:9'}})
        bad['looks']['takes'][0]['window_frames']['short'] = [0, 90]
        bad['looks']['takes'].append(dict(bad['looks']['takes'][0]))
        bad['looks']['takes'].append({'id': 'Wide Take', 'name': 'x.mp4'})
        bad['looks']['takes'][0]['ground_word'] = 'A WHOLE SENTENCE OF WORDS'
        items.append({**items[0], 'id': 'badtakes', 'takes': ['medium-take']})
        items.append({**items[0], 'id': 'baddevices', 'devices': True})
        items.append({**items[0], 'id': 'badworld', 'world': {'beat': 'proof', 'text': 'TWENTY'}})
        items.append({**items[0], 'id': 'bandworld', 'override': {'style.layout.mode': 'band'},
                      'world': {'beat': 'proof', 'text': '2', 'at_w': 3}})
        faults = ' | '.join(lab.check_looks(bad))
        for said in ('badtakes: takes is a list of take ids', 'baddevices: devices is false', 'badworld: world is',
                     'bandworld: a world number stands behind him only on anchor or canvas', 'ground_word is one word',
                     'band is listed twice', 'odd: kind', 'style.nothing is not a spec path', 'style.captions.theme cannot be',
                     "engine 'sam'", "cut 'medium'", 'beat_layout override', "badsample: sample", 'window_frames.short',
                     'take close-1128 is listed twice', "'Wide Take' is not a take id"):
            self.assertIn(said, faults)


SPEC = {
    'piece_id': 'looks-test', 'style': {'layout': {'mode': 'band', 'cuts': {'short': 'band'}, 'reason': 'built'}},
    'assets': [{'id': 'take-a', 'kind': 'recording', 'sha256': 'a' * 64}],
    'cuts': {'short': {'aspect': '9:16', 'beats': [
        {'id': 'b1', 'layout': 'F1', 'shot': 'title'},
        {'id': 'b2', 'layout': 'P1', 'shot': 'band'},
        {'id': 'b3', 'layout': 'P1'},
        {'id': 'b4', 'layout': 'F3', 'shot': 'end'}]}},
}


class LookSpecTest(unittest.TestCase):
    def test_a_staging_look_puts_every_body_beat_on_its_shot(self):
        trial = lab.look_spec(SPEC, {'id': 'c', 'cut': 'short', 'kind': 'spec',
                                     'override': {'style.layout.mode': 'canvas', 'style.layout.ground': {'kind': 'type-wall'},
                                                  'style.captions.theme': 'depth-dek'}})
        self.assertEqual(trial['style']['layout'], {'mode': 'canvas', 'ground': {'kind': 'type-wall'}, 'reason': 'built'})
        self.assertEqual(trial['style']['captions'], {'theme': 'depth-dek', 'reason': lab.LOOK_REASON})
        self.assertEqual([b.get('shot') for b in trial['cuts']['short']['beats']], ['title', 'canvas', 'canvas', 'end'])
        self.assertEqual(SPEC['cuts']['short']['beats'][1]['shot'], 'band', 'the lab piece itself is never changed')

    def test_a_beat_layout_look_is_the_legacy_layout_on_the_house_staging(self):
        trial = lab.look_spec(SPEC, {'id': 's', 'cut': 'short', 'kind': 'beat_layout', 'override': {'layout': 'SPLIT'}})
        self.assertEqual(trial['style']['layout']['mode'], 'house')
        beats = trial['cuts']['short']['beats']
        self.assertEqual([b['layout'] for b in beats], ['F1', 'SPLIT', 'SPLIT', 'F3'])
        self.assertEqual([b.get('shot') for b in beats], ['title', None, None, 'end'])

    def test_no_devices_takes_every_device_off_the_cut_and_drops_unused_objects(self):
        spec = json.loads(json.dumps(SPEC))
        spec['objects'] = [{'obj': 'q', 'device': 'query_chip'}, {'obj': 'h', 'device': 'headline'}]
        beats = spec['cuts']['short']['beats']
        beats[1].update(uses=['q'], events=[{'at_w': 0, 'obj': 'q', 'verb': 'enter'}])
        beats[2].update(uses=['h'], events=[{'at_w': 4, 'obj': 'h', 'verb': 'enter'}])
        item = {'id': 'd', 'cut': 'short', 'kind': 'spec', 'devices': False,
                'override': {'style.layout.mode': 'anchor', 'style.captions.theme': 'depth-split'}}
        trial = lab.look_spec(spec, item)
        self.assertTrue(all('uses' not in b and 'events' not in b for b in trial['cuts']['short']['beats']))
        self.assertEqual(trial['objects'], [])
        self.assertEqual(spec['cuts']['short']['beats'][1]['uses'], ['q'], 'the lab piece itself is never changed')
        kept = lab.look_spec(spec, {**item, 'devices': None})
        self.assertEqual([o['obj'] for o in kept['objects']], ['q', 'h'])

    def test_a_world_number_stands_behind_him_on_its_beat_with_its_devices_off(self):
        spec = json.loads(json.dumps(SPEC))
        spec['objects'] = [{'obj': 'q', 'device': 'query_chip'}, {'obj': 'h', 'device': 'headline'}]
        beats = spec['cuts']['short']['beats']
        beats[1].update(uses=['q'], events=[{'at_w': 0, 'obj': 'q', 'verb': 'enter'}])
        beats[2].update(uses=['h'], events=[{'at_w': 4, 'obj': 'h', 'verb': 'enter'}])
        item = {'id': 'a', 'cut': 'short', 'kind': 'spec', 'override': {'style.layout.mode': 'anchor'},
                'world': {'beat': 'b3', 'text': '2', 'at_w': 5}}
        trial = lab.look_spec(spec, item)
        out = trial['cuts']['short']['beats']
        self.assertEqual([b.get('shot') for b in out], ['title', 'anchor', 'number', 'end'])
        self.assertEqual(out[2]['world'], {'text': '2', 'at_w': 5})
        self.assertNotIn('uses', out[2])
        self.assertEqual(out[1]['uses'], ['q'], 'only the number beat loses its devices')
        self.assertEqual([o['obj'] for o in trial['objects']], ['q'])
        with self.assertRaisesRegex(ValueError, "world.beat 'b9'"):
            lab.look_spec(spec, {**item, 'world': {'beat': 'b9', 'text': '2', 'at_w': 5}})

    def test_a_type_wall_with_no_word_takes_the_takes_word_from_his_line(self):
        item = {'id': 'w', 'cut': 'short', 'kind': 'spec',
                'override': {'style.layout.mode': 'canvas', 'style.layout.ground': {'kind': 'type-wall'}}}
        trial = lab.look_spec(SPEC, item, {'id': 'wide', 'ground_word': 'READ'})
        self.assertEqual(trial['style']['layout']['ground'], {'kind': 'type-wall', 'word': 'READ'})
        self.assertNotIn('word', item['override']['style.layout.ground'], 'the item itself is never changed')
        own = lab.look_spec(SPEC, {**item, 'override': {'style.layout.mode': 'canvas',
                                                         'style.layout.ground': {'kind': 'type-wall', 'word': 'ENGINE'}}},
                            {'id': 'wide', 'ground_word': 'READ'})
        self.assertEqual(own['style']['layout']['ground']['word'], 'ENGINE')
        echo = lab.look_spec(SPEC, {**item, 'override': {'style.layout.mode': 'canvas', 'style.layout.ground': {'kind': 'echo-grid'}}},
                             {'id': 'wide', 'ground_word': 'READ'})
        self.assertEqual(echo['style']['layout']['ground'], {'kind': 'echo-grid'})

    def test_tray_has_no_body_shot_and_a_ground_never_outlives_canvas(self):
        spec = json.loads(json.dumps(SPEC))
        spec['style']['layout']['ground'] = {'kind': 'echo-grid'}
        trial = lab.look_spec(spec, {'id': 't', 'cut': 'short', 'kind': 'spec', 'override': {'style.layout.mode': 'tray'}})
        self.assertNotIn('ground', trial['style']['layout'])
        self.assertEqual([b.get('shot') for b in trial['cuts']['short']['beats']], ['title', None, None, 'end'])


class RenderLooksTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix='ve-looks-')
        self.addCleanup(temp.cleanup)
        self.dir = Path(temp.name)
        piece = self.dir / 'piece' / 've'
        piece.mkdir(parents=True)
        (piece / 'spec.json').write_text(json.dumps(SPEC))
        self.cfg = json.loads(json.dumps(SHIPPED))
        looks = self.cfg['looks']
        for item in looks['items']:
            # the slate's take lists and the anchor's number name the shipped takes and beats; these tests use their own
            item.pop('takes', None)
            item.pop('world', None)
        looks['takes'] = [{'id': 'close', 'name': 'newest.mp4', 'sha256': 'a' * 64, 'piece_dir': str(piece),
                           'assets_dir': str(self.dir / 'assets'), 'window_frames': {'short': [30, 180], 'long': [0, 150]}}]
        # A close-up: his face is 0.3 of the take's height, so the take is framed close (velib/keepout.py framing).
        (piece / 'faces.take-a.json').write_text(json.dumps({'boxes': [{'t': 0.0, 'box': [0.3, 0.2, 0.4, 0.3]}]}))
        wide = self.dir / 'wide' / 've'
        wide.mkdir(parents=True)
        (wide / 'spec.json').write_text(json.dumps({**SPEC, 'assets': [{'id': 'take-b', 'kind': 'recording', 'sha256': 'b' * 64}]}))
        (wide / 'faces.take-b.json').write_text(json.dumps({'boxes': [{'t': 0.0, 'box': [0.4, 0.2, 0.2, 0.12]}]}))
        self.wide = {'id': 'wide', 'name': 'wider.mp4', 'sha256': 'b' * 64, 'piece_dir': str(wide),
                     'assets_dir': str(self.dir / 'assets'), 'window_frames': {'short': [0, 150]}}

    @staticmethod
    def props(trial, item, piece, assets, engine):
        page = {'fromFrame': 0, 'toFrame': 300, 'words': [{'text': 'framing', 'atFrame': 40}], 'swipeIndex': None}
        return {'durationFrames': 300, 'fps': 30, 'beats': [{'id': 'b2', 'fromFrame': 0, 'toFrame': 300}], 'objects': [],
                'events': [], 'captions': [page], 'segments': [{'src': 'take.mp4', 'fromFrame': 0, 'durationFrames': 300}],
                'audio': {'stem': {'src': 'audio.wav', 'trimBeforeFrames': 0}, 'sfx': []},
                'layout': {'mode': trial['style']['layout']['mode'],
                           # compile frames a close-up close on the stagings that have a close framing
                           **({'framing': 'close'} if trial['style']['layout']['mode'] in ('canvas', 'stage', 'anchor')
                              and 'wide' not in str(piece) else {})}, 'engineSeen': engine}

    def render(self, only, seen):
        def render_fn(props_path, clip):
            seen.append(json.loads(Path(props_path).read_text()))
            Path(clip).write_bytes(Path(props_path).read_bytes())
        return lab.render_looks(self.cfg, only, render_fn=render_fn, compile_fn=self.props, schema_fn=lambda path: [],
                                out=self.dir / 'looks')

    def test_each_look_is_compiled_whole_cut_to_its_window_and_rendered_once(self):
        seen = []
        manifest = self.render(['band', 'canvas-type-wall', 'matte-compare'], seen)
        self.assertEqual(manifest['schema'], lab.LOOKS_SCHEMA)
        self.assertEqual([r['id'] for r in manifest['looks']], ['band', 'canvas-type-wall', 'matte-compare'])
        self.assertEqual([p['durationFrames'] for p in seen], [150, 150, 150])
        self.assertEqual(seen[0]['captions'][0]['words'][0]['atFrame'], 10, 'the window starts at frame 30')
        self.assertEqual([p['engineSeen'] for p in seen], ['mediapipe', 'rvm', 'mediapipe'])
        self.assertEqual([p['layout']['mode'] for p in seen], ['band', 'canvas', 'canvas'])
        self.assertEqual(manifest['looks'][1]['file'], 'close/canvas-type-wall/canvas-type-wall.mp4')
        self.assertEqual([t['framing'] for t in manifest['takes']], ['close'])
        self.assertEqual(manifest['looks'][1]['framing'], 'close')
        self.assertTrue((self.dir / 'looks' / 'close' / 'canvas-type-wall' / 'spec.json').is_file())
        take_manifest = json.loads((self.dir / 'looks' / 'close' / 'manifest.json').read_text())
        self.assertEqual((take_manifest['take'], take_manifest['take_sha256']), ('close', 'a' * 64))
        self.assertEqual(take_manifest['looks'][1]['file'], 'canvas-type-wall/canvas-type-wall.mp4')

    def test_every_look_renders_on_every_take_and_a_refusal_on_one_take_is_named_for_that_take(self):
        self.cfg['looks']['takes'].append(self.wide)

        def compile_fn(trial, item, piece, assets, engine):
            if item['id'] == 'canvas-type-wall' and 'wide' not in str(piece):
                raise ValueError('body.keep_out beat b2: his body fills 38% of the canvas region')
            return self.props(trial, item, piece, assets, engine)
        made = []
        manifest = lab.render_looks(self.cfg, ['band', 'canvas-type-wall', 'pillar'], compile_fn=compile_fn,
                                    render_fn=lambda p, c: (made.append(str(c)), Path(c).write_bytes(b'clip')),
                                    schema_fn=lambda p: [], out=self.dir / 'looks')
        self.assertEqual([(r['take'], r['id']) for r in manifest['looks']],
                         [('close', 'band'), ('wide', 'band'), ('wide', 'canvas-type-wall')])
        self.assertEqual([(r['take'], r['id']) for r in manifest['refused']],
                         [('close', 'pillar'), ('close', 'canvas-type-wall'), ('wide', 'pillar')])
        self.assertIn('has no long cut', manifest['refused'][0]['reason'])
        self.assertIn('body.keep_out', manifest['refused'][1]['reason'])
        self.assertIn('no window for the long cut', manifest['refused'][2]['reason'])
        self.assertEqual([(t['id'], t['framing'], t['looks'], t['refused']) for t in manifest['takes']],
                         [('close', 'close', 1, 2), ('wide', 'wide', 2, 1)])
        labels = [look['label'] for look in lab.shown_looks(manifest)]
        self.assertEqual(labels[1], '2. Band (9:16), wide (wide framing)')
        self.assertIn('Take wide: wide framing, 1 look(s) refused', lab.take_card(manifest, 'wide'))
        only_wide = lab.render_looks(self.cfg, ['band'], takes=['wide'], compile_fn=compile_fn, render_fn=lambda p, c: Path(c).write_bytes(b'x'),
                                     schema_fn=lambda p: [], out=self.dir / 'w')
        self.assertEqual([t['id'] for t in only_wide['takes']], ['wide'])
        self.cfg['looks']['items'] = [{**i, 'takes': ['wide']} if i['id'] == 'band' else i for i in self.cfg['looks']['items']]
        slate = lab.render_looks(self.cfg, ['band', 'canvas-type-wall'], compile_fn=compile_fn,
                                 render_fn=lambda p, c: Path(c).write_bytes(b'x'), schema_fn=lambda p: [], out=self.dir / 's')
        self.assertEqual([(r['take'], r['id']) for r in slate['looks']], [('wide', 'band'), ('wide', 'canvas-type-wall')],
                         'a look whose takes leave a take out is not tried on it, and is not counted as refused there')
        self.assertEqual([(r['take'], r['id']) for r in slate['refused']], [('close', 'canvas-type-wall')])
        with self.assertRaisesRegex(ValueError, 'no take medium'):
            lab.render_looks(self.cfg, ['band'], takes=['medium'], compile_fn=compile_fn, render_fn=None,
                             schema_fn=lambda p: [], out=self.dir / 'm')

    def test_the_reel_puts_a_card_before_each_take_and_each_look(self):
        self.cfg['looks']['takes'].append(self.wide)
        manifest = lab.render_looks(self.cfg, ['band', 'stage'], compile_fn=self.props, schema_fn=lambda p: [],
                                    render_fn=lambda p, c: Path(c).write_bytes(b'clip'), out=self.dir / 'looks')
        seen = {}

        def fake_run(command, **_kwargs):
            seen['command'] = command
            return subprocess.CompletedProcess(command, 0)
        cards = []
        original_title, original_run = lab._title, lab.subprocess.run
        lab._title = lambda text, path: (cards.append(text), path)[1]
        lab.subprocess.run = fake_run
        try:
            lab.reel(self.dir / 'looks')
        finally:
            lab._title, lab.subprocess.run = original_title, original_run
        self.assertEqual(cards, ['Take close: close framing', '1. Band (9:16), close (wide framing)',
                                 '2. Stage (9:16), close (close framing)', 'Take wide: wide framing',
                                 '3. Band (9:16), wide (wide framing)', '4. Stage (9:16), wide (wide framing)'])
        graph = seen['command'][seen['command'].index('-filter_complex') + 1]
        self.assertIn('concat=n=10:v=1:a=1', graph)
        self.assertEqual(len(manifest['looks']), 4)

    def test_a_refused_look_is_named_and_the_others_still_render(self):
        stale = self.dir / 'looks' / 'close' / 'anchor' / 'anchor.mp4'
        stale.parent.mkdir(parents=True)
        stale.write_bytes(b'an earlier run')

        def compile_fn(trial, item, piece, assets, engine):
            if item['id'] == 'anchor':
                raise ValueError('body.keep_out beat b2: his body fills 58% of the space above his head')
            return self.props(trial, item, piece, assets, engine)
        seen = []

        def render_fn(props_path, clip):
            seen.append(Path(props_path).parent.name)
            Path(clip).write_bytes(b'clip')
        manifest = lab.render_looks(self.cfg, ['band', 'anchor', 'stage'], render_fn=render_fn, compile_fn=compile_fn,
                                    schema_fn=lambda path: [], out=self.dir / 'looks')
        self.assertEqual([r['id'] for r in manifest['looks']], ['band', 'stage'])
        self.assertEqual(seen, ['band', 'stage'])
        self.assertEqual([r['id'] for r in manifest['refused']], ['anchor'])
        self.assertIn('body.keep_out', manifest['refused'][0]['reason'])
        self.assertFalse(stale.exists(), 'no clip of an earlier run stands in for a refused look')
        self.assertEqual([look['id'] for look in lab.shown_looks(manifest)], ['band', 'stage'])

    def test_no_take_pinned_or_a_contract_fault_renders_nothing(self):
        cfg = json.loads(json.dumps(self.cfg))
        cfg['looks']['takes'] = []
        with self.assertRaisesRegex(ValueError, 'no take pinned'):
            lab.render_looks(cfg, ['band'], render_fn=None, compile_fn=self.props, schema_fn=lambda p: [], out=self.dir / 'x')
        with self.assertRaisesRegex(ValueError, 'fails the contract'):
            lab.render_looks(self.cfg, ['band'], render_fn=lambda p, c: None, compile_fn=self.props,
                             schema_fn=lambda p: ['style.layout: bad'], out=self.dir / 'y')
        with self.assertRaisesRegex(ValueError, 'no look nope'):
            self.render(['nope'], [])
        cfg['looks']['takes'] = [{**self.cfg['looks']['takes'][0], 'name': 'other.mp4', 'sha256': 'b' * 64}]
        with self.assertRaisesRegex(ValueError, 'not cut from the pinned take'):
            lab.render_looks(cfg, ['band'], render_fn=lambda p, c: None, compile_fn=self.props, schema_fn=lambda p: [],
                             out=self.dir / 'z')

    def test_a_staging_or_finish_sample_is_recorded_only_from_its_looks_render(self):
        self.render(['band', 'finish-classy', 'depth-split'], [])
        samples = self.dir / 'style-samples.json'
        samples.write_text(json.dumps({'staging': {'band@9:16': ''}, 'finish': {'finish-classy': ''}, 'drive': {},
                                       'waiting': {'staging': {'band@9:16': 'w'}, 'finish': {'finish-classy': 'w'}}}))
        drive_id = '1' + 'B' * 30
        clip = self.dir / 'looks' / 'close' / 'band' / 'band.mp4'
        with self.assertRaisesRegex(ValueError, 'not a ve lab looks render'):
            lab.record_sample('staging', 'stage@9:16', drive_id, clip, path=samples)
        with self.assertRaisesRegex(ValueError, 'with --clip'):
            lab.record_sample('staging', 'band@9:16', drive_id, path=samples)
        with self.assertRaisesRegex(ValueError, 'never an example on the board'):
            lab.record_sample('captions', 'depth-split', drive_id, self.dir / 'looks' / 'close' / 'depth-split' / 'depth-split.mp4', path=samples)
        doc = lab.record_sample('staging', 'band@9:16', drive_id, clip, path=samples)
        self.assertEqual(doc['staging']['band@9:16'], f'/api/board/sign-offs?file={drive_id}')
        self.assertEqual(doc['drive']['staging']['band@9:16'], drive_id)
        self.assertNotIn('band@9:16', doc['waiting']['staging'])
        lab.record_sample('finish', 'finish-classy', drive_id, self.dir / 'looks' / 'close' / 'finish-classy' / 'finish-classy.mp4', path=samples)
        clip.write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError, 'not a ve lab looks render'):
            lab.record_sample('staging', 'band@9:16', drive_id, clip, path=samples)

    def test_a_looks_folder_is_never_refused_for_the_retired_regression_take(self):
        manifest = self.render(['band'], [])
        lab.refuse_retired(self.cfg, manifest)   # the regression take is retired; the looks take is not
        cfg = json.loads(json.dumps(self.cfg))
        cfg['retired_takes'].append({'name': 'newest.mp4', 'sha256': 'a' * 64, 'on': '2026-12-01', 'words': 'gone'})
        with self.assertRaisesRegex(ValueError, 'retired'):
            lab.refuse_retired(cfg, manifest)
        with self.assertRaisesRegex(ValueError, 'retired'):
            self.render_with(cfg)

    def render_with(self, cfg):
        return lab.render_looks(cfg, ['band'], render_fn=lambda p, c: None, compile_fn=self.props, schema_fn=lambda p: [],
                                out=self.dir / 'gone')


if __name__ == '__main__':
    unittest.main(verbosity=1)
