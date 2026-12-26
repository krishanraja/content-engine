#!/usr/bin/env python3
"""ve assets plan and ve assets record (velib/assets_plan.py): the request file the ve-assets agent runs, written from
a spec's plate slots, and the record of what came back.

What these hold: each job type names the media it needs and the exact sentence when one is missing; every setting the
chosen tool cannot take as asked is listed from and to; a paid request needs the provider's own quote for exactly its
settings; a plan that holds a spend is refused without Control Center's credit read, as velib/credits.py refuses a
reservation; each kind has a poll limit and a fallback; and an answer becomes a spec asset with its tool, job id and
sha256, and a line in the generation ledger, only when its staged file is there.

Synthetic specs, synthetic credit reads and made-up bytes only, in a temporary folder. Nothing here calls a provider."""
import copy
import datetime as dt
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import ve  # noqa: E402
from velib import assets_plan, compile as ve_compile, credits  # noqa: E402

MONDAY = dt.date(2026, 11, 16)
STILL_SHA = 'a' * 64


def credit_read(higgsfield=50):
    """A synthetic get_engine_credits answer (never real numbers)."""
    pools = {'runway': 100, 'higgsfield': higgsfield, 'elevenlabs': 0}
    return {'ok': True, 'engine_id': 'growth-makeyourmindup', 'held': False,
            'credits': {'pools': [{'pool': k, 'tool': k, 'unit': 'credits', 'remaining_for_you': v, 'use_by': '2026-11-22',
                                   'balance_as_of': '2026-11-16T00:00:00+00:00'} for k, v in pools.items()]}}


def spec_with_slots():
    """The 19 s fixture with three places for a generated asset: a scene_plate, a photo_plate and a clip layer."""
    spec = json.loads((ROOT / 'fixtures/ve/my-test-19s/spec.json').read_text(encoding='utf-8'))
    spec['piece_id'] = 'assets-plan-fixture'
    spec['budget']['credits'] = {'higgsfield': 40, 'runway': 0}
    spec['assets'].append({'id': 'cotton-still', 'kind': 'illustration', 'origin': 'generated', 'path': 'plates/cotton.png',
                           'sha256': STILL_SHA, 'licence': 'generated', 'tool': 'chatgpt_images', 'job_id': 'thread-1',
                           'depicts': 'metaphor'})
    persist = {'from_beat': 'b1-ban', 'to_beat': 'b2-key'}
    spec['objects'] += [
        {'obj': 'scene', 'device': 'scene_plate', 'meaning': 'the cotton field, moving', 'persist': persist,
         'params': {'src': 'asset:cotton-push'}},
        {'obj': 'photo', 'device': 'photo_plate', 'meaning': 'the cotton field, still', 'persist': persist,
         'params': {'src': 'asset:cotton-still'}},
        {'obj': 'dust', 'device': 'clip', 'meaning': 'dust drifting over him', 'persist': persist,
         'params': {'src': 'asset:dust-layer'}},
    ]
    for beat in spec['cuts']['proof-tall']['beats'][:2]:
        beat['uses'] = beat['uses'] + ['scene', 'photo', 'dust']
    return spec


class Piece(unittest.TestCase):
    """A piece folder in a temporary tree, with its spec, a staged still, a layer page and a standing credit read."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='ve-assets-plan-')
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.piece = self.root / 'assets-plan-fixture'
        self.ve = self.piece / 've'
        self.ve.mkdir(parents=True)
        self.assets = self.root / 'assets'
        (self.assets / 'plates').mkdir(parents=True)
        (self.assets / 'plates' / 'cotton.png').write_bytes(b'a made-up still')
        self.spec = spec_with_slots()
        self.spec['assets'][-1]['sha256'] = assets_plan.sha256_file(self.assets / 'plates' / 'cotton.png')
        self.spec_file = self.piece / 'creative-direction.json'
        self.save_spec()
        (self.piece / 'dust').mkdir()
        (self.piece / 'dust' / 'index.html').write_text('<!doctype html><div class="mote"></div>', encoding='utf-8')
        self.budget = self.root / 'credit-budget.json'
        self.budget.write_text(json.dumps(credits.from_read(credit_read(), today=MONDAY)), encoding='utf-8')
        env = mock.patch.dict(os.environ, {'VE_CREDIT_LEDGER': str(self.root / 'ledger')})
        env.start()
        self.addCleanup(env.stop)
        self.wanted([
            {'asset_id': 'cotton-push', 'tool': 'higgsfield', 'job': 'motion_of_still', 'depicts': 'metaphor',
             'prompt': 'one slow push toward the cotton boll', 'media': {'start_image': 'asset:cotton-still'}},
            {'asset_id': 'dust-layer', 'tool': 'hyperframes', 'depicts': 'metaphor', 'media': {'page': 'dust'}},
        ])

    def save_spec(self):
        self.spec_file.write_text(json.dumps(self.spec, indent=2), encoding='utf-8')

    def wanted(self, rows):
        (self.ve / assets_plan.WANTED_FILE).write_text(json.dumps({'schema': assets_plan.WANTED_SCHEMA, 'wanted': rows}), encoding='utf-8')

    def estimates(self, rows):
        (self.ve / assets_plan.ESTIMATES_FILE).write_text(
            json.dumps({'schema': assets_plan.ESTIMATES_SCHEMA, 'estimates': rows}), encoding='utf-8')

    def plan(self, **kwargs):
        kwargs.setdefault('assets_dir', self.assets)
        kwargs.setdefault('budget_path', self.budget)
        kwargs.setdefault('today', MONDAY)
        return assets_plan.plan(self.spec, self.ve, **kwargs)

    def request(self, doc, asset_id):
        return next(r for r in doc['requests'] if r['id'] == asset_id)

    def quote(self, credits_n=12):
        """Plan once to learn the fingerprint of the settings, then save a quote bound to it, as a session would after
        reading the provider's own estimate."""
        (self.ve / assets_plan.ESTIMATES_FILE).unlink(missing_ok=True)
        sha = self.request(self.plan(), 'cotton-push')['estimate']['arguments_sha256']
        self.estimates([{'asset_id': 'cotton-push', 'credits': credits_n, 'read_at': '2026-11-16T09:00:00Z',
                         'arguments_sha256': sha}])
        return sha


