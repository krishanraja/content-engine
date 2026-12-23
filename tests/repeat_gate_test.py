"""The repeat gate (scripts/repeat_gate.py, measures in scripts/repeat_checks.py, map in config/repeat-checks.json).

Ruling (Krish, 2026-12-07): the repeat gate stops an asset only when a deterministic check fails for a correction traced
to his own words; everything else is flagged, never stopped.

Its three outcomes (blocked, flagged, judged), the order the rows are read in (live, the floor's copy, else not checked and flagged),
the receipt bound to each asset's sha256, and every hand-off refusing a blocked or missing receipt: the carousel's
manifest draft, the post-pack cover step, the thumbnail verdict, ve readiness, the meme's delivery and the edition check.
Synthetic pictures drawn here, a stand-in for the engine's route; nothing reaches the network.
"""
from __future__ import annotations

import hashlib
import io
import json
import sys
import tempfile
import unittest
import unittest.mock
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT / 'scripts', ROOT / 'scripts' / 'post-pack', ROOT / 'scripts' / 'pages', ROOT / 'scripts' / 'quick-edit'):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))
import repeat_checks  # noqa: E402
import repeat_gate  # noqa: E402

CFG = repeat_checks.config()


def row(slug, linked='evidence', n=3):
    return {'venture': 'publication', 'slug': slug, 'week_start': '2026-11-30', 'evidence_count': n,
            'standard_ids': ['std-1'] if linked == 'evidence' else [], 'linked_by': linked,
            'how_to_check': 'Look at it at phone size.'}


def live(rows):
    calls = []

    def fetch(method, path, body=None):
        calls.append((method, path, body))
        if method == 'GET':
            return {'ok': True, 'venture': 'publication', 'week_start': '2026-11-30', 'rows': rows, 'history': []}
        return {'ok': True, 'written': len(body['runs'])}
    return fetch, calls


def down(*_a, **_k):
    raise OSError('the engine is unreachable')


class Cards(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix='repeat-gate-test-')
        cls.dir = Path(cls.tmp.name)
        cls.cards = repeat_gate._cards(cls.dir)
        cls.floor = cls.dir / 'floor-empty.json'
        cls.floor.write_text('{}', encoding='utf-8')

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def gate(self, name, rows, fmt='carousel', fetch=None, floor=None, extra=()):
        fetch, calls = (fetch, None) if fetch else live(rows)
        receipt = self.dir / f'r-{name}-{fmt}' / 'repeat-gate.json'
        out = io.StringIO()
        with redirect_stdout(out):
            code = repeat_gate.main(['--format', fmt, '--piece', 'p1', '--files', str(self.cards[name]), '--receipt',
                                     str(receipt), *extra], fetch=fetch, floor_path=floor or self.floor)
        return code, json.loads(receipt.read_text()) if receipt.is_file() else None, calls, out.getvalue()


