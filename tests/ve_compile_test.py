"""Compile the real 19-second proof and validate both sides of the handoff.

Run from the repository root: python tests/ve_compile_test.py
Node validation uses installed tools only; it must never download packages.
"""
from __future__ import annotations

import copy
import io
import hashlib
from argparse import Namespace
from contextlib import redirect_stderr, redirect_stdout
import json
import re
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from velib.common import load_json, run
from velib.compile import compile_cut, source, caption_line_count, _caption_groups, _text_width, ENDING_FRAMES, ENDING_FRAMES_BY_ASPECT, sting_problems, hook_end
from velib import compile as ve_compile
from velib.render import render, check_asset_hashes
import ve

intro = ve_compile._intro()  # scripts/quick-edit/intro.py, the sting's one reader

FIXTURE = ROOT / 'fixtures/ve/my-test-19s'

# In-process transpilation avoids tsx/esbuild child processes denied by the
# Windows sandbox. Use installed TypeScript only, with no package downloads.
NODE_TYPESCRIPT = r"""
const fs = require('node:fs');
const ts = require('typescript');
const Module = require('node:module');
const resolve = Module._resolveFilename;
Module._resolveFilename = function(id, parent, ...rest) {
  try { return resolve.call(this, id, parent, ...rest); }
  catch (error) {
    if (id.startsWith('.') && id.endsWith('.js'))
      return resolve.call(this, id.slice(0, -3) + '.ts', parent, ...rest);
    throw error;
  }
};
for (const ext of ['.ts', '.tsx']) require.extensions[ext] = (module, filename) => {
  const output = ts.transpileModule(fs.readFileSync(filename, 'utf8'), {
    compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022,
      jsx: ts.JsxEmit.ReactJSX, esModuleInterop: true }
  });
  module._compile(output.outputText, filename);
};
// Caption layout is pure; CSS is not part of this Node-only measurement test.
require.extensions['.css'] = () => {};
"""


def timed_words():
    # Fixture has onsets only. Explicit synthetic test ends are not an ingest
    # result; production must reject the unmodified fixture word rows.
    return [dict(word, end_s=word['onset_s'] + 0.2)
            for word in load_json(FIXTURE / 'words.frames.json')]