class SlotsTest(Piece):
    def test_slots_are_the_places_a_generated_asset_fills(self):
        found = assets_plan.slots(self.spec, wanted={'cotton-push', 'dust-layer'})
        self.assertEqual(sorted(found), ['cotton-push', 'cotton-still', 'dust-layer'])
        place = found['cotton-push'][0]
        self.assertEqual((place['where'], place['cut'], place['object'], place['device'], place['aspect']),
                         ('object', 'proof-tall', 'scene', 'scene_plate', '9:16'))
        self.assertGreater(place['duration_s'], 0)
        self.assertTrue(place['duration_estimated'], 'no aligned words in this piece, so the length is his read rate')

    def test_a_real_picture_and_an_unnamed_reference_are_not_slots(self):
        self.spec['objects'][-2]['params']['src'] = 'asset:deepseek-xinjiang-recording'
        found = assets_plan.slots(self.spec, wanted=set())
        self.assertEqual(found, {}, 'a captured recording is not generated, and nothing wants the other two')

    def test_a_beat_plate_and_a_backdrop_are_slots_too(self):
        self.spec['cuts']['proof-tall']['beats'][2]['plate'] = {'source': 'asset:cotton-still'}
        self.spec['cuts']['proof-tall']['beats'][3]['backdrop'] = 'asset:cotton-still'
        where = [p['where'] for p in assets_plan.slots(self.spec)['cotton-still']]
        self.assertEqual(sorted(where), ['backdrop', 'beat_plate', 'object'])

    def test_a_beat_named_by_hand_needs_its_cut(self):
        with self.assertRaisesRegex(ValueError, 'needs --cut'):
            assets_plan.slots(self.spec, beats=['b3-pass'])
        found = assets_plan.slots(self.spec, cut='proof-tall', beats=['b3-pass'])
        self.assertEqual(found['b3-pass-plate'][0]['where'], 'beat_plate')

    def test_an_asset_the_spec_already_records_gets_no_request(self):
        doc = self.plan()
        self.assertEqual([a['asset_id'] for a in doc['already_recorded']], ['cotton-still'])
        self.assertEqual(sorted(r['id'] for r in doc['requests']), ['cotton-push', 'dust-layer'])
        again = self.plan(remake=['cotton-still'])
        self.assertIn('cotton-still', [r['id'] for r in again['requests']])

    def test_a_wanted_asset_no_slot_uses_is_refused_by_name(self):
        self.wanted([{'asset_id': 'stray', 'tool': 'hyperframes'}])
        with self.assertRaisesRegex(ValueError, 'names stray, and no plate slot in the spec uses it'):
            self.plan()


class MediaTest(Piece):
    def test_each_job_type_declares_its_media_and_an_exact_missing_message(self):
        table = assets_plan.jobs()
        for tool, entry in table['tools'].items():
            for job, body in entry['jobs'].items():
                self.assertIn(body['kind'], table['kinds'], f'{tool} {job}')
                self.assertIn('what', body['fallback'], f'{tool} {job} has a fallback')
                for media in body['media']:
                    self.assertIn('{asset}', media['missing'], f'{tool} {job} {media["slot"]} names the asset')
                    self.assertTrue(media['missing'].rstrip().endswith('.'), 'a whole sentence')
                if body['prompt'].get('required'):
                    self.assertIn('{asset}', body['prompt']['missing'])

    def test_a_motion_job_without_its_still_is_blocked_with_the_sentence(self):
        self.wanted([{'asset_id': 'cotton-push', 'tool': 'higgsfield', 'job': 'motion_of_still', 'depicts': 'metaphor',
                      'prompt': 'one slow push'}])
        r = self.request(self.plan(), 'cotton-push')
        self.assertFalse(r['ready'])
        self.assertIn('cotton-push: a movement of a still needs the approved still it starts on. Name it in '
                      'assets.wanted.json (media.start_image) as a spec asset (asset:<id>) or a file under the assets '
                      'folder. Higgsfield is registered for short animations of approved stills only '
                      '(config/ve/tools.json).', r['blocked_by'])
        self.assertNotIn('medias', r['arguments']['params'], 'a missing still is never sent as an empty slot')

    def test_a_missing_prompt_is_never_written_for_the_session(self):
        self.wanted([{'asset_id': 'cotton-push', 'tool': 'higgsfield', 'job': 'motion_of_still', 'depicts': 'metaphor',
                      'media': {'start_image': 'asset:cotton-still'}}])
        r = self.request(self.plan(), 'cotton-push')
        self.assertTrue(any('this job has no prompt' in b and 've never writes a prompt by itself' in b for b in r['blocked_by']))
        self.assertNotIn('prompt', r['arguments']['params'])

    def test_media_that_is_named_but_not_staged_or_not_the_declared_file_blocks(self):
        (self.assets / 'plates' / 'cotton.png').write_bytes(b'another file')
        r = self.request(self.plan(), 'cotton-push')
        self.assertTrue(any('its sha256 differs' in b for b in r['blocked_by']))
        (self.assets / 'plates' / 'cotton.png').unlink()
        r = self.request(self.plan(), 'cotton-push')
        self.assertTrue(any('is not staged at plates/cotton.png' in b for b in r['blocked_by']))

    def test_a_staged_still_becomes_an_upload_step_and_a_place_to_fill(self):
        r = self.request(self.plan(), 'cotton-push')
        self.assertEqual(r['media'][0]['present'], True)
        self.assertEqual(r['arguments']['params']['medias'], [{'role': 'start_image', 'value': 'upload:start_image'}])
        self.assertEqual(r['uploads'][0]['fills'], 'params.medias.0.value')
        self.assertEqual(r['uploads'][0]['sha256'], self.spec['assets'][-1]['sha256'])
        self.wanted([{'asset_id': 'cotton-push', 'tool': 'higgsfield', 'job': 'motion_of_still', 'depicts': 'metaphor',
                      'prompt': 'one slow push', 'media': {'start_image': 'asset:cotton-still'},
                      'media_ids': {'start_image': 'media-uuid-1'}}])
        r = self.request(self.plan(), 'cotton-push')
        self.assertEqual(r['arguments']['params']['medias'][0]['value'], 'media-uuid-1')
        self.assertEqual(r['uploads'], [], 'a still already uploaded is not uploaded again')

    def test_a_layer_needs_its_page(self):
        self.wanted([{'asset_id': 'dust-layer', 'tool': 'hyperframes', 'depicts': 'metaphor'}])
        r = self.request(self.plan(), 'dust-layer')
        self.assertIn('dust-layer: a moving layer needs the web page it is rendered from. Name it in assets.wanted.json '
                      '(media.page): one .html file, or a folder with an index.html.', r['blocked_by'])
        self.wanted([{'asset_id': 'dust-layer', 'tool': 'hyperframes', 'depicts': 'metaphor', 'media': {'page': 'nowhere'}}])
        r = self.request(self.plan(), 'dust-layer')
        self.assertTrue(any('there is no such file or folder' in b for b in r['blocked_by']))