class TheThreeOutcomes(Cards):
    def test_a_deterministic_fail_traced_to_his_words_blocks(self):
        code, receipt, calls, said = self.gate('blurred', [row('graphics.clarity')])
        self.assertEqual(code, 1)
        self.assertEqual(receipt['blocked'], ['graphics.clarity'])
        s = receipt['slugs'][0]
        self.assertEqual((s['mode'], s['verdict'], s['blocked']), ('deterministic', 'fail', True))
        self.assertIn('sharpness', s['detail'])
        self.assertIn('BLOCKED', said)
        posted = [c for c in calls if c[0] == 'POST']
        self.assertEqual(len(posted), 1, 'the run is logged once')
        self.assertEqual(posted[0][2]['runs'][0]['blocked'], True)

    def test_a_deterministic_fail_linked_by_layer_or_none_is_flagged_not_stopped(self):
        for linked in ('layer', 'none'):
            code, receipt, _, _ = self.gate('off_palette', [row('graphics.consistent_tokens', linked)])
            self.assertEqual(code, 0, linked)
            s = receipt['slugs'][0]
            self.assertEqual((s['mode'], s['verdict'], s['blocked']), ('deterministic', 'flagged', False))
            self.assertTrue(receipt['passed'])
            self.assertEqual(len(receipt['flags']), 1)

    def test_no_check_goes_to_the_critic_or_is_flagged(self):
        code, receipt, _, _ = self.gate('clean', [row('graphics.motion_design')], fmt='short_video')
        self.assertEqual(code, 0)
        s = receipt['slugs'][0]
        self.assertEqual((s['mode'], s['verdict']), ('judge', 'pending'))
        card = (self.dir / 'r-clean-short_video' / 'repeat-judge.md').read_text()
        self.assertIn('graphics.motion_design', card)
        self.assertIn('Look at it at phone size.', card)
        self.assertIn('ve-critic', card)
        code, receipt, _, _ = self.gate('clean', [row('tone.sounds_like_him')], fmt='edition')
        self.assertEqual((receipt['slugs'][0]['mode'], receipt['slugs'][0]['verdict']), ('flag', 'flagged'))

    def test_a_correction_with_no_map_entry_is_still_checked(self):
        code, receipt, _, _ = self.gate('clean', [row('graphics.never_seen_before')])
        self.assertEqual(code, 0)
        s = receipt['slugs'][0]
        self.assertEqual((s['configured'], s['mode']), (False, 'judge'))

    def test_a_clean_card_passes_every_mapped_check(self):
        code, receipt, _, _ = self.gate('clean', [row('graphics.clarity'), row('production.polished_finish')])
        self.assertEqual(code, 0)
        self.assertEqual({s['slug']: s['verdict'] for s in receipt['slugs']},
                         {'graphics.clarity': 'pass', 'production.polished_finish': 'pass'})

    def test_a_check_that_cannot_run_is_never_a_pass(self):
        # A cut with no ve qc report: captions are unmeasured, so the critic answers it; never a pass.
        video = self.dir / 'cut.mp4'
        video.write_bytes(b'bytes standing in for a cut')
        receipt = repeat_gate.run_gate('short_video', 'publication', 'p1', [video], [row('graphics.clean_subtitles')], cfg=CFG)
        self.assertEqual((receipt['slugs'][0]['mode'], receipt['slugs'][0]['verdict']), ('judge', 'pending'))

    def test_an_edition_reads_only_the_copy_corrections(self):
        text = self.dir / 'edition.txt'
        text.write_text('Plain words.', encoding='utf-8')
        receipt = repeat_gate.run_gate('edition', 'publication', 'e1', [text], [row('graphics.clarity'), row('tone.no_hype')],
                                       cfg=CFG, ctx_extra={'kill': lambda t: ['"revolutionary" is on the kill list']})
        self.assertEqual([s['slug'] for s in receipt['slugs']], ['tone.no_hype'])
        self.assertTrue(receipt['slugs'][0]['blocked'])


class TheRowsAndTheReceipt(Cards):
    def test_live_first_then_the_floors_copy_then_not_checked(self):
        floor = self.dir / 'floor-with-repeats.json'
        floor.write_text(json.dumps({'repeats': {'week_start': '2026-11-30', 'rows': [row('graphics.clarity')]}}))
        code, receipt, _, said = self.gate('blurred', [], fetch=down, floor=floor)
        self.assertEqual((code, receipt['source']), (1, 'fallback'))
        self.assertIn('the live list was not reachable', said)
        self.assertIn('not logged', said, 'a failed log is said, and never fails the hand-off')
        code, receipt, _, said = self.gate('clean', [], fetch=down)
        # Ruling (Krish, 2026-12-07): an unread list is flagged, never a stop and never a pass of any correction.
        self.assertEqual(code, 3)
        self.assertTrue(receipt['unread'])
        self.assertEqual((receipt['slugs'], receipt['blocked']), ([], []))
        self.assertIn('NOT CHECKED', said)
        problems, flags = repeat_gate.handoff_problems(receipt, [hashlib.sha256(self.cards['clean'].read_bytes()).hexdigest()])
        self.assertEqual(problems, [], 'an unread list never stops the hand-off')
        self.assertTrue(any('not checked against his repeated corrections' in f for f in flags), 'it is shown as a flag')

    def test_the_receipt_binds_each_assets_sha256(self):
        code, receipt, _, _ = self.gate('clean', [row('graphics.clarity')])
        sha = hashlib.sha256(self.cards['clean'].read_bytes()).hexdigest()
        self.assertEqual(receipt['assets'], [{'file': 'clean.png', 'sha256': sha}])
        self.assertEqual(receipt['slugs'][0]['assets'][0]['sha256'], sha)
        self.assertEqual(repeat_gate.handoff_problems(receipt, [sha]), ([], []))
        other = hashlib.sha256(self.cards['blurred'].read_bytes()).hexdigest()
        self.assertIn('other bytes', repeat_gate.handoff_problems(receipt, [other])[0][0])

    def test_no_live_read_without_a_key_and_no_network_in_the_measures(self):
        with unittest.mock.patch.dict('os.environ', {}, clear=True):
            with self.assertRaises(repeat_gate.RowsUnreadable):
                repeat_gate.load_rows('publication', floor_path=self.floor)

    def test_the_map_is_whole_and_says_what_has_no_check(self):
        problems, notes = repeat_gate.check(CFG, [row('graphics.never_seen_before')])
        self.assertEqual(problems, [])
        self.assertTrue(any('graphics.motion_design' in n for n in notes))
        self.assertTrue(any('graphics.never_seen_before' in n for n in notes))
        broken = json.loads(json.dumps(CFG))
        broken['slugs']['graphics.clarity']['checks'].append('vibes')
        self.assertTrue(any('vibes' in p for p in repeat_gate.check(broken)[0]))

    def test_the_self_test_passes(self):
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(repeat_gate.main(['--self-test']), 0, out.getvalue())