class CompileTest(unittest.TestCase):
    def test_undrawn_verb_refused(self):
        spec = load_json(FIXTURE / 'spec-v5.json')
        beat = spec['cuts']['proof-tall']['beats'][0]
        event = beat['events'][0]
        obj = next(obj for obj in spec['objects'] if obj['obj'] == event['obj'])
        obj['device'] = 'query_chip'
        event['verb'] = 'carry'
        with self.assertRaises(ValueError) as caught:
            compile_cut(spec, 'proof-tall', timed_words(), FIXTURE)
        for name in (f'{beat["id"]}-0', obj['obj'], 'query_chip', 'carry'):
            self.assertIn(name, str(caught.exception))

    def test_undeclared_device_refused(self):
        spec = load_json(FIXTURE / 'spec-v5.json')
        event = spec['cuts']['proof-tall']['beats'][0]['events'][0]
        obj = next(obj for obj in spec['objects'] if obj['obj'] == event['obj'])
        obj['device'] = 'undeclared_device'
        with self.assertRaisesRegex(ValueError, 'undeclared_device.*missing from devices.json'):
            compile_cut(spec, 'proof-tall', timed_words(), FIXTURE)

    def test_fixture(self):
        spec = load_json(FIXTURE / 'spec-v5.json')
        words = timed_words()
        source = load_json(FIXTURE / 'script.words.json')['words']
        self.assertEqual(len(words), len(source))
        for word, original in zip(words, source):
            self.assertEqual(word['w'], original['w'])
            self.assertAlmostEqual(word['onset_s'], original['source_onset_s'] - 225.80)
            self.assertEqual(word['frame'], round(word['onset_s'] * 30))
        for cut_id, cut in spec['cuts'].items():
            props = compile_cut(spec, cut_id, words, FIXTURE)
            frames = {word['w']: round(word['onset_s'] * 30) for word in words}
            expected_events = [event for beat in cut['beats'] for event in beat['events']]
            self.assertEqual(len(props['events']), len(expected_events))
            for event, original in zip(props['events'], expected_events):
                self.assertEqual(event['atFrame'], frames[original['at_w']])
                self.assertEqual(event['obj'], original['obj'])
                self.assertEqual(event['toState'], original['to_state'])
            for index, beat in enumerate(props['beats']):
                self.assertEqual(beat['fromFrame'], frames[cut['beats'][index]['span']['from_w']])
                self.assertEqual(beat['sectionBeat'], index == 0)
            for left, right in zip(props['beats'], props['beats'][1:]):
                self.assertEqual(left['toFrame'], right['fromFrame'])
            self.assertEqual(props['beats'][-1]['toFrame'], round(words[-1]['end_s'] * 30) + 12)
            self.assertEqual(props['durationFrames'], props['beats'][-1]['toFrame'])
            by_beat = {beat['id']: beat for beat in props['beats']}
            for obj, original in zip(props['objects'], spec['objects']):
                self.assertEqual(obj['fromFrame'], by_beat[original['persist']['from_beat']]['fromFrame'])
                self.assertEqual(obj['toFrame'], by_beat[original['persist']['to_beat']]['toFrame'])
            caption_words = []
            swiped = []
            for page in props['captions']:
                n = len(page['words'])
                self.assertTrue(2 <= n <= 5 or (n == 6 and re.search(r'[.!?]["\')]*$', page['words'][-1]['text'])), page)
                caption_words.extend(page['words'])
                if page['swipeIndex'] is not None:
                    swiped.append(page['words'][page['swipeIndex']]['atFrame'])
            self.assertEqual([word['text'] for word in caption_words], [word['word'] for word in words])
            self.assertEqual(swiped, [frames[index] for index in cut['captions']['emphasis']])
            self.assertEqual(compile_cut(spec, cut_id, words, FIXTURE), props)
            house = next(theme for theme in load_json(ROOT / 'config/studio.json')['brand_themes']
                         if theme['theme_id'] == spec['theme'])['publication']
            self.assertEqual(props['tokens']['mint'], house['house_style']['tokens']['mint'])
            self.assertEqual(props['tokens']['channel'], house['channel_colors'][spec['brand']['series'].replace('.', '_')])

    def test_schemas(self):
        spec = load_json(FIXTURE / 'spec-v5.json')
        words = timed_words()
        code = (NODE_TYPESCRIPT +
                "const { ProductionSpecV2Schema } = require('./packages/contracts/src/production-spec.ts'); "
                "ProductionSpecV2Schema.parse(JSON.parse(fs.readFileSync(0, 'utf8')))")
        result = run(['node', '-e', code], input=json.dumps(spec))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        for cut_id in spec['cuts']:
            props = compile_cut(spec, cut_id, words, FIXTURE)
            # Pipe JSON instead of creating props under docs/plans during tests.
            code = (NODE_TYPESCRIPT +
                    "const { EngineRenderPropsSchema } = require('./apps/renderer/src/engine/props.ts'); "
                    "EngineRenderPropsSchema.parse(JSON.parse(fs.readFileSync(0, 'utf8')))")
            result = run(['node', '-e', code], input=json.dumps(props),
                         env={**os.environ, 'npm_config_offline': 'true'})
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_word_validation(self):
        spec = load_json(FIXTURE / 'spec-v5.json')
        words = timed_words()
        for invalid in ([], words[:-1], [dict(words[0], onset_s=-1), *words[1:]],
                        [dict(words[0], onset_s=float('nan')), *words[1:]],
                        [words[1], words[0], *words[2:]]):
            with self.assertRaises(ValueError):
                compile_cut(spec, 'proof-tall', invalid, FIXTURE)

    def test_lint_refuses_before_read_or_write(self):
        for command in (ve.cmd_compile, ve.cmd_render):
            with self.subTest(command=command.__name__), \
                    patch('velib.lint.lint', return_value=(None, ['first finding', 'second finding'])) as lint, \
                    patch('ve.load_json') as read, patch('ve.write_json') as write, \
                    patch('velib.render.render') as draw, redirect_stdout(io.StringIO()) as output:
                self.assertEqual(command(Namespace(spec='invalid.json')), 1)
                lint.assert_called_once_with(Path('invalid.json'))
                read.assert_not_called()
                write.assert_not_called()
                draw.assert_not_called()
                self.assertEqual(output.getvalue().splitlines(), ['first finding', 'second finding'])

    def test_unused_object_ignored(self):
        spec = load_json(FIXTURE / 'spec-v5.json')
        spec['objects'].append({'obj': 'unused', 'persist': {'from_beat': 'absent', 'to_beat': 'absent'}})
        props = compile_cut(spec, 'proof-tall', timed_words(), FIXTURE)
        self.assertNotIn('unused', [obj['obj'] for obj in props['objects']])
        spec['cuts']['proof-tall']['beats'][0]['uses'].append('unused')
        with self.assertRaisesRegex(ValueError, 'persist beat missing'):
            compile_cut(spec, 'proof-tall', timed_words(), FIXTURE)

    def test_end_s_required_for_every_word(self):
        spec = load_json(FIXTURE / 'spec-v5.json')
        for value in (None, '1.2', True, -1.0, float('nan'), float('inf')):
            words = timed_words()
            words[0]['end_s'] = value
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, 'words need end_s'):
                compile_cut(spec, 'proof-tall', words, FIXTURE)
        with self.assertRaisesRegex(ValueError, 'words need end_s'):
            compile_cut(spec, 'proof-tall', load_json(FIXTURE / 'words.frames.json'), FIXTURE)

    def test_duration_and_ending(self):
        spec = load_json(FIXTURE / 'spec-v5.json')
        words = timed_words()
        words[-1]['end_s'] += 0.8
        base = round(words[-1]['end_s'] * 30) + 12
        excerpt = compile_cut(spec, 'proof-tall', words, FIXTURE)
        self.assertEqual(excerpt['durationFrames'], base)
        self.assertNotIn('ending', excerpt)
        spec['cuts']['proof-tall']['excerpt'] = False
        whole = compile_cut(spec, 'proof-tall', words, FIXTURE)
        # The tall close is a 2 s beat (config/brand-palette.json statement_beat), the wide one 6 s.
        ENDING = ENDING_FRAMES_BY_ASPECT[whole['aspect']]
        self.assertEqual(ENDING_FRAMES_BY_ASPECT, {'16:9': 180, '9:16': 60})
        self.assertEqual(whole['durationFrames'], base + ENDING)
        # The ending is the statement card (compile.py): where it starts, the site, the tagline and the days.
        self.assertEqual({k: whole['ending'][k] for k in ('fromFrame', 'url')}, {'fromFrame': base, 'url': whole['series']['site']})
        self.assertEqual(list(whole['ending']), ['fromFrame', 'url', 'tagline', 'cta', 'days'])
        self.assertEqual(whole['captions'][-1]['toFrame'], base)
        # The last beat runs through the ending band so BrandFrame stays mounted and draws it.
        self.assertEqual(whole['beats'][-1]['toFrame'], base + ENDING)
        self.assertEqual(excerpt['beats'][-1]['toFrame'], base)
        self.assertTrue(all(o['toFrame'] == base + ENDING for o in whole['objects'] if o['toFrame'] > base - 1
                            and o['toFrame'] >= excerpt['beats'][-1]['fromFrame']))
        # Every whole cut closes on the ending band (Krish, 2026-11-03: "We fucking have standards for intro, background
        # audio and outro"), and no cut carries a dated call (Ruling, Krish, 2026-11-24: "the signature format is the 5 Whys").
        self.assertNotIn('call', whole)
        # A landing beat and a why beat carry their landing and rung into the props, word for word.
        spec['cuts']['proof-tall']['beats'][3].update(role='why', why={'n': 1, 'question': 'Why was the first answer refused?', 'strength': 'documented'})
        spec['cuts']['proof-tall']['beats'][4].update(role='landing', landing={'shows': 'The refusal came from the rule, not the model.', 'open_question': 'Who wrote the rule your tools follow?'})
        laddered = compile_cut(spec, 'proof-tall', words, FIXTURE)
        self.assertEqual(laddered['beats'][3]['why'], {'n': 1, 'question': 'Why was the first answer refused?', 'strength': 'documented'})
        self.assertEqual(laddered['beats'][4]['landing'], {'shows': 'The refusal came from the rule, not the model.', 'open_question': 'Who wrote the rule your tools follow?'})
        self.assertNotIn('call', laddered)
        self.assertEqual({k: laddered['ending'][k] for k in ('fromFrame', 'url')}, {'fromFrame': base, 'url': whole['series']['site']})

    def test_motion_style_passes_through(self):
        spec = load_json(FIXTURE / 'spec-v5.json')
        words = timed_words()
        house = compile_cut(spec, 'proof-tall', words, FIXTURE)
        self.assertNotIn('motion', house, 'no style.motion: the cut renders with the house motion, unchanged')
        table = load_json(ROOT / 'apps/renderer/src/engine/kit/motion-profiles.json')
        spec.setdefault('style', {})['motion'] = {'module': 'dark-keynote', 'reason': 'test'}
        styled = compile_cut(spec, 'proof-tall', words, FIXTURE)
        self.assertEqual(styled['motion'], {'style': 'dark-keynote', 'profile': table['profiles']['dark-keynote']})
        self.assertEqual({k: v for k, v in styled.items() if k != 'motion'}, house, 'the style changes nothing else')
        for module in ('measure-line', 'source-fold'):
            spec['style']['motion']['module'] = module
            custom = compile_cut(spec, 'proof-tall', words, FIXTURE)
            self.assertEqual(custom['motion'], {'style': module, 'profile': table['profiles'][module]})
            self.assertEqual(custom['motion']['profile']['evidence'], module)
            self.assertEqual({k: v for k, v in custom.items() if k != 'motion'}, house)
        spec['style']['motion']['module'] = 'toy-3d'
        with self.assertRaisesRegex(ValueError, 'toy-3d.*retired'):
            compile_cut(spec, 'proof-tall', words, FIXTURE)
        spec['style']['motion']['module'] = 'no-such-style'
        with self.assertRaisesRegex(ValueError, 'not a motion style'):
            compile_cut(spec, 'proof-tall', words, FIXTURE)
        # The renderer accepts what compile emits, with and without a style.
        spec['style']['motion']['module'] = 'living-ui'
        for props in (house, compile_cut(spec, 'proof-tall', words, FIXTURE)):
            code = (NODE_TYPESCRIPT +
                    "const { EngineRenderPropsSchema } = require('./apps/renderer/src/engine/props.ts'); "
                    "EngineRenderPropsSchema.parse(JSON.parse(fs.readFileSync(0, 'utf8')))")
            result = run(['node', '-e', code], input=json.dumps(props), env={**os.environ, 'npm_config_offline': 'true'})
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_first_word_entrances_land_on_frame_zero(self):
        # Krish, 2026-11-03: "We fucking have standards for intro, background audio and outro". An entrance on the
        # cut's first word is on screen from frame 0; later events keep their word's frame.
        spec = load_json(FIXTURE / 'spec-v5.json')
        words = timed_words()
        first = spec['cuts']['proof-tall']['beats'][0]
        entrances = [e for e in first['events'] if e['verb'] == 'enter' and e['at_w'] == first['span']['from_w']]
        self.assertTrue(entrances)
        props = compile_cut(spec, 'proof-tall', words, FIXTURE)
        for event in props['events']:
            if event['id'].startswith(first['id'] + '-') and event['verb'] == 'enter' and event['obj'] in {e['obj'] for e in entrances}:
                self.assertEqual(event['atFrame'], 0)
        # Text typed on the first word is typed on frame 0 too (Thursday 5 Nov: the card landed whole, empty).
        typed = json.loads(json.dumps(spec))
        hook = typed['cuts']['proof-tall']['beats'][0]
        typed['objects'].append({'obj': 'note', 'device': 'typing_bubble', 'meaning': 'the opening notification',
                                 'persist': {'from_beat': hook['id'], 'to_beat': hook['id']},
                                 'params': {'kind': 'notification', 'rows': [{'text': 'Done! Booked it'}]}})
        hook['uses'] = list(hook.get('uses', [])) + ['note']
        hook['events'] += [{'at_w': hook['span']['from_w'], 'obj': 'note', 'verb': verb, 'to_state': state, 'silent': True}
                           for verb, state in (('enter', 'visible'), ('type', '0'))]
        late = [dict(word, onset_s=word['onset_s'] + 1.0, end_s=word['end_s'] + 1.0) for word in words]
        props = compile_cut(typed, 'proof-tall', late, FIXTURE)
        self.assertEqual(sorted((e['verb'], e['atFrame']) for e in props['events'] if e['obj'] == 'note'),
                         [('enter', 0), ('type', 0)])

    def test_caption_pages_break_where_a_reader_would(self):
        # Thursday 5 Nov: "really helpful but a bit | dangerous", "myself. I just put", "groceries, Google".
        def pages(text, gap=10):
            rows = [{'w': i, 'text': t, 'atFrame': i * gap} for i, t in enumerate(text.split())]
            return [' '.join(r['text'] for r in g) for g in _caption_groups(rows)]
        got = pages('Netflix for your evenings, Google for your emails, it can get a bit dangerous.')
        self.assertIn('Netflix for your evenings,', got)
        self.assertIn('Google for your emails,', got)
        got = pages('I didn\'t even write this myself. I just put one prompt into my AI tool')
        self.assertFalse([p for p in got if 'myself.' in p and not p.endswith('myself.')], got)
        for page in pages('really cool features and really helpful but a bit dangerous because once they\'re connected')[:-1]:
            self.assertNotIn(page.split()[-1], {'a', 'the', 'but', 'once'}, page)

    def test_caption_pages_pass_qc_phrase_breaks(self):
        # Habits short, 18 Nov 2026: ve qc failed 12 pages such as "Firing your AI is going | to be harder than" and
        # "we don't put | the car on trial". The pager reads QC's own lists, so what it makes, QC passes.
        from velib.qc_onscreen import phrase_breaks
        text = ("Firing your AI is going to be harder than firing your people. Because I hear loads of people just "
                "blaming AI for being rubbish right now. And we don't put the car on trial. The only way AI doesn't "
                "replace you is if you own its mistakes like they're yours.")
        rows = [{'w': i, 'text': t, 'atFrame': i * 9} for i, t in enumerate(text.split())]
        pages = [{'fromFrame': g[0]['atFrame'], 'words': g} for g in _caption_groups(rows)]
        self.assertEqual(phrase_breaks({'captions': pages}), [], [' '.join(r['text'] for r in g['words']) for g in pages])

    def test_word_captions_are_one_word_a_page_under_the_title(self):
        # Krish, 2026-11-03: "its the georgia subtitles build".
        spec = load_json(FIXTURE / 'spec-v5.json')
        spec['brand'] = {**spec['brand'], 'captions': 'word', 'title': 'Give your AI two rules'}
        cut_id = next(iter(spec['cuts']))
        props = compile_cut(spec, cut_id, timed_words(), FIXTURE)
        self.assertEqual(props['captionStyle'], 'word')
        self.assertEqual(props['title'], 'Give your AI two rules')
        self.assertEqual({len(page['words']) for page in props['captions']}, {1})
        for page, after in zip(props['captions'], props['captions'][1:]):
            self.assertEqual(page['toFrame'], after['fromFrame'])

    def test_a_picked_caption_style_keeps_phrase_pages(self):
        # Krish, 2026-11-13: "the captions should be decoupled from the animation styles"; rack-focus picked 17 Nov.
        spec = load_json(FIXTURE / 'spec-v5.json')
        spec['brand'] = {**spec['brand'], 'captions': 'word'}
        spec.setdefault('style', {})['captions'] = {'theme': 'rack-focus', 'placement': 'lower', 'reason': 'picked'}
        props = compile_cut(spec, next(iter(spec['cuts'])), timed_words(), FIXTURE)
        self.assertEqual(props['captionStyle'], 'house')
        self.assertGreater(max(len(page['words']) for page in props['captions']), 1)

    def test_the_hook_is_the_intro(self):
        # Under test (Krish, 29 Oct 2026, "Let's go with number one for now."): the first beat, the hook, owns
        # frame 0 even when the first word comes later; no story card or logo sting is compiled ahead of it, and the
        # one close is the ending band.
        spec = load_json(FIXTURE / 'spec-v5.json')
        spec['cuts']['proof-tall']['excerpt'] = False
        words = [dict(word, onset_s=word['onset_s'] + 1.0, end_s=word['end_s'] + 1.0) for word in timed_words()]
        props = compile_cut(spec, 'proof-tall', words, FIXTURE)
        first = props['beats'][0]
        self.assertEqual((first['id'], first['fromFrame'], first['sectionBeat']),
                         (spec['cuts']['proof-tall']['beats'][0]['id'], 0, True))
        self.assertEqual(sum(beat['sectionBeat'] for beat in props['beats']), 1)
        self.assertEqual(min(obj['fromFrame'] for obj in props['objects']), 0)
        self.assertFalse({'intro', 'sting', 'storyCard', 'outro'} & set(props))
        self.assertEqual(list(props['ending']), ['fromFrame', 'url', 'tagline', 'cta', 'days'])

    def test_caption_widths_and_long_words(self):
        spec = load_json(FIXTURE / 'spec-v5.json')
        for cut in spec['cuts']:
            props = compile_cut(spec, cut, timed_words(), FIXTURE)
            for page in props['captions']:
                rows = [dict(word, w=i) for i, word in enumerate(page['words'])]
                emphasis = {page['swipeIndex']} if page['swipeIndex'] is not None else set()
                self.assertLessEqual(caption_line_count(rows, props['aspect'], emphasis), 2)
        for aspect in ('9:16', '16:9'):
            rows = [{'w': i, 'text': 'internationally'} for i in range(12)]
            groups = _caption_groups(rows, aspect)
            self.assertEqual(sum(map(len, groups)), 12)
            self.assertTrue(all(2 <= len(group) <= 5 for group in groups))
            self.assertTrue(all(caption_line_count(group, aspect) <= 2 for group in groups))
        with self.assertRaisesRegex(ValueError, 'W{50}'):
            _caption_groups([{'w': 0, 'text': 'W' * 50}, {'w': 1, 'text': 'ok'}])
        self.assertAlmostEqual(_text_width('A ', 68), (862 - 15 + 233 - 15) * 68 / 1000)
        # Thursday 5 Nov: a page never ends on a word the next page replaces within 6 frames, when a split allows it.
        timed = [{'w': i, 'text': t, 'atFrame': f} for i, (t, f) in enumerate(
            [('one', 1144), ('easy', 1149), ('step', 1159), ('so', 1167), ('you', 1171), ('can', 1173),
             ('save', 1178), ('yourself', 1186), ('and', 1199), ('enjoy', 1201)])]
        # A page never jumps between the SPLIT zone and the house zone mid-phrase; a lone word keeps its neighbour.
        from velib.compile import _zone_runs
        beats = [{'layout': 'SPLIT', 'fromFrame': 0, 'toFrame': 1160}, {'layout': 'P1', 'fromFrame': 1160, 'toFrame': 1300}]
        runs = [[r['text'] for r in run] for run in _zone_runs(timed, beats)]
        self.assertEqual(runs, [['one', 'easy', 'step'], ['so', 'you', 'can', 'save', 'yourself', 'and', 'enjoy']])
        lone = [{'layout': 'SPLIT', 'fromFrame': 0, 'toFrame': 1145}, {'layout': 'P1', 'fromFrame': 1145, 'toFrame': 1300}]
        self.assertEqual(len(_zone_runs(timed, lone)), 1)
        pages = [[r['text'] for r in g] for g in _caption_groups(timed)]
        self.assertNotIn(['one', 'easy', 'step', 'so', 'you'], pages)
        for page, following in zip(pages, pages[1:]):
            last = next(r for r in timed if r['text'] == page[-1])['atFrame']
            self.assertGreaterEqual(next(r for r in timed if r['text'] == following[0])['atFrame'] - last, 6, pages)

    def test_caption_renderer_parity(self):
        spec = load_json(FIXTURE / 'spec-v5.json')
        for cut in spec['cuts']:
            props = compile_cut(spec, cut, timed_words(), FIXTURE)
            code = (NODE_TYPESCRIPT +
                    "const { captionLines } = require('./apps/renderer/src/engine/chrome/CaptionTrack.tsx'); "
                    "const p = JSON.parse(fs.readFileSync(0, 'utf8')); "
                    "console.log(JSON.stringify(p.captions.map(c => captionLines(c,p.aspect).length)))")
            result = run(['node', '-e', code], input=json.dumps(props))
            self.assertEqual(result.returncode, 0, result.stderr)
            expected = []
            for page in props['captions']:
                rows = [dict(word, w=i) for i, word in enumerate(page['words'])]
                expected.append(caption_line_count(rows, props['aspect'], {page['swipeIndex']}))
            self.assertEqual(json.loads(result.stdout), expected)

    def test_asset_plates_and_generated_params_refused(self):
        spec = load_json(FIXTURE / 'spec-v5.json')
        spec['cuts']['proof-tall']['beats'][0]['plate']['source'] = 'asset:picture'
        with self.assertRaisesRegex(ValueError, 'asset plates arrive in Phase 2'):
            compile_cut(spec, 'proof-tall', timed_words(), FIXTURE)
        spec['cuts']['proof-tall']['beats'][0]['plate']['source'] = 'take'
        spec['assets'].append({'id': 'generated', 'path': 'picture.png', 'origin': 'generated'})
        for ref in ('picture.png', 'generated', 'asset:generated'):
            spec['objects'][0]['params']['extra'] = {'nested': [ref]}
            with self.assertRaisesRegex(ValueError, 'generated assets pipeline arrives in Phase 2'):
                compile_cut(spec, 'proof-tall', timed_words(), FIXTURE)

    def test_generated_plate_needs_photo_plate_and_its_record(self):
        from velib.compile import generated_plate_problem
        asset = {'id': 'gen', 'path': 'gen/still.png', 'origin': 'generated', 'kind': 'illustration',
                 'tool': 'codex.image_generation', 'job_id': 'thread-1', 'sha256': 'a' * 64}
        self.assertEqual(generated_plate_problem(asset, 'photo_plate'), '')
        self.assertIn('Phase 2', generated_plate_problem(asset, 'evidence_card'))
        self.assertIn('job_id', generated_plate_problem(dict(asset, job_id=None), 'photo_plate'))
        self.assertEqual(generated_plate_problem(asset, 'scene_plate'), '')

    def test_a_hyperframes_layer_may_also_be_drawn_by_the_clip_device_and_nothing_else_new(self):
        from velib.compile import LAYER_DEVICES, LAYER_TOOLS, generated_plate_problem
        layer = {'id': 'sweep', 'path': 'layers/sweep.mov', 'origin': 'generated', 'kind': 'video',
                 'tool': 'hyperframes', 'job_id': 'hyperframes:5d9182e97bb1766f', 'sha256': 'b' * 64}
        self.assertEqual(generated_plate_problem(layer, 'clip'), '')
        self.assertEqual(generated_plate_problem(dict(layer, tool='HyperFrames'), 'clip'), '')
        for device in ('evidence_card', 'headline', 'stat_strip', 'video_wall'):  # never evidence, never type
            self.assertIn('Phase 2', generated_plate_problem(layer, device), device)
        for missing in ('job_id', 'sha256'):  # the same record every generated clip needs
            self.assertIn(missing, generated_plate_problem({**layer, missing: None}, 'clip'))
        # A clip from any other generator is still refused in the clip device: only a registered layer maker's is drawn.
        for tool in ('higgsfield', 'runway', 'codex.image_generation', '', None):
            self.assertIn('Phase 2', generated_plate_problem(dict(layer, tool=tool), 'clip'), tool)
        # Every layer tool is one config/ve/tools.json registers for layers only, with its rule written down.
        tools = json.loads((ROOT / 'config' / 've' / 'tools.json').read_text(encoding='utf-8'))['tools']
        for tool in LAYER_TOOLS:
            self.assertIs(tools[tool].get('layers_only'), True, tool)
            self.assertIn('Word-free, number-free moving layers only', tools[tool]['rule'])
            self.assertIn('Never a second animation system inside a cut', tools[tool]['rule'])
        self.assertEqual(sorted(t for t, entry in tools.items() if entry.get('layers_only')), sorted(LAYER_TOOLS))
        self.assertEqual(LAYER_DEVICES, frozenset({'clip'}))

    def _staged_layer(self, folder, data=b'a made-up layer file', **changes):
        """A made-up layer file under `folder` with the receipt its maker writes beside it, and the spec record for it."""
        path = Path(folder) / 'layers' / 'sweep.mov'
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        sha = hashlib.sha256(data).hexdigest()
        asset = {'id': 'sweep', 'path': 'layers/sweep.mov', 'origin': 'generated', 'kind': 'video', 'tool': 'hyperframes',
                 'job_id': 'hyperframes:5d9182e97bb1766f', 'sha256': sha}
        receipt = {'tool': 'hyperframes', 'version': '0.10.75', 'format': 'prores4444', 'sha256': sha, 'alpha_min': 0, 'alpha_max': 255,
                   'words_found': 0, 'asset': {k: asset[k] for k in ('origin', 'kind', 'tool', 'job_id', 'sha256')}}
        receipt.update(changes)
        Path(str(path) + '.receipt.json').write_text(json.dumps(receipt), encoding='utf-8')
        return asset, path

    def test_a_layer_is_drawn_only_with_its_own_file_and_the_receipt_its_maker_wrote(self):
        from velib.compile import layer_receipt_problem
        with tempfile.TemporaryDirectory() as tmp, patch.object(ve_compile, '_pix_fmt', return_value='yuva444p12le'):
            asset, path = self._staged_layer(tmp)
            self.assertEqual(layer_receipt_problem(asset, path), '')
            # The tool name alone is not enough: each part of the record is read against the file and the receipt.
            self.assertIn('not staged', layer_receipt_problem(asset, Path(tmp) / 'layers' / 'gone.mov'))
            self.assertIn('does not match the sha256', layer_receipt_problem(dict(asset, sha256='b' * 64), path))
            for changes, part in (({'tool': 'higgsfield'}, "names the tool 'higgsfield'"), ({'sha256': 'c' * 64}, 'is for a different file'),
                                  ({'asset': {'job_id': 'another'}}, 'names a different job'), ({'asset': None}, 'names a different job'),
                                  ({'words_found': 2}, 'does not say that no word or number was found'),
                                  ({'words_found': None}, 'does not say that no word or number was found'),
                                  ({'words_found': False}, 'does not say that no word or number was found'),
                                  ({'alpha_min': 255}, 'clear somewhere and solid somewhere'), ({'alpha_max': 0}, 'clear somewhere and solid somewhere'),
                                  ({'alpha_min': None}, 'clear somewhere and solid somewhere')):
                with self.subTest(changes=changes):
                    asset, path = self._staged_layer(tmp, **changes)
                    self.assertIn(part, layer_receipt_problem(asset, path))
            asset, path = self._staged_layer(tmp)
            receipt = Path(str(path) + '.receipt.json')
            receipt.write_text('[1, 2]', encoding='utf-8')
            self.assertIn('cannot be read', layer_receipt_problem(asset, path))
            receipt.write_text('{not json', encoding='utf-8')
            self.assertIn('cannot be read', layer_receipt_problem(asset, path))
            receipt.unlink()
            self.assertIn('has no receipt beside it (sweep.mov.receipt.json)', layer_receipt_problem(asset, path))
        # The file itself is read where ffprobe is on the machine: a clip with no alpha channel is not a transparent layer.
        with tempfile.TemporaryDirectory() as tmp:
            asset, path = self._staged_layer(tmp)
            with patch.object(ve_compile, '_pix_fmt', return_value='yuv420p'):
                self.assertIn('yuv420p, which has no alpha channel', layer_receipt_problem(asset, path))
            with patch.object(ve_compile, '_pix_fmt', return_value=''):
                self.assertIn('cannot be read as a video', layer_receipt_problem(asset, path))
            with patch.object(ve_compile, '_pix_fmt', return_value=None):  # no ffprobe to ask: the receipt stands
                self.assertEqual(layer_receipt_problem(asset, path), '')
            with patch.object(ve_compile.shutil, 'which', return_value=None):
                self.assertIsNone(ve_compile._pix_fmt(path))

    @unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'), 'ffmpeg is not on the PATH')
    def test_another_generators_clip_named_as_a_layer_is_refused_on_what_its_file_is(self):
        from velib.compile import layer_receipt_problem
        with tempfile.TemporaryDirectory() as tmp:
            made = Path(tmp) / 'made'
            made.mkdir()
            base = ['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'color=c=black:s=64x64:r=30:d=0.2,format=rgba', '-vf',
                    "geq=r=255:g=255:b=255:a='255*between(X,8+N,32+N)*between(Y,8,32)'"]
            subprocess.run([*base, '-c:v', 'libx264', '-pix_fmt', 'yuv420p', str(made / 'flat.mp4')], check=True)
            subprocess.run([*base, '-c:v', 'prores_ks', '-profile:v', '4444', '-pix_fmt', 'yuva444p10le', str(made / 'clear.mov')], check=True)
            # An ordinary clip with a receipt written by hand to match it: every field agrees, and the file gives it away.
            asset, path = self._staged_layer(tmp, (made / 'flat.mp4').read_bytes())
            self.assertIn('which has no alpha channel', layer_receipt_problem(asset, path))
            asset, path = self._staged_layer(tmp, (made / 'clear.mov').read_bytes())
            self.assertEqual(layer_receipt_problem(asset, path), '')
            asset, path = self._staged_layer(tmp, b'not a video at all')
            self.assertIn('cannot be read as a video', layer_receipt_problem(asset, path))

    def test_compile_reads_the_layers_receipt_before_the_device_draws_it(self):
        with tempfile.TemporaryDirectory() as tmp:
            assets = Path(tmp) / 'assets'
            shutil.copytree(FIXTURE, assets)
            spec = load_json(assets / 'spec-v5.json')
            spec['cuts']['proof-tall']['beats'][0]['plate']['source'] = 'take'
            asset, path = self._staged_layer(assets)
            spec['assets'].append(asset)
            spec['objects'][0]['params']['extra'] = {'nested': ['layers/sweep.mov']}
            # The clip device is not built yet, so the first object's own device stands in for it as the one that draws layers.
            with patch.object(ve_compile, 'LAYER_DEVICES', frozenset({spec['objects'][0]['device']})), \
                    patch.object(ve_compile, '_pix_fmt', return_value='yuva444p12le'):
                compile_cut(spec, 'proof-tall', timed_words(), assets)
                receipt = Path(str(path) + '.receipt.json')
                held = receipt.read_text(encoding='utf-8')
                receipt.unlink()
                with self.assertRaisesRegex(ValueError, 'generated asset layers/sweep.mov: the layer has no receipt beside it'):
                    compile_cut(spec, 'proof-tall', timed_words(), assets)
                receipt.write_text(held.replace('"words_found": 0', '"words_found": 3'), encoding='utf-8')
                with self.assertRaisesRegex(ValueError, 'does not say that no word or number was found'):
                    compile_cut(spec, 'proof-tall', timed_words(), assets)
                receipt.write_text(held, encoding='utf-8')
                path.write_bytes(b'another file under the same name')
                with self.assertRaisesRegex(ValueError, 'does not match the sha256 the spec declares'):
                    compile_cut(spec, 'proof-tall', timed_words(), assets)
            # Outside a layer device the same asset is still refused, receipt or no receipt.
            with self.assertRaisesRegex(ValueError, 'generated assets pipeline arrives in Phase 2'):
                compile_cut(spec, 'proof-tall', timed_words(), assets)

    def test_sfx_kit_present_and_absent(self):
        spec = load_json(FIXTURE / 'spec-v5.json')
        real_load = load_json
        names = {e['sfx'] for b in spec['cuts']['proof-tall']['beats'] for e in b['events'] if e.get('sfx')}
        kit = {name: {'path': f'sfx/{name}.wav', 'gain_db': -6} for name in names}
        def read(path):
            return kit if 'sfx-kits' in str(path) else real_load(path)
        staged = []
        def stage(sid, rel, assets_dir):
            staged.append((sid, rel))
            return rel
        with patch('velib.compile.load_json', side_effect=read), patch('velib.compile.Path.is_file', return_value=True), \
                patch('velib.sfx.ensure_staged', side_effect=stage):
            report = {}
            props = compile_cut(spec, 'proof-tall', timed_words(), FIXTURE, report=report)
        sounded = [e for e in props['events'] if e.get('sfx')]
        self.assertEqual(report.pop('impact')['hits'], 0)   # a plain words file is unrated: no automatic push
        self.assertEqual(report, {'lint': 'clean', 'sfx_missing': [], 'opening': 'hook',
                                  'face_keepout': {'source': 'missing', 'beats': 0}})
        self.assertEqual(props['audio']['sfx'], [
            {'src': str((FIXTURE / f"sfx/{e['sfx']}.wav").resolve()), 'atFrame': e['atFrame'], 'gainDb': -6}
            for e in sounded])
        # Each approved sound the cut plays is staged from the Music folder first; one missing on this machine stops
        # the compile by name rather than going out silent.
        self.assertEqual(staged, [(e['sfx'], f"sfx/{e['sfx']}.wav") for e in sounded])
        def missing(sid, rel, assets_dir):
            raise ValueError(f'sound {sid}: missing on this machine')
        with patch('velib.compile.load_json', side_effect=read), patch('velib.compile.Path.is_file', return_value=True), \
                patch('velib.sfx.ensure_staged', side_effect=missing), self.assertRaisesRegex(ValueError, 'missing on this machine'):
            compile_cut(spec, 'proof-tall', timed_words(), FIXTURE, report={})
        with patch('velib.compile.Path.is_file', return_value=False):
            report = {}
            props = compile_cut(spec, 'proof-tall', timed_words(), FIXTURE, report=report)
        self.assertEqual(props['audio']['sfx'], [])
        self.assertEqual(report['sfx_missing'], [e['id'] for e in sounded])

    def test_compile_report_persisted(self):
        spec = load_json(FIXTURE / 'spec-v5.json')
        # Intercept writes so tests never create a plan folder.
        writes = {}
        def write(path, value):
            writes[Path(path).name] = copy.deepcopy(value)
        args = Namespace(spec='spec.json', words='words.json', cut='proof-tall', assets_dir=FIXTURE)
        with patch('velib.lint.lint', return_value=(spec, [])), \
                patch('ve.load_json', return_value=timed_words()), patch('ve.write_json', side_effect=write), \
                patch('velib.common.sha256_file', return_value='digest'), \
                patch('velib.compile.Path.is_file', return_value=False), redirect_stdout(io.StringIO()):
            self.assertEqual(ve.cmd_compile(args), 0)
        report = writes['compile.proof-tall.json']
        self.assertEqual(set(report), {'lint', 'sfx_missing', 'opening', 'props_sha256', 'take_frame', 'face_keepout', 'impact'})
        self.assertEqual(report['lint'], 'clean')
        # Where the take frame came from: measured by ve ingest, typed on an older spec, or not ingested yet.
        self.assertEqual(report['take_frame'], {'source': 'not_ingested'})
        # The opening under test is recorded per cut (Krish, 29 Oct 2026: "we need to test and learn").
        self.assertEqual(report['opening'], 'hook')
        self.assertEqual(report['props_sha256'], 'digest')
        self.assertTrue(report['sfx_missing'])

    def test_source_containment(self):
        for path in ('../x', '..\\x', 'C:/x', 'C:x', '/x', 'https://x', 'HTTP://x'):
            with self.subTest(path=path), self.assertRaises(ValueError):
                source(path, FIXTURE)
        self.assertEqual(source('nested/x', FIXTURE), str((FIXTURE / 'nested/x').resolve()))

    def test_asset_hash_checker(self):
        # Hash existing fixture bytes, keeping this checker-only test read-only.
        staged = FIXTURE / 'spec.json'
        asset = {'id': 'capture', 'path': 'spec.json', 'sha256': hashlib.sha256(staged.read_bytes()).hexdigest()}
        check_asset_hashes({'assets': [asset]}, FIXTURE)
        asset['sha256'] = '0' * 64
        with self.assertRaisesRegex(ValueError, 'capture.*sha256 mismatch'):
            check_asset_hashes({'assets': [asset]}, FIXTURE)
        check_asset_hashes({'assets': [dict(asset, path='not-staged.mp4')]}, FIXTURE)
        with patch('velib.lint.lint', return_value=({'assets': [asset]}, [])), \
                patch('velib.render.render') as draw:
            with self.assertRaisesRegex(ValueError, 'capture'):
                ve.cmd_render(Namespace(spec='spec.json', assets_dir=FIXTURE))
            draw.assert_not_called()

    def test_status_blocks_missing_sfx(self):
        spec = load_json(FIXTURE / 'spec-v5.json')
        report = {'sfx_missing': ['event'], 'blocking': False, 'file': 'missing',
                  'sha256': 'hash', 'measured_pass': True, 'complete': True}
        # ve status and ve file share packet.readiness, which reads compile.<cut>.json through verdict.read.
        with patch('velib.lint.lint', return_value=(spec, [])), \
                patch('ve.spec_path_for', return_value=Path('spec.json')), \
                patch('ve.Path.exists', side_effect=lambda: True), \
                patch('ve.load_json', return_value=report), \
                patch('velib.packet.verdict.read', return_value=report), \
                patch('velib.common.sha256_file', return_value='hash'), redirect_stdout(io.StringIO()) as output:
            self.assertEqual(ve.cmd_status(Namespace(piece='piece')), 1)
        self.assertIn('sfx kit missing', output.getvalue())

    def test_render_invocation(self):
        with patch('velib.render.subprocess.run') as invoke:
            render('proof.json', 'proof.mp4', 0.5)
            args, kwargs = invoke.call_args
            self.assertEqual(args[0][0], 'node')
            self.assertTrue(args[0][1].endswith('ve-render.mjs'))
            self.assertEqual(args[0][-2:], ['--scale', '0.5'])
            self.assertTrue(kwargs['check'])
        with patch('velib.render.subprocess.run', side_effect=subprocess.CalledProcessError(1, 'node')):
            with self.assertRaises(subprocess.CalledProcessError):
                render('proof.json', 'proof.mp4')
        for scale in (0, -1, float('nan'), float('inf')):
            with self.assertRaises(ValueError):
                render('proof.json', 'proof.mp4', scale)