class ChangesTest(Piece):
    def test_a_length_the_tool_cannot_take_is_listed_from_and_to(self):
        r = self.request(self.plan(), 'cotton-push')
        asked = r['slots'][0]['duration_s']
        self.assertGreater(asked, 5, 'the two beats run longer than a five second clip')
        change = r['changes'][0]
        self.assertEqual((change['setting'], change['from'], change['to']), ('duration_s', asked, 5))
        self.assertIn('whole numbers from 1 to 5', change['why'])
        self.assertEqual(r['arguments']['params']['duration'], 5)
        self.assertEqual(r['arguments']['params']['aspect_ratio'], '9:16')

    def test_fit_rounds_clamps_and_never_swaps_a_choice(self):
        rule = {'type': 'integer', 'min': 1, 'max': 5, 'from': 'a test'}
        self.assertEqual(assets_plan.fit('duration_s', rule, 3, 't', 'j'), (3, None, None))
        value, change, problem = assets_plan.fit('duration_s', rule, 3.4, 't', 'j')
        self.assertEqual((value, change['from'], change['to'], problem), (3, 3.4, 3, None))
        self.assertEqual(assets_plan.fit('duration_s', rule, 0.2, 't', 'j')[0], 1)
        value, change, problem = assets_plan.fit('aspect', {'type': 'enum', 'values': ['9:16'], 'from': 'a test'}, '1:1', 't', 'j')
        self.assertIsNone(value)
        self.assertIsNone(change)
        self.assertIn("'1:1' is not one t j takes (9:16", problem)
        self.assertIn('is not a number', assets_plan.fit('duration_s', rule, 'long', 't', 'j')[2])
        self.assertEqual(assets_plan.fit('fps', {'type': 'enum', 'values': [30], 'default': 30, 'from': 'x'}, None, 't', 'j')[0], 30)

    def test_a_setting_the_job_does_not_have_blocks(self):
        self.wanted([{'asset_id': 'dust-layer', 'tool': 'hyperframes', 'depicts': 'metaphor', 'media': {'page': 'dust'},
                      'settings': {'sparkle': 9}}])
        r = self.request(self.plan(), 'dust-layer')
        self.assertTrue(any('has no setting sparkle' in b for b in r['blocked_by']))

    def test_the_layer_command_is_written_whole(self):
        r = self.request(self.plan(), 'dust-layer')
        self.assertTrue(r['ready'], r['blocked_by'])
        out = (self.assets / 'generated' / 'dust-layer.mov').as_posix()
        self.assertEqual(r['command'][:6], ['python', 'scripts/quick-edit/hyperframes_film.py', 'layer', 'dust', '--out', out])
        self.assertIn('--size', r['command'])
        self.assertEqual(r['command'][r['command'].index('--size') + 1], '1080x1920')
        self.assertEqual((r['provider'], r['estimated_credits']), (None, 0))

    def test_one_asset_in_two_shapes_is_blocked(self):
        for beat in self.spec['cuts']['proof-wide']['beats'][:2]:
            beat['uses'] = beat['uses'] + ['dust']
        r = self.request(self.plan(), 'dust-layer')
        self.assertTrue(any('it is used in two shapes (16:9 and 9:16)' in b for b in r['blocked_by']))