class EveryHandOffRefuses(Cards):
    """A blocked receipt refuses at every hand-off whatever the date; from the gate's start date a missing one does."""

    def blocked(self, folder, fmt='carousel', name='blurred'):
        receipt = repeat_gate.run_gate(fmt, 'publication', 'p1', [self.cards[name]], [row('graphics.clarity')], cfg=CFG)
        self.assertTrue(receipt['blocked'])
        out = Path(folder) / 'repeat-gate.json'
        repeat_gate.write_receipt(receipt, out, CFG)
        return out

    def test_the_manifest_draft(self):
        import piece_manifest
        sha = hashlib.sha256(self.cards['blurred'].read_bytes()).hexdigest()
        spec = {'piece_id': '11111111-2222-4333-8444-555555555555', 'qa': {'state': 'passed', 'checked_at': '2026-12-09T07:00:00Z'},
                'assets': [{'name': 'square_cover', 'drive_id': 'a' * 25, 'sha256': sha}],
                'channels': {'instagram': {'words': 'w', 'alt_text': None, 'assets': ['square_cover']}}}
        with self.assertRaisesRegex(piece_manifest.ManifestError, 'no repeat gate receipt'):
            piece_manifest.draft(spec)
        with tempfile.TemporaryDirectory() as tmp:
            spec['repeat_gate'] = str(self.blocked(tmp))
            with self.assertRaisesRegex(piece_manifest.ManifestError, 'the repeat gate stopped it'):
                piece_manifest.draft(spec)
            # Before the start date a missing receipt passes, a blocked one never does.
            spec['qa']['checked_at'] = '2026-11-30T07:00:00Z'
            with self.assertRaisesRegex(piece_manifest.ManifestError, 'the repeat gate stopped it'):
                piece_manifest.draft(spec)
            del spec['repeat_gate']
            self.assertEqual(piece_manifest.draft(spec)['piece_id'], spec['piece_id'])
            # A passing receipt for these bytes, from the start date: approvable, the flag printed beside it.
            spec['qa']['checked_at'] = '2026-12-09T07:00:00Z'
            ok = repeat_gate.run_gate('cover', 'publication', 'p1', [self.cards['blurred']], [row('graphics.clarity', 'layer')], cfg=CFG)
            spec['repeat_gate'] = ok
            self.assertEqual(piece_manifest.draft(spec)['piece_id'], spec['piece_id'])
            self.assertEqual(len(piece_manifest.repeat_problems(spec)[1]), 1)

    def test_the_post_pack_cover_step(self):
        import build
        from covers import cover_outputs
        with tempfile.TemporaryDirectory() as tmp:
            covers = Path(tmp) / 'covers.json'
            covers.write_text('{}')
            name = cover_outputs.OUTPUTS['youtube'][0]
            (Path(tmp) / name).write_bytes(self.cards['blurred'].read_bytes())
            with self.assertRaisesRegex(build.PackError, 'no repeat gate receipt'):
                build.cover_repeat_gate_or_refuse(covers, '2026-12-09')
            build.cover_repeat_gate_or_refuse(covers, '2026-11-30')   # before the start date: not bound
            self.blocked(tmp, 'cover')
            for day in ('2026-11-30', '2026-12-09'):
                with self.assertRaisesRegex(build.PackError, 'the repeat gate stopped it'):
                    build.cover_repeat_gate_or_refuse(covers, day)

    def test_the_same_picture_does_not_let_another_check_clear_the_covers(self):
        import build
        from covers import cover_outputs
        with tempfile.TemporaryDirectory() as tmp:
            covers = Path(tmp) / 'covers.json'
            covers.write_text(json.dumps({'piece_id': 'p1'}))
            file = covers.parent / cover_outputs.OUTPUTS['youtube'][0]
            file.write_bytes(self.cards['clean'].read_bytes())
            receipt = covers.with_name('repeat-gate.json')
            good = repeat_gate.run_gate('cover', 'publication', 'p1', [file], [row('graphics.clarity')])
            receipt.write_text(json.dumps(good))
            build.cover_repeat_gate_or_refuse(covers, '2026-12-21')
            slug = good['slugs'][0]
            asset = slug['assets'][0]
            for wrong in (dict(asset, blocked=True), dict(asset, verdict='pass', checks=[]),
                          dict(asset, checks=[None]), dict(asset, checks=[dict(check='blur', result='fail', detail='wrong')])):
                receipt.write_text(json.dumps(dict(good, slugs=[dict(slug, assets=[wrong])])))
                with self.assertRaises(build.PackError):
                    build.cover_repeat_gate_or_refuse(covers, '2026-12-21')
            receipt.write_text(json.dumps(dict(good, slugs=[dict(slug, assets=[dict(asset, blocked=True)])])))
            with self.assertRaises(build.PackError):
                build.cover_repeat_gate_or_refuse(covers, '2026-10-01')
            for field, value in [('piece', 'p2'), ('format', 'carousel'), ('venture', 'somewhere_else'),
                                 ('made_by', 'another_checker'), ('assets', good['assets'] * 2),
                                 ('assets', [dict(good['assets'][0], file='other.jpg')]), ('assets', [None]),
                                 ('slugs', [dict(good['slugs'][0], blocked=True)]),
                                 ('slugs', [dict(good['slugs'][0], assets=[])]),
                                 ('flags', 'broken'), ('passed', 1)]:
                with self.subTest(field=field, value=value):
                    receipt.write_text(json.dumps({**good, field: value}))
                    with self.assertRaises(build.PackError):
                        build.cover_repeat_gate_or_refuse(covers, '2026-12-21')
            for malformed in ('[]', '{"schema":"repeat-gate/1","assets":[null]}', '{"piece":"a","piece":"p1"}'):
                receipt.write_text(malformed)
                with self.assertRaises(build.PackError):
                    build.cover_repeat_gate_or_refuse(covers, '2026-12-21')

    def test_the_thumbnail_verdict(self):
        import thumb_options
        record = {'options': [{'id': 'a', 'files': [{'file': 'blurred.png',
                                                     'sha256': hashlib.sha256(self.cards['blurred'].read_bytes()).hexdigest()}]}]}
        with tempfile.TemporaryDirectory() as tmp:
            self.assertIn('no repeat gate receipt', thumb_options.repeat_problems(Path(tmp), record)[0][0])
            self.blocked(tmp, 'thumbnail')
            self.assertIn('the repeat gate stopped it', thumb_options.repeat_problems(Path(tmp), record)[0][0])

    def test_ve_readiness(self):
        from velib import packet
        digest = hashlib.sha256(self.cards['blurred'].read_bytes()).hexdigest()
        with tempfile.TemporaryDirectory() as tmp:
            problems, _ = packet.repeat_state({'publish_day': '2026-12-09'}, 'short', tmp, digest)
            self.assertIn('no repeat gate receipt', problems[0])
            self.assertEqual(packet.repeat_state({'publish_day': '2026-11-30'}, 'short', tmp, digest), ([], []))
            receipt = repeat_gate.run_gate('short_video', 'publication', 'p1', [self.cards['blurred']],
                                           [row('graphics.motion_design')], cfg=CFG)
            receipt['blocked'], receipt['passed'] = ['graphics.motion_design'], False
            receipt['slugs'][0]['blocked'] = True
            repeat_gate.write_receipt(receipt, packet.repeat_receipt_path(tmp, 'short'), CFG)
            self.assertTrue((Path(tmp) / 'repeat-judge.short.md').is_file(), 'one critic card a cut')
            for day in ('2026-11-30', '2026-12-09'):
                problems, _ = packet.repeat_state({'publish_day': day}, 'short', tmp, digest)
                self.assertIn('the repeat gate stopped it', problems[0])

    def test_the_meme_delivery(self):
        import quality
        digest = hashlib.sha256(self.cards['blurred'].read_bytes()).hexdigest()
        report = {'video_sha256': digest}
        with tempfile.TemporaryDirectory() as tmp:
            after = '3 Posts/2026-12-09 Wed off.day - X/3 Video/clip.mp4'
            before = '3 Posts/2026-11-30 Mon off.day - X/3 Video/clip.mp4'
            self.assertIn('no repeat gate receipt', quality.meme_repeat_problems(report, tmp, after)[0])
            self.assertEqual(quality.meme_repeat_problems(report, tmp, before), [])
            self.blocked(tmp, 'meme')
            self.assertIn('the repeat gate stopped it', quality.meme_repeat_problems(report, tmp, before)[0])

    def test_the_edition_check(self):
        sys.path.insert(0, str(ROOT / 'scripts' / 'edition'))
        import edition
        with tempfile.TemporaryDirectory() as tmp:
            draft = Path(tmp) / 'edition.json'
            draft.write_text('{}')
            self.assertEqual(edition.repeat_gate_check(draft, {'edition_date': '2026-11-28'}, gate=lambda argv: self.fail('not bound')), ([], []))

            def gate(argv):
                receipt = repeat_gate.run_gate('edition', 'publication', 'e1', [draft], [row('tone.no_hype')], cfg=CFG,
                                               ctx_extra={'kill': lambda t: ['"game-changing" is on the kill list']})
                repeat_gate.write_receipt(receipt, Path(argv[argv.index('--receipt') + 1]), CFG)
                return 1
            problems, _ = edition.repeat_gate_check(draft, {'edition_date': '2026-12-12'}, gate=gate)
            self.assertIn('the repeat gate stopped it', problems[0])
            problems, _ = edition.repeat_gate_check(draft, {'edition_date': '2026-12-12'}, gate=lambda argv: 2)
            self.assertTrue(problems, 'a gate that did not run leaves no passing receipt, so the edition holds')

    def test_judge_assets_reports_beside_the_panel_and_never_sends_it(self):
        import judge_assets
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, 'card.png').write_bytes(self.cards['blurred'].read_bytes())
            self.blocked(tmp)
            request = {'format': 'carousel', 'words': 'w', 'assets': [{'name': 'card', 'file': 'card.png'}], 'layout': {'files': []}}
            body = judge_assets.body_of(request, Path(tmp))
            self.assertNotIn('repeat', json.dumps(body))
            found = judge_assets.repeat_checks(request, Path(tmp))
            self.assertEqual((found['blocked'], found['bound'], found['findings'][0]['verdict']), (True, True, 'fail'))


class TheRulingIsWritten(unittest.TestCase):
    def test_the_floor_names_both_rulings(self):
        text = (ROOT / 'scripts' / 'floor.py').read_text(encoding='utf-8')
        self.assertIn('repeat gate', text)
        self.assertIn('2026-12-07', text)

    def test_the_guard_is_registered(self):
        failures = json.loads((ROOT / 'config' / 'failures.json').read_text())['failures']
        entry = next(f for f in failures if f['id'] == 'corrections-repeated-to-krish')
        self.assertEqual(entry['status'], 'guarded')
        self.assertTrue(any(g['file'] == 'scripts/repeat_gate.py' for g in entry['guards']))


if __name__ == '__main__':
    unittest.main()