class StingTest(unittest.TestCase):
    """Nothing before the hook on any cut, ever (Ruling, Krish, 2026-11-12: "Nothing before the hook, ever. Remove the
    sting exception for good."). From 5 Nov to 12 Nov the 16:9 whole cut of a weekly series piece opened on the house
    sting; now even an approved stand-in config with its clips here (intro.stand_in, under .cache, never his) opens no
    cut on one. The fixture is a mind.the.gap piece published on a Friday, its series' own day, with a voiceover master:
    the wide twin is proof-wide as a whole cut."""

    @classmethod
    def setUpClass(cls):
        (ROOT / '.cache').mkdir(exist_ok=True)
        cls.temp = tempfile.TemporaryDirectory(dir=ROOT / '.cache', prefix='ve-sting-test-')
        cls.addClassCleanup(cls.temp.cleanup)
        cls.work = Path(cls.temp.name)
        cls.approved, cls.clips = intro.stand_in(cls.work / 'approved')
        cls.entry = intro.load(cls.approved)['clips']['16x9']['mind_the_gap']

    def env(self, config, clips=None):
        return patch.dict(os.environ, {intro.CONFIG_ENV: str(config), intro.CLIPS_ENV: str(clips or self.clips)})

    def empty(self):
        return Path(tempfile.mkdtemp(dir=self.work, prefix='empty-'))

    def wide(self, day='2026-10-23'):
        spec = load_json(FIXTURE / 'spec-v5.json')
        spec['publish_day'] = day
        spec['cuts']['proof-wide']['excerpt'] = False
        return spec

    def test_no_cut_opens_on_a_sting_even_an_approved_one(self):
        tall = load_json(FIXTURE / 'spec-v5.json')
        tall['cuts']['proof-tall']['excerpt'] = False
        cases = (('the 16:9 whole cut of a series piece on its own day', self.wide(), 'proof-wide'),
                 ('the 9:16 whole cut', tall, 'proof-tall'),
                 ('a 16:9 proof excerpt', load_json(FIXTURE / 'spec-v5.json'), 'proof-wide'),
                 ('a 16:9 whole cut on an off day (a mind.the.gap piece on a Thursday)', self.wide('2026-10-22'), 'proof-wide'))
        for config in (self.approved, self.work / 'no-such-sting.json'):
            for name, spec, cut in cases:
                with self.subTest(name, config=config.name), self.env(config), patch.object(intro, 'fetch') as fetch:
                    report = {}
                    props = compile_cut(spec, cut, timed_words(), FIXTURE, report=report)
                    self.assertNotIn('sting', props)
                    self.assertNotIn('opening', props)
                    self.assertEqual(report['opening'], 'hook')
                    self.assertFalse({'sting', 'opening_why'} & set(report))
                    self.assertEqual(props['beats'][0]['fromFrame'], 0)
                    fetch.assert_not_called()

    def test_an_episode_card_before_the_hook_is_refused(self):
        # The 9 Nov exception (brand.opening_exception) put an episode card where the sting was: refused now, every cut.
        spec, words = self.wide(), timed_words()
        spec['brand']['opening_exception'] = {'opening': 'episode_card', 'said': 'I want the episode card to come in.', 'on': '2026-11-09'}
        with self.assertRaisesRegex(ValueError, 'Nothing before the hook, ever'):
            compile_cut(spec, 'proof-wide', words, FIXTURE)

    def test_premix_lays_his_voice_from_frame_0(self):
        props = compile_cut(self.wide(), 'proof-wide', timed_words(), FIXTURE)
        words = timed_words()
        track = next(t for t in load_json(ve.MUSIC_LEDGER)['tracks'] if t['id'] == self.wide()['audio']['bed']['ledger_id'])
        real_load = load_json

        def read(path):
            return {'props.json': props, 'words.json': words}.get(Path(path).name) or real_load(path)

        args = Namespace(spec='spec.json', cut='proof-wide', dialogue='dialogue.wav', words='words.json', props='props.json',
                         out=str(self.empty() / 'audio.proof-wide.wav'), lift=['4.0-6.5'])
        with patch('velib.lint.lint', return_value=(self.wide(), [])), patch('ve.load_json', side_effect=read), \
                patch.dict(os.environ, {'MINDMAKE_MUSIC_ROOT': str(self.work)}), \
                patch('velib.common.sha256_file', return_value=track['sha256']), \
                patch('velib.audio.premix', return_value={'stem': 's', 'integrated_lufs': -14, 'true_peak_dbtp': -1.5,
                                                          'lead_frames': 0, 'bed': {}}) as mix, \
                redirect_stdout(io.StringIO()):
            self.assertEqual(ve.cmd_premix(args), 0)
        self.assertEqual(mix.call_args.kwargs['lead_frames'], 0)
        self.assertAlmostEqual(mix.call_args.kwargs['voice_start_s'], words[0]['onset_s'])
        self.assertEqual(mix.call_args.kwargs['lifts'], [[4.0, 6.5]])

    def test_render_refuses_anything_before_the_hook(self):
        props = compile_cut(self.wide(), 'proof-wide', timed_words(), FIXTURE)
        folder = self.empty()
        props['audio']['stem']['src'] = str(folder / 'audio.proof-wide.wav')
        (folder / 'audio.proof-wide.bed.json').write_text(json.dumps({'lead_frames': 0}), encoding='utf-8')
        self.assertEqual(sting_problems(props), [])
        stinged = dict(props, sting={'src': str(self.clips / Path(self.entry['library']).name), 'series': 'mind_the_gap',
                                     'frames': 56, 'sha256': self.entry['sha256']})
        self.assertRegex(' '.join(sting_problems(stinged)), 'Nothing before the hook, ever')
        carded = dict(props, opening={'kind': 'episode_card', 'said': 'I want the episode card to come in.', 'on': '2026-11-09'})
        self.assertRegex(' '.join(sting_problems(carded)), 'episode card.*Nothing before the hook, ever')
        # A stem premixed with frames in front of his voice is refused too.
        (folder / 'audio.proof-wide.bed.json').write_text(json.dumps({'lead_frames': 56}), encoding='utf-8')
        self.assertRegex(' '.join(sting_problems(props)), 'premixed with 56 frames.*plays 0')
        # ve render stops before anything renders.
        props_file = self.empty() / 'props.proof-wide.json'
        props_file.write_text(json.dumps(stinged), encoding='utf-8')
        args = Namespace(spec='spec.json', props=str(props_file), assets_dir=FIXTURE, out='out.mp4', scale=1)
        with self.env(self.approved), patch('velib.lint.lint', return_value=(self.wide(), [])), \
                patch('velib.render.check_asset_hashes'), patch('velib.preflight.problems', return_value=[]), \
                patch('ve.render_refusal', return_value=[]), patch('velib.render.render') as draw, \
                redirect_stdout(io.StringIO()) as output:
            self.assertEqual(ve.cmd_render(args), 1)
        draw.assert_not_called()
        self.assertIn('must open on its hook', output.getvalue())

    def test_render_refuses_a_cut_whose_sound_is_not_on_this_machine(self):
        props = compile_cut(self.wide(), 'proof-wide', timed_words(), FIXTURE)
        gone = str(self.empty() / 'sfx' / 'low-thud-deep.wav')
        props['audio']['sfx'] = [{'src': gone, 'atFrame': 30, 'gainDb': -8}]
        props_file = self.empty() / 'props.proof-wide.json'
        props_file.write_text(json.dumps(props), encoding='utf-8')
        args = Namespace(spec='spec.json', props=str(props_file), assets_dir=FIXTURE, out='out.mp4', scale=1)
        with self.env(self.approved), patch('velib.lint.lint', return_value=(self.wide(), [])), \
                patch('velib.render.check_asset_hashes'), patch('velib.preflight.problems', return_value=[]), \
                patch('ve.render_refusal', return_value=[]), patch('velib.render.render') as draw, \
                redirect_stdout(io.StringIO()) as output:
            self.assertEqual(ve.cmd_render(args), 1)
        draw.assert_not_called()
        self.assertIn('a sound this cut plays is not on this machine', output.getvalue())
        self.assertIn(gone, output.getvalue())