class DrawTest(Piece):
    def test_a_device_that_may_not_draw_a_generated_asset_blocks_the_request(self):
        self.spec['objects'][-3]['device'] = 'photo_plate'
        self.wanted([{'asset_id': 'cotton-push', 'tool': 'hyperframes', 'depicts': 'metaphor', 'media': {'page': 'dust'}},
                     {'asset_id': 'dust-layer', 'tool': 'higgsfield', 'job': 'motion_of_still', 'depicts': 'metaphor',
                      'prompt': 'x', 'media': {'start_image': 'asset:cotton-still'}}])
        doc = self.plan()
        self.assertTrue(self.request(doc, 'cotton-push')['ready'], 'a photo_plate may draw any generated file')
        clip = self.request(doc, 'dust-layer')
        self.assertTrue(any('object dust is a clip' in b and ve_compile.generated_plate_problem(
            {'tool': 'higgsfield', 'job_id': 'j', 'sha256': 's'}, 'clip') in b for b in clip['blocked_by']),
            'the clip device draws a registered layer maker only, and the plan says so in compile\'s own words')

    def test_a_paid_job_is_not_planned_for_a_beat_plate_no_cut_draws(self):
        self.wanted([{'asset_id': 'b3-pass-plate', 'tool': 'higgsfield', 'job': 'motion_of_still', 'depicts': 'metaphor',
                      'prompt': 'x', 'media': {'start_image': 'asset:cotton-still'}}])
        r = self.request(self.plan(cut='proof-tall', beats=['b3-pass']), 'b3-pass-plate')
        self.assertTrue(any('asset plates arrive in Phase 2' in b for b in r['blocked_by']))

    def test_a_free_job_for_a_beat_plate_is_planned_and_the_gap_is_named(self):
        self.wanted([])
        doc = self.plan(cut='proof-tall', beats=['b3-pass'])
        r = self.request(doc, 'b3-pass-plate')
        self.assertEqual((r['tool'], r['job'], r['route']), ('chatgpt_images', 'still', 'card'))
        self.assertFalse(r['draws']['ok'])
        self.assertFalse(any('Phase 2' in b for b in r['blocked_by']))
        self.assertTrue(any('a still needs its Codex card' in b for b in r['blocked_by']), 'no card was written yet')
        self.assertTrue(any(line.startswith('  note: b3-pass-plate') for line in assets_plan.summary(doc)))

    def test_a_generated_picture_declares_itself_a_metaphor_before_it_is_planned(self):
        self.wanted([{'asset_id': 'dust-layer', 'tool': 'hyperframes', 'media': {'page': 'dust'}}])
        r = self.request(self.plan(), 'dust-layer')
        self.assertTrue(any(b.startswith('grammar.generated assets.dust-layer') for b in r['blocked_by']))
        self.wanted([{'asset_id': 'dust-layer', 'tool': 'hyperframes', 'media': {'page': 'dust'}, 'depicts': 'real'}])
        self.assertTrue(any('stands in for a real' in b for b in self.request(self.plan(), 'dust-layer')['blocked_by']))

    def test_unknown_unavailable_and_unruled_tools_are_refused_by_name(self):
        self.wanted([{'asset_id': 'cotton-push', 'tool': 'muapi'}, {'asset_id': 'dust-layer', 'tool': 'runway'}])
        doc = self.plan()
        self.assertIn('muapi is not a generation route', self.request(doc, 'cotton-push')['blocked_by'][0])
        self.assertIn('no Runway connector call is recorded here', self.request(doc, 'dust-layer')['blocked_by'][0])
        self.wanted([{'asset_id': 'cotton-push', 'tool': 'higgsfield'}])
        self.assertIn('has more than one job, and none is named', self.request(self.plan(), 'cotton-push')['blocked_by'][0])
        table = assets_plan.jobs()
        tools = json.loads((ROOT / 'config/ve/tools.json').read_text(encoding='utf-8'))['tools']
        self.assertLessEqual(set(table['tools']), set(tools), 'every route is a tool config/ve/tools.json registers')
        self.assertNotIn('elevenlabs', table['tools'])
        self.assertNotIn('heygen', table['tools'])

    def test_a_creago_plate_needs_a_creago_style_and_its_home_computer(self):
        self.wanted([{'asset_id': 'b3-pass-plate', 'tool': 'creago'}])
        r = self.request(self.plan(cut='proof-tall', beats=['b3-pass']), 'b3-pass-plate')
        self.assertTrue(any('needs the piece to name a Creago motion style' in b for b in r['blocked_by']))
        bank = json.loads((ROOT / 'config/style-references.json').read_text(encoding='utf-8'))['bank']
        style = next(m for m in bank if m.get('renderer') == 'creago')
        self.spec['style'] = {'motion': {'module': style['id'], 'reason': 'a test'}}
        self.wanted([{'asset_id': 'b3-pass-plate', 'depicts': 'metaphor'}])
        r = self.request(self.plan(cut='proof-tall', beats=['b3-pass']), 'b3-pass-plate')
        self.assertEqual((r['tool'], r['job'], r['route']), ('creago', 'motion_plate', 'home_computer'))
        self.assertEqual(r['arguments']['creago_id'], style['creago_id'])
        self.assertEqual((r['arguments']['voice'], r['arguments']['music'], r['arguments']['captions']), (False, False, False))
        self.assertTrue(r['ready'], r['blocked_by'])
        self.assertTrue(any('not built yet' in why for why in r['draws']['why']))


class CreditTest(Piece):
    def test_a_plan_that_holds_a_spend_is_refused_without_a_credit_read_as_credits_refuses(self):
        missing = self.root / 'no-read.json'
        with self.assertRaises(credits.NoRead) as planned:
            self.plan(budget_path=missing)
        with self.assertRaises(credits.NoRead) as direct:
            credits.standing(missing, MONDAY)
        self.assertEqual(str(planned.exception), str(direct.exception), 'the same refusal, word for word')
        self.assertIn('nothing spends until then', str(planned.exception))
        self.assertFalse((self.ve / assets_plan.REQUESTS_FILE).exists())

    def test_a_stale_held_unknown_or_edited_read_refuses_too(self):
        with self.assertRaisesRegex(SystemExit, 'more than 8 days ago'):
            self.plan(today=MONDAY + dt.timedelta(days=30))
        for change, said in (({'held': True}, 'held: true'), ({'credits': None}, 'credits null')):
            record = credits.from_read({**credit_read(), **change}, today=MONDAY)
            self.budget.write_text(json.dumps(record), encoding='utf-8')
            with self.assertRaisesRegex(SystemExit, said):
                self.plan()
        record = credits.from_read(credit_read(), today=MONDAY)
        record['caps']['higgsfield_credits'] = 9999
        self.budget.write_text(json.dumps(record), encoding='utf-8')
        with self.assertRaisesRegex(SystemExit, 'edited after it was pulled'):
            self.plan()

    def test_no_pool_placed_refuses_by_name(self):
        read = credit_read()
        read['credits']['pools'] = [p for p in read['credits']['pools'] if p['pool'] != 'higgsfield']
        self.budget.write_text(json.dumps(credits.from_read(read, today=MONDAY)), encoding='utf-8')
        with self.assertRaisesRegex(SystemExit, 'places no higgsfield pool'):
            self.plan()

    def test_a_plan_with_no_spend_reads_no_credits(self):
        self.wanted([{'asset_id': 'dust-layer', 'tool': 'hyperframes', 'depicts': 'metaphor', 'media': {'page': 'dust'}}])
        self.spec['objects'] = [o for o in self.spec['objects'] if o['obj'] != 'scene']
        doc = self.plan(budget_path=self.root / 'no-read.json')
        self.assertIsNone(doc['credit_read'])
        self.assertEqual(doc['totals']['estimated_credits'], {})

    def test_a_paid_request_is_not_ready_until_it_is_quoted_for_exactly_its_settings(self):
        r = self.request(self.plan(), 'cotton-push')
        self.assertFalse(r['ready'])
        self.assertIsNone(r['estimated_credits'])
        self.assertTrue(any('no estimate yet' in b and 'An estimate spends nothing.' in b for b in r['blocked_by']))
        self.assertEqual(r['estimate']['call'], 'estimate_video_cost')
        self.assertNotIn('medias', r['estimate']['arguments']['params'])
        self.quote(12)
        doc = self.plan()
        r = self.request(doc, 'cotton-push')
        self.assertTrue(r['ready'], r['blocked_by'])
        self.assertEqual(r['estimated_credits'], 12)
        self.assertEqual(doc['totals']['estimated_credits'], {'higgsfield_credits': 12})
        self.assertEqual(doc['credit_read']['providers']['higgsfield_credits'], {'cap': 50.0, 'used_or_reserved': 0, 'estimated': 12})
        self.assertEqual(doc['credit_read']['piece_budget']['higgsfield'], {'allowed': 40, 'recorded': 0, 'estimated': 12})
        self.assertIn("Krish's yes per generation", r['approval'])
        # The same quote does not stand once the prompt changes.
        self.wanted([{'asset_id': 'cotton-push', 'tool': 'higgsfield', 'job': 'motion_of_still', 'depicts': 'metaphor',
                      'prompt': 'a different movement', 'media': {'start_image': 'asset:cotton-still'}},
                     {'asset_id': 'dust-layer', 'tool': 'hyperframes', 'depicts': 'metaphor', 'media': {'page': 'dust'}}])
        r = self.request(self.plan(), 'cotton-push')
        self.assertTrue(any('was read for different settings' in b for b in r['blocked_by']))

    def test_over_the_weeks_cap_or_the_pieces_own_budget_nothing_is_planned(self):
        self.quote(60)
        with self.assertRaisesRegex(SystemExit, r'over the credit cap from Control Center: higgsfield_credits 0 used or '
                                                r'reserved \+ 60 estimated > 50 .* nothing was planned'):
            self.plan()
        self.quote(45)
        with self.assertRaisesRegex(SystemExit, r"over the piece's own budget: higgsfield 0 already recorded \+ 45 "
                                                r'estimated > 40'):
            self.plan()
        from velib import ledger
        self.quote(30)
        ledger.reserve('higgsfield_credits', 25, 'another-piece', 'a test', today=MONDAY, budget_path=self.budget)
        with self.assertRaisesRegex(SystemExit, r'higgsfield_credits 25 used or reserved \+ 30 estimated > 50'):
            self.plan()

    def test_each_kind_has_a_poll_limit_and_waiting_stops_on_failure_keeping_the_job(self):
        self.quote()
        doc = self.plan()
        clip, layer = self.request(doc, 'cotton-push')['poll'], self.request(doc, 'dust-layer')['poll']
        self.assertEqual((clip['call'], clip['arguments'], clip['max_wait_s'], clip['max_polls']),
                         ('jobs_wait', {'timeout_seconds': 15}, 1800, 120))
        self.assertEqual(layer['max_wait_s'], 900)
        self.assertNotEqual(clip['max_wait_s'], layer['max_wait_s'], 'the limit belongs to the kind')
        for poll in (clip, layer):
            self.assertIn('failed', poll['stop_at_once_on'])
            self.assertTrue(poll['keep_job_id'])
        self.assertIn('Never start the same job again', doc['poll_rules']['on_failure'])
        self.assertIn('job id', doc['poll_rules']['on_timeout'])
        for kind, body in assets_plan.jobs()['kinds'].items():
            self.assertGreater(body['poll']['max_wait_s'], 0, kind)

    def test_the_plan_is_bound_to_its_own_hash_and_the_module_calls_nothing(self):
        self.quote()
        doc = self.plan()
        self.assertEqual(doc['plan_sha256'], assets_plan.plan_hash(doc))
        self.assertEqual(self.plan()['plan_sha256'], doc['plan_sha256'], 'the same inputs make the same plan')
        text = (ROOT / 'scripts/velib/assets_plan.py').read_text(encoding='utf-8')
        for word in ('import urllib', 'import requests', 'import subprocess', 'import socket', 'http.client', 'os.system',
                     'api.muapi', 'heygen'):
            self.assertNotIn(word, text, f'the planner never reaches a network or starts a process ({word})')
        self.assertNotIn('muapi', json.dumps(assets_plan.jobs()))