class StingCloseTest(unittest.TestCase):
    """Every video ends on the v5 outro card, the Library's outro (Ruling, Krish, 2026-11-26: "1 agreed"), and the intro
    sting closes no cut dated from 26 Nov. The retired series close on the sting (Ruling, Krish, 2026-11-20) stays only for a series cut
    dated 23 to 25 Nov, signed with it (F33): the clip at the END of the whole cut, never at the start, never on an off
    day. Stand-in clips, never his."""

    @classmethod
    def setUpClass(cls):
        (ROOT / '.cache').mkdir(exist_ok=True)
        cls.temp = tempfile.TemporaryDirectory(dir=ROOT / '.cache', prefix='ve-close-test-')
        cls.addClassCleanup(cls.temp.cleanup)
        cls.config, cls.clips = intro.stand_in(Path(cls.temp.name), shapes=('16x9', '9x16'))

    def env(self, clips=None):
        return patch.dict(os.environ, {intro.CONFIG_ENV: str(self.config), intro.CLIPS_ENV: str(clips or self.clips)})

    def spec(self, day, cut, series=None):
        spec = load_json(FIXTURE / 'spec-v5.json')
        spec['publish_day'] = day
        spec['cuts'][cut]['excerpt'] = False
        if series:
            spec['brand']['series'] = series
        return spec

    def test_a_series_whole_cut_from_26_nov_ends_on_the_v5_outro_card(self):
        for cut, frames in (('proof-wide', ENDING_FRAMES), ('proof-tall', 60)):
            with self.subTest(cut), self.env():
                spec = self.spec('2026-11-27', cut)  # mind.the.gap on a Friday, its own day
                report = {}
                props = compile_cut(spec, cut, timed_words(), FIXTURE, report=report)
                self.assertNotIn('sting', props['ending'])
                self.assertNotIn('sting', props)  # nothing before the hook: the opening is unchanged
                self.assertEqual(props['renderTheme'], 'makeyourmindup-v5')
                # The Library's outro (V5Outro.tsx): its own words, no tagline, no days row, no series name (Krish,
                # 2026-11-26: "the sub brands do not need to feature").
                self.assertEqual(props['ending'], {'fromFrame': props['ending']['fromFrame'], 'url': 'makeyourmindup.ai',
                                                   'days': [], 'look': 'v5_outro'})
                self.assertEqual(report['close'], 'v5_outro')
                self.assertEqual(props['durationFrames'] - props['ending']['fromFrame'], frames)
                self.assertEqual(ve_compile.ending_problems(props, spec), [])
                self.assertEqual(ve_compile.carried_stings(props, ve_compile._sting_marks(intro)), [])

    def test_a_sting_clip_anywhere_in_a_cut_from_26_nov_is_refused(self):
        with self.env():
            spec = self.spec('2026-11-27', 'proof-tall')
            props = compile_cut(spec, 'proof-tall', timed_words(), FIXTURE)
            clip = intro.load()['clips']['16x9']['mind_the_gap']
            stinged = copy.deepcopy(props)
            stinged['ending']['sting'] = {'src': 'sting.mp4', 'series': 'mind_the_gap', 'sha256': clip['sha256'], 'frames': 56}
            self.assertRegex(' '.join(ve_compile.ending_problems(stinged, spec)), 'the sting closes no cut.*1 agreed')
            for where in ('library', 'sha256'):
                with self.subTest(where):
                    hidden = copy.deepcopy(props)
                    hidden['objects'][0].setdefault('params', {})['src'] = clip[where]
                    self.assertRegex(' '.join(ve_compile.ending_problems(hidden, spec)), r'props\.objects\.0\.params\.src')
            pre_v5 = copy.deepcopy(props)
            pre_v5.pop('renderTheme')
            self.assertRegex(' '.join(ve_compile.ending_problems(pre_v5, spec)), 'not the locked v5 look')
            closeless = copy.deepcopy(props)
            closeless.pop('ending')
            self.assertRegex(' '.join(ve_compile.ending_problems(closeless, spec)), 'has no close')
            # The old statement card (no look) and a days row on the outro are refused from 26 Nov.
            old_card = copy.deepcopy(props)
            old_card['ending'] = {'fromFrame': props['ending']['fromFrame'], 'url': 'makeyourmindup.ai',
                                  'tagline': 'Built to help you decide.', 'cta': 'Subscribe free', 'days': []}
            self.assertRegex(' '.join(ve_compile.ending_problems(old_card, spec)), 'old statement card.*1 agreed')
            days = copy.deepcopy(props)
            days['ending']['days'] = [{'day': 'Fridays', 'colour': '#FF6A4D'}]
            self.assertRegex(' '.join(ve_compile.ending_problems(days, spec)), 'no series days row')

    def test_a_series_cut_signed_23_to_25_nov_keeps_its_sting_close(self):
        for cut, shape, frames in (('proof-wide', '16x9', ENDING_FRAMES), ('proof-tall', '9x16', 60)):
            with self.subTest(cut), self.env():
                spec = self.spec('2026-11-25', cut, 'under.the.hood')  # under.the.hood on a Wednesday, its own day
                report = {}
                props = compile_cut(spec, cut, timed_words(), FIXTURE, report=report)
                sting = props['ending']['sting']
                self.assertEqual(sting['series'], 'under_the_hood')
                self.assertEqual(sting['sha256'], intro.load(self.config)['clips'][shape]['under_the_hood']['sha256'])
                self.assertEqual(report['close'], 'sting')
                self.assertNotIn('sting', props)
                self.assertEqual(props['durationFrames'] - props['ending']['fromFrame'], frames)
                self.assertEqual(ve_compile.ending_problems(props, spec), [])
                plain = copy.deepcopy(props)
                plain['ending'].pop('sting')
                self.assertRegex(' '.join(ve_compile.ending_problems(plain, spec)), 'signed with the sting close')

    def test_no_sting_close_before_23_nov_on_an_off_day_or_from_26_nov(self):
        for name, day in (('a series piece of the week of 16 Nov', '2026-11-20'), ('an off day', '2026-11-26'),
                          ('a series piece from 26 Nov', '2026-11-27')):
            with self.subTest(name), self.env():
                spec = self.spec(day, 'proof-tall')
                props = compile_cut(spec, 'proof-tall', timed_words(), FIXTURE)
                self.assertNotIn('sting', props['ending'])
                self.assertEqual(ve_compile.ending_problems(props, spec), [])
                # From 26 Nov, series or off day, the close is the v5 outro; before, the statement card it was signed with.
                self.assertEqual(props['ending'].get('look'), 'v5_outro' if day >= '2026-11-26' else None)

    def test_a_cut_dated_before_26_nov_keeps_the_card_it_was_signed_with(self):
        with self.env():
            spec = self.spec('2026-11-20', 'proof-wide')  # mind.the.gap on a Friday, its own day
            props = compile_cut(spec, 'proof-wide', timed_words(), FIXTURE)
            self.assertEqual(list(props['ending']), ['fromFrame', 'url', 'tagline', 'cta', 'days'])
            self.assertTrue(props['ending']['days'])  # the series days row it was signed with
            outro = copy.deepcopy(props)
            outro['ending'] = {'fromFrame': props['ending']['fromFrame'], 'url': 'makeyourmindup.ai', 'days': [], 'look': 'v5_outro'}
            self.assertRegex(' '.join(ve_compile.ending_problems(outro, spec)), 'keeps the close it was signed with')

    def test_a_missing_clip_for_a_signed_cut_closes_plain_and_render_is_refused(self):
        with self.env(Path(self.temp.name) / 'no-clips-here'):
            spec = self.spec('2026-11-25', 'proof-tall', 'under.the.hood')
            report = {}
            props = compile_cut(spec, 'proof-tall', timed_words(), FIXTURE, report=report)
            self.assertNotIn('sting', props['ending'])
            self.assertRegex(report['close'], 'sting missing')
            self.assertTrue(ve_compile.ending_problems(props, spec))

    # One wordmark per video, S3h on its v5 outro (Ruling, Krish, 2026-11-27: "agree"; config/brand-palette.json
    # marks_rule): from 27 Nov no series pill, no V4 on the title card and no wordmark on the title.
    def test_a_cut_from_27_nov_draws_no_series_pill_no_title_card_v4_and_no_title_wordmark(self):
        for cut in ('proof-wide', 'proof-tall'):
            with self.subTest(cut), self.env():
                spec = self.spec('2026-11-27', cut)
                props = compile_cut(spec, cut, timed_words(), FIXTURE)
                self.assertIs(props['seriesPill'], False)
                self.assertIs(props['titleCardMark'], False)
                self.assertIs(props['bodyLogo'], False)
                self.assertEqual(ve_compile.marks_problems(props, spec), [])

    def test_a_cut_from_27_nov_that_would_draw_a_mark_or_a_series_name_is_refused(self):
        with self.env():
            spec = self.spec('2026-11-27', 'proof-wide')
            props = compile_cut(spec, 'proof-wide', timed_words(), FIXTURE)
            for name, change, why in (
                    ('the series pill', lambda p: p.pop('seriesPill'), 'seriesPill false'),
                    ('V4 on the title card', lambda p: p.pop('titleCardMark'), 'titleCardMark false'),
                    ('a body logo', lambda p: p.update(bodyLogo=True), 'bodyLogo is true'),
                    ('a title wordmark', lambda p: p.update(titleMoment={'fromFrame': 0, 'toFrame': 10, 'words': []}),
                     'title lockup carries a wordmark'),
                    ('V4 in a device', lambda p: p['objects'][0].setdefault('params', {}).update(
                        src='assets/brand/makeyourmindup/v5/v4.svg'), r'props\.objects\.0\.params\.src')):
                with self.subTest(name):
                    marked = copy.deepcopy(props)
                    change(marked)
                    found = ' '.join(ve_compile.marks_problems(marked, spec))
                    self.assertRegex(found, why)
                    self.assertIn('agree', found)

    def test_a_cut_dated_before_27_nov_keeps_the_body_it_was_signed_with(self):
        with self.env():
            spec = self.spec('2026-11-26', 'proof-wide')
            props = compile_cut(spec, 'proof-wide', timed_words(), FIXTURE)
            self.assertNotIn('seriesPill', props)
            self.assertNotIn('titleCardMark', props)
            self.assertEqual(ve_compile.marks_problems(props, spec), [])
            late = dict(props, seriesPill=False)
            self.assertRegex(' '.join(ve_compile.marks_problems(late, spec)), 'keeps the body it was signed with')

    def test_the_tall_outro_stays_a_2_s_beat(self):
        # Ruling, Krish, 2026-11-27: "agree", to keeping the 9:16 outro at 2 s, settled by 1.33 s, not the template's 3.6 s.
        self.assertEqual(ve_compile.ENDING_FRAMES_BY_ASPECT['9:16'], 2 * ve_compile.FPS)
        self.assertEqual(ve_compile.MARKS_RULE['tall_outro_seconds'], 2)