def layer_receipt(file: Path, job_id='hyperframes:0123456789abcdef'):
    """The receipt scripts/quick-edit/hyperframes_film.py layer writes beside a layer, with made-up measurements."""
    Path(str(file) + '.receipt.json').write_text(json.dumps({
        'tool': 'hyperframes', 'sha256': assets_plan.sha256_file(file), 'words_found': 0, 'alpha_min': 0, 'alpha_max': 255,
        'asset': {'origin': 'generated', 'tool': 'hyperframes', 'job_id': job_id}}), encoding='utf-8')
    return job_id


class RecordTest(Piece):
    def setUp(self):
        super().setUp()
        self.quote(12)
        self.doc = self.plan()
        assets_plan.write_plan(self.doc, self.ve)
        (self.assets / 'generated').mkdir()
        self.clip = self.assets / 'generated' / 'cotton-push.mp4'
        self.clip.write_bytes(b'a made-up clip')
        self.layer = self.assets / 'generated' / 'dust-layer.mov'
        self.layer.write_bytes(b'a made-up layer')
        self.job = layer_receipt(self.layer)
        self.answers([
            {'asset_id': 'cotton-push', 'status': 'completed', 'job_id': 'job-123', 'url_or_path': 'https://example.invalid/x.mp4',
             'credits_used': 11, 'error': None, 'model': 'a-model', 'adjustments': {'duration': 5}},
            {'asset_id': 'dust-layer', 'status': 'completed', 'job_id': self.job, 'url_or_path': 'generated/dust-layer.mov',
             'credits_used': 0, 'error': None},
        ])
        self.added = []
        # No ffprobe reading of made-up bytes: the layer's receipt is what these tests are about.
        probe = mock.patch.object(ve_compile, '_pix_fmt', return_value=None)
        probe.start()
        self.addCleanup(probe.stop)

    def answers(self, rows):
        (self.ve / assets_plan.RESPONSES_FILE).write_text(json.dumps(rows), encoding='utf-8')

    def record(self, **kwargs):
        kwargs.setdefault('validate', lambda path: (json.loads(Path(path).read_text(encoding='utf-8')), []))
        kwargs.setdefault('add_credits', lambda *row: self.added.append(row))
        return assets_plan.record(self.spec_file, self.ve, assets_dir=self.assets, now='2026-11-16T10:00:00+00:00', **kwargs)

    def test_a_finished_answer_becomes_a_spec_asset_with_tool_job_and_sha256(self):
        doc = self.record()
        spec = json.loads(self.spec_file.read_text(encoding='utf-8'))
        asset = next(a for a in spec['assets'] if a['id'] == 'cotton-push')
        self.assertEqual({k: asset[k] for k in ('kind', 'origin', 'path', 'tool', 'job_id', 'credits', 'depicts', 'prompt_ref')},
                         {'kind': 'broll', 'origin': 'generated', 'path': 'generated/cotton-push.mp4', 'tool': 'higgsfield',
                          'job_id': 'job-123', 'credits': 11, 'depicts': 'metaphor',
                          'prompt_ref': 'assets.requests.json#cotton-push'})
        self.assertEqual(asset['sha256'], assets_plan.sha256_file(self.clip))
        self.assertEqual(ve_compile.generated_plate_problem(asset, 'scene_plate'), '', 'compile will draw it')
        layer = next(a for a in spec['assets'] if a['id'] == 'dust-layer')
        self.assertEqual(ve_compile.generated_plate_problem(layer, 'clip'), '')
        self.assertEqual(ve_compile.layer_receipt_problem(layer, self.layer), '')
        self.assertTrue(doc['spec_written'])
        self.assertEqual(doc['changed_by_provider'], [{'asset_id': 'cotton-push', 'adjustments': {'duration': 5}}])
        self.assertEqual(json.loads((self.ve / assets_plan.RECORDED_FILE).read_text(encoding='utf-8'))['plan_sha256'],
                         self.doc['plan_sha256'])
        # Planned again, both are recorded and nothing is asked for twice.
        self.spec = spec
        self.assertEqual(self.plan()['requests'], [])

    def test_the_generation_ledger_gets_one_line_a_job_and_never_the_same_line_twice(self):
        self.record()
        rows = [json.loads(line) for line in (self.ve / assets_plan.LEDGER_FILE).read_text(encoding='utf-8').splitlines()]
        self.assertEqual(len(rows), 2)
        paid = next(r for r in rows if r['asset_id'] == 'cotton-push')
        self.assertEqual({k: paid[k] for k in ('tool', 'job', 'model', 'job_id', 'status', 'provider', 'credits_estimated',
                                               'credits_used', 'path', 'plan_sha256')},
                         {'tool': 'higgsfield', 'job': 'motion_of_still', 'model': 'a-model', 'job_id': 'job-123',
                          'status': 'completed', 'provider': 'higgsfield_credits', 'credits_estimated': 12, 'credits_used': 11,
                          'path': 'generated/cotton-push.mp4', 'plan_sha256': self.doc['plan_sha256']})
        self.assertEqual(paid['sha256'], assets_plan.sha256_file(self.clip))
        self.assertEqual(len(self.added), 1, 'the piece ledger takes the paid job once; a free layer adds no credits')
        self.assertEqual(self.added[0][1:3], ('credits', 11))
        self.assertEqual(self.record()['ledger_lines'], 0)
        self.assertEqual(len((self.ve / assets_plan.LEDGER_FILE).read_text(encoding='utf-8').splitlines()), 2)
        self.assertEqual(len(self.added), 1)

    def test_a_failed_or_timed_out_paid_job_is_kept_with_its_job_id(self):
        self.answers([{'asset_id': 'cotton-push', 'status': 'timed_out', 'job_id': 'job-slow', 'url_or_path': None,
                       'credits_used': None, 'error': 'still running after 1800 s'},
                      {'asset_id': 'dust-layer', 'status': 'failed', 'job_id': None, 'url_or_path': None, 'credits_used': 0,
                       'error': 'the page draws words', 'used_fallback': True}])
        before = self.spec_file.read_text(encoding='utf-8')
        doc = self.record()
        self.assertEqual(self.spec_file.read_text(encoding='utf-8'), before, 'nothing finished, so the spec is as it was')
        self.assertEqual(doc['assets'], [])
        slow = next(u for u in doc['unfinished'] if u['asset_id'] == 'cotton-push')
        self.assertEqual((slow['status'], slow['job_id']), ('timed_out', 'job-slow'))
        self.assertIn('still_drift', slow['fallback'])
        rows = [json.loads(line) for line in (self.ve / assets_plan.LEDGER_FILE).read_text(encoding='utf-8').splitlines()]
        self.assertEqual({(r['asset_id'], r['status'], r['job_id']) for r in rows},
                         {('cotton-push', 'timed_out', 'job-slow'), ('dust-layer', 'failed', None)})
        self.assertIn('job-slow', '\n'.join(assets_plan.status(self.ve)))
        # When the slow job is found finished, the new answer is recorded and the job is charged once.
        self.answers([{'asset_id': 'cotton-push', 'status': 'completed', 'job_id': 'job-slow', 'url_or_path': 'x',
                       'credits_used': 12, 'error': None}])
        self.assertEqual(len(self.record()['assets']), 1)
        self.assertEqual([row[2] for row in self.added], [12])

    def test_a_timed_out_paid_job_without_its_job_id_is_refused(self):
        self.answers([{'asset_id': 'cotton-push', 'status': 'timed_out', 'job_id': None, 'error': 'cut off'}])
        with self.assertRaisesRegex(ValueError, 'a paid job that timed out keeps its job id'):
            self.record()

    def test_answers_that_do_not_fit_their_request_are_all_named_and_nothing_is_written(self):
        before = self.spec_file.read_text(encoding='utf-8')
        self.clip.unlink()
        self.answers([
            {'asset_id': 'cotton-push', 'status': 'completed', 'job_id': 'job-123', 'url_or_path': 'u', 'credits_used': 11},
            {'asset_id': 'dust-layer', 'status': 'completed', 'job_id': '', 'url_or_path': 'u', 'credits_used': 0,
             'sha256': 'f' * 64},
            {'asset_id': 'dust-layer', 'status': 'completed', 'job_id': 'again'},
            {'asset_id': 'nobody', 'status': 'completed'},
            {'asset_id': 'cotton-still', 'status': 'done'},
        ])
        with self.assertRaises(ValueError) as refused:
            self.record()
        said = str(refused.exception)
        for part in ('cotton-push: the result is not staged at generated/cotton-push.mp4 under the assets folder',
                     'dust-layer: a completed answer names its job_id',
                     'dust-layer: the staged file is not the one the answer describes',
                     'dust-layer: it is answered twice', "'nobody' is not a request in the plan"):
            self.assertIn(part, said)
        self.assertEqual(self.spec_file.read_text(encoding='utf-8'), before)
        self.assertFalse((self.ve / assets_plan.LEDGER_FILE).exists())
        self.assertFalse((self.ve / assets_plan.RECORDED_FILE).exists())

    def test_a_paid_answer_without_its_cost_or_a_file_of_the_wrong_kind_is_refused(self):
        self.answers([{'asset_id': 'cotton-push', 'status': 'completed', 'job_id': 'j', 'url_or_path': 'u'}])
        with self.assertRaisesRegex(ValueError, 'says what it cost in credits_used'):
            self.record()
        doc = copy.deepcopy(self.doc)
        self.request(doc, 'cotton-push')['result']['path'] = 'generated/cotton-push.txt'
        doc['plan_sha256'] = assets_plan.plan_hash(doc)
        (self.assets / 'generated' / 'cotton-push.txt').write_bytes(b'words')
        rows, problems = assets_plan.check_responses(
            doc, [{'asset_id': 'cotton-push', 'status': 'completed', 'job_id': 'j', 'url_or_path': 'u', 'credits_used': 1}],
            assets_dir=self.assets)
        self.assertTrue(any('is not a clip file' in p for p in problems))

    def test_a_layer_is_recorded_only_with_the_receipt_its_maker_wrote(self):
        Path(str(self.layer) + '.receipt.json').unlink()
        with self.assertRaisesRegex(ValueError, 'the layer has no receipt beside it'):
            self.record()
        layer_receipt(self.layer, job_id='hyperframes:another')
        with self.assertRaisesRegex(ValueError, 'names a different job'):
            self.record()

    def test_an_edited_plan_or_an_answer_to_a_blocked_request_is_refused(self):
        doc = json.loads((self.ve / assets_plan.REQUESTS_FILE).read_text(encoding='utf-8'))
        self.request(doc, 'cotton-push')['arguments']['params']['prompt'] = 'something else'
        (self.ve / assets_plan.REQUESTS_FILE).write_text(json.dumps(doc), encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'was edited after it was planned'):
            self.record()
        (self.ve / assets_plan.ESTIMATES_FILE).unlink()
        assets_plan.write_plan(self.plan(), self.ve)
        with self.assertRaisesRegex(ValueError, 'the plan marks this request blocked, so it was not to be run'):
            self.record()

    def test_a_spec_that_would_fail_its_schema_is_not_written_and_a_real_asset_is_never_replaced(self):
        before = self.spec_file.read_text(encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'would not pass its schema'):
            self.record(validate=lambda path: (None, ['SCHEMA assets.3.kind: no']))
        self.assertEqual(self.spec_file.read_text(encoding='utf-8'), before)
        self.assertFalse((self.ve / assets_plan.LEDGER_FILE).exists())
        self.assertEqual(list(self.piece.glob('.*assets-check*')), [], 'the trial copy is removed')
        with self.assertRaisesRegex(ValueError, 'never\\s+replaces a real one'):
            assets_plan.merge_assets(self.spec, [{'id': 'deepseek-xinjiang-recording', 'origin': 'generated'}])
        merged = assets_plan.merge_assets({'assets': [{'id': 'x', 'origin': 'generated', 'label': 'kept', 'tool': 'old'}]},
                                          [{'id': 'x', 'origin': 'generated', 'tool': 'new'}])
        self.assertEqual(merged['assets'], [{'id': 'x', 'origin': 'generated', 'tool': 'new', 'label': 'kept'}])

    @unittest.skipUnless(shutil.which('node') and (ROOT / 'node_modules' / 'typescript').is_dir(),
                         'the spec schema runs in node with the installed TypeScript')
    def test_the_recorded_assets_pass_the_specs_own_strict_schema(self):
        doc = assets_plan.record(self.spec_file, self.ve, assets_dir=self.assets, add_credits=lambda *row: None)
        self.assertTrue(doc['spec_written'], 'velib.lint.schema accepted the spec with both assets in it')

    def test_no_spec_writes_the_record_and_the_ledger_only(self):
        before = self.spec_file.read_text(encoding='utf-8')
        doc = self.record(write_spec=False)
        self.assertEqual(self.spec_file.read_text(encoding='utf-8'), before)
        self.assertFalse(doc['spec_written'])
        self.assertEqual(len(doc['assets']), 2)


class CommandTest(Piece):
    def run_ve(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err), mock.patch.object(sys, 'argv', ['ve', 'assets', *argv]):
            code = ve.main()
        return code, out.getvalue(), err.getvalue()

    def test_plan_writes_the_request_file_and_says_nothing_was_spent(self):
        self.quote(12)
        code, out, err = self.run_ve('plan', str(self.piece), '--assets-dir', str(self.assets), '--budget', str(self.budget))
        # The credit read is a week old on any real day, so the paid request is refused here unless the read is fresh.
        if code:
            self.assertIn('ve assets plan: ve: the credit read was pulled on', err)
            self.assertFalse((self.ve / assets_plan.REQUESTS_FILE).exists())
            self.budget.write_text(json.dumps(credits.from_read(credit_read())), encoding='utf-8')
            code, out, err = self.run_ve('plan', str(self.piece), '--assets-dir', str(self.assets), '--budget', str(self.budget))
        self.assertEqual(code, 0, err)
        doc = json.loads((self.ve / assets_plan.REQUESTS_FILE).read_text(encoding='utf-8'))
        self.assertEqual(doc['schema'], assets_plan.REQUESTS_SCHEMA)
        self.assertEqual(doc['spec_sha256'], assets_plan.sha256_file(self.spec_file))
        self.assertIn('change: duration_s from', out)
        self.assertIn('Nothing was generated, sent or spent.', out)
        self.assertIn('2 request(s), 2 ready, 0 blocked', out)
        code, out, _ = self.run_ve('status', str(self.piece))
        self.assertEqual(code, 0)
        self.assertIn('cotton-push: ready, not run', out)

    def test_plan_without_a_credit_read_exits_1_with_the_ledgers_words_and_writes_nothing(self):
        code, _out, err = self.run_ve('plan', str(self.piece), '--assets-dir', str(self.assets),
                                      '--budget', str(self.root / 'none.json'))
        self.assertEqual(code, 1)
        self.assertIn('no credit read from Control Center', err)
        self.assertFalse((self.ve / assets_plan.REQUESTS_FILE).exists())

    def test_plan_is_refused_until_the_standards_are_read_as_ve_brief_is(self):
        self.spec['publish_day'] = '2026-12-28'
        self.save_spec()
        with mock.patch.dict(os.environ, {'VE_GATES_OFFLINE': '1'}):
            code, _out, err = self.run_ve('plan', str(self.piece), '--assets-dir', str(self.assets), '--budget', str(self.budget))
        self.assertEqual(code, 1)
        self.assertIn('read the standards first', err)
        self.assertIn('nobody read the failure register', err)
        self.assertFalse((self.ve / assets_plan.REQUESTS_FILE).exists())

    def test_a_piece_with_no_slots_says_so(self):
        self.spec = json.loads((ROOT / 'fixtures/ve/my-test-19s/spec.json').read_text(encoding='utf-8'))
        self.save_spec()
        (self.ve / assets_plan.WANTED_FILE).unlink()
        code, out, _ = self.run_ve('plan', str(self.piece))
        self.assertEqual(code, 0)
        self.assertIn('no plate slots', out)
        self.assertFalse((self.ve / assets_plan.REQUESTS_FILE).exists())

    def test_record_dry_run_writes_nothing(self):
        self.wanted([{'asset_id': 'dust-layer', 'tool': 'hyperframes', 'depicts': 'metaphor', 'media': {'page': 'dust'}}])
        self.spec['objects'] = [o for o in self.spec['objects'] if o['obj'] != 'scene']
        self.save_spec()
        self.assertEqual(self.run_ve('plan', str(self.piece), '--assets-dir', str(self.assets))[0], 0)
        (self.ve / assets_plan.RESPONSES_FILE).write_text(json.dumps(
            [{'asset_id': 'dust-layer', 'status': 'completed', 'job_id': 'j', 'url_or_path': 'u', 'credits_used': 0}]), encoding='utf-8')
        code, out, err = self.run_ve('record', str(self.piece), '--assets-dir', str(self.assets), '--dry-run')
        self.assertEqual(code, 1)
        self.assertIn('the result is not staged at generated/dust-layer.mov', err)
        self.assertIn('nothing was written', out)
        self.assertFalse((self.ve / assets_plan.LEDGER_FILE).exists())


if __name__ == '__main__':
    unittest.main()