class StingAfterHookTest(StingTest):
    """The sting straight after the hook: a new design, built in ve and laid by compile only once Krish approves one
    (config/intro-sting.json is retired; none is). Here a sting is placed by hand on compiled props, at hook_end, with a
    stand-in approved config and clips (never his), to hold every piece that would carry it."""

    def placed(self):
        props = compile_cut(self.wide(), 'proof-wide', timed_words(), FIXTURE)
        at = hook_end(props)
        props['sting'] = {'src': str(self.clips / Path(self.entry['library']).name), 'series': 'mind_the_gap',
                          'frames': 56, 'sha256': self.entry['sha256'], 'atFrame': at}
        return props, at

    def test_hook_end_is_the_end_of_beat_0_and_outlasts_the_opening_gate(self):
        props, at = self.placed()
        self.assertEqual(at, props['beats'][1]['fromFrame'])
        self.assertGreaterEqual(at, 90, 'the hook outlasts the opening gate\'s windows, so the gate never measures the sting')
        self.assertTrue(all(page['toFrame'] <= at for page in props['captions'] if page['fromFrame'] < at))
        short = copy.deepcopy(props)
        short['beats'][0]['toFrame'] = short['beats'][1]['fromFrame'] = 60
        with self.assertRaisesRegex(ValueError, 'opening the gate measures'):
            hook_end(short)

    def test_only_an_approved_sting_after_the_hook_passes_and_its_stem_must_match(self):
        props, at = self.placed()
        folder = self.empty()
        props['audio']['stem']['src'] = str(folder / 'audio.proof-wide.wav')
        sidecar = folder / 'audio.proof-wide.bed.json'
        sidecar.write_text(json.dumps({'lead_frames': 56, 'sting_at_frame': at}), encoding='utf-8')
        with self.env(self.approved):
            self.assertEqual(sting_problems(props), [])
            front = copy.deepcopy(props)
            front['sting'].pop('atFrame')
            self.assertRegex(' '.join(sting_problems(front)), 'in front of the hook.*Nothing before the hook, ever')
            sidecar.write_text(json.dumps({'lead_frames': 56, 'sting_at_frame': 0}), encoding='utf-8')
            self.assertRegex(' '.join(sting_problems(props)), 'sting at frame 0, and the cut plays 56 at frame')
        # The real config is retired: no sting plays anywhere until he approves one.
        with patch.dict(os.environ, {}):
            os.environ.pop(intro.CONFIG_ENV, None)
            os.environ.pop(intro.CLIPS_ENV, None)
            self.assertRegex(' '.join(sting_problems(props)), 'lays none .status retired')

    def test_premix_lays_the_gap_at_the_hooks_end_and_moves_what_follows(self):
        props, at = self.placed()
        words = timed_words()
        track = next(t for t in load_json(ve.MUSIC_LEDGER)['tracks'] if t['id'] == self.wide()['audio']['bed']['ledger_id'])
        real_load = load_json

        def read(path):
            return {'props.json': props, 'words.json': words}.get(Path(path).name) or real_load(path)

        args = Namespace(spec='spec.json', cut='proof-wide', dialogue='dialogue.wav', words='words.json', props='props.json',
                         out=str(self.empty() / 'audio.proof-wide.wav'), lift=['4.0-6.5'])
        with patch('velib.lint.lint', return_value=(self.wide(), [])), patch('ve.load_json', side_effect=read), \
                patch.dict(os.environ, {'MINDMAKE_MUSIC_ROOT': str(self.work)}), \
                patch('velib.common.sha256_file', return_value=track['sha256']), \
                patch('velib.audio.premix', return_value={'stem': 's', 'integrated_lufs': -14, 'true_peak_dbtp': -1.5,
                                                          'lead_frames': 56, 'bed': {}}) as mix, \
                redirect_stdout(io.StringIO()):
            self.assertEqual(ve.cmd_premix(args), 0)
        kw, lead_s = mix.call_args.kwargs, 56 / 30
        self.assertEqual((kw['lead_frames'], kw['sting_at_frame']), (56, at))
        self.assertAlmostEqual(kw['voice_start_s'], words[0]['onset_s'], msg='his first word stays in the hook')
        self.assertAlmostEqual(kw['last_word_end_s'], words[-1]['end_s'] + lead_s)
        self.assertLess(at / 30, 4.0)
        self.assertEqual(kw['lifts'], [[4.0 + lead_s, 6.5 + lead_s]])
        # A lift across the sting is refused: it would play through it and come back out of step.
        args.lift = [f'{at / 30 - 0.5}-{at / 30 + 0.5}']
        with patch('velib.lint.lint', return_value=(self.wide(), [])), patch('ve.load_json', side_effect=read), \
                patch.dict(os.environ, {'MINDMAKE_MUSIC_ROOT': str(self.work)}), \
                patch('velib.common.sha256_file', return_value=track['sha256']), patch('velib.audio.premix') as mix, \
                redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()) as err:
            self.assertEqual(ve.cmd_premix(args), 1)
        mix.assert_not_called()
        self.assertIn('run across it', err.getvalue())

    def test_the_renderer_accepts_the_sting_after_the_hook_only(self):
        props, at = self.placed()
        code = (NODE_TYPESCRIPT +
                "const { EngineRenderPropsSchema } = require('./apps/renderer/src/engine/props.ts'); "
                "const r = EngineRenderPropsSchema.safeParse(JSON.parse(fs.readFileSync(0, 'utf8'))); "
                "process.stdout.write(JSON.stringify(r.success ? r.data.sting : r.error.issues.map(i => i.message)))")
        result = run(['node', '-e', code], input=json.dumps(props), env={**os.environ, 'npm_config_offline': 'true'})
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(json.loads(result.stdout), props['sting'])
        front = copy.deepcopy(props)
        front['sting'].pop('atFrame')
        result = run(['node', '-e', code], input=json.dumps(front), env={**os.environ, 'npm_config_offline': 'true'})
        self.assertIn('Nothing before the hook, ever', result.stdout)


if __name__ == '__main__':
    unittest.main()
