"""piece_manifest.py offday: the draft and the captions receipt of an approved off-day post, written beside its finished
files. Every idea, id, address and file here is made up, and nothing reaches a network."""
import contextlib
import datetime as dt
import hashlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock
import urllib.parse

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts' / 'post-pack'))
import channel_captions as cc  # noqa: E402
import making  # noqa: E402
import offday_pending  # noqa: E402
import piece_manifest as pm  # noqa: E402
import send  # noqa: E402
import voice_gate  # noqa: E402

WEEK, CLAIM = '2026-11-09', 'The made-up lamp turns itself off.'
sha = lambda b: hashlib.sha256(b).hexdigest()
NOT_THERE = (404, json.dumps({'ok': False, 'error': {'code': 'library_file_not_found'}}))
PASSES = lambda *a, **k: (200, json.dumps({'ok': True, 'checked': True, 'hard': []}))


class Post:
    """One approved option, its finished files and every record the command reads."""

    def __init__(self, tmp, option=None, files=('meme',), item='off-tue-lamp', named=None, checked='2026-11-06T07:00:00Z'):
        self.base, self.item = Path(tmp), item
        raw = {'id': 'lamp', 'kind': 'meme', 'format': 'Meme, 4:5', 'source': {'label': 'Made up', 'url': 'https://example.com/lamp'}, 'copy': 'Made-up copy.', 'hook': 'A lamp', **(option or {})}
        self.ideas = {'week_start': WEEK, 'offdays': {'tue': [raw, {**raw, 'id': 'other', 'copy': 'Another.'}]}}
        shown = offday_pending.offdays_of(self.ideas)['tue'][0]
        press = {'verdict': 'approve', 'words': None, 'at': '2026-11-05T10:00:00Z'}
        self.body = {'use': 'offday', 'week': WEEK, 'day': 'tue', 'option_id': 'lamp', 'idea': {**press, 'sha256': shown['idea_sha256']},
                     **({'direction': {**press, 'sha256': shown['direction_sha256']}} if shown.get('direction') else {})}
        self.queue = {'documents': [{'id': item, 'updated_by': 'Krish', 'body': self.body}]}
        self.folder = self.base / '2026-11-10 Tue off.day - A lamp'
        (self.folder / '4 Social').mkdir(parents=True)
        piece, assets = pm.offday_record_id(WEEK, item, raw), []
        for name in files:
            (self.folder / '4 Social' / f'{name}.png').write_bytes(f'made-up bytes of {name}'.encode())
            assets.append({'name': name, 'drive_id': f'MadeUpDriveFile-{name}', 'sha256': sha(f'made-up bytes of {name}'.encode()), 'file': f'4 Social/{name}.png'})
        spec = {'piece_id': piece, 'qa': {'state': 'passed', 'checked_at': checked}, 'assets': assets}
        facts = {'piece_id': piece, 'item': named or item, 'idea': 'Made up', 'claim': CLAIM, 'channels': {c: {'format': 'image', 'assets': list(files)} for c in ('x', 'instagram')}}
        said = {c: {'words': CLAIM + ' Nobody has to get up.', 'title': ''} for c in facts['channels']}
        review = {c: {'would_send': True, 'receiver': 'a made-up reader', 'why': 'It is useful.'} for c in facts['channels']}
        self.spec, self.receipt = cc.record(facts, said, review, spec, PASSES, 'made-up-key')
        self.spec['repeat_gate'] = [{'schema': 'repeat-gate/1', 'passed': True, 'blocked': [], 'flags': [], 'slugs': [], 'assets': [{'sha256': a['sha256']} for a in assets]}]

    def carousel(self, **change):
        shas = [a['sha256'] for a in self.spec['assets']]
        self.spec['carousel_receipt'] = 'carousel-receipt.json'
        (self.base / 'carousel-receipt.json').write_text(json.dumps({'schema': 'carousel-receipt/1', 'passed': True, 'problems': [], 'made_by': 'carousel_make', 'set': 'piece',
            'deck_sha256': 'd' * 64, 'first_slide_sha256': shas[0], 'slides': [{'sha256': s} for s in shas], **change}), encoding='utf-8')
        return self

    def run(self, *extra, voice=0):
        for name, value in (('spec', self.spec), ('queue', self.queue), ('ideas', self.ideas), ('captions', self.receipt)):
            (self.base / f'{name}.json').write_text(json.dumps(value), encoding='utf-8')
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.object(voice_gate, 'run', return_value=voice), contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = pm.main(['offday', str(self.base / 'spec.json'), '--week', WEEK, '--item', self.item, '--queue', str(self.base / 'queue.json'),
                            '--ideas', str(self.base / 'ideas.json'), '--folder', str(self.folder), *extra])
        return code, out.getvalue() + err.getvalue()

    def made(self):
        return {p.name: p.read_bytes() for p in (self.folder / '0 Publish').glob('*')} if (self.folder / '0 Publish').is_dir() else {}


class Offday(unittest.TestCase):
    def setUp(self):
        held = tempfile.TemporaryDirectory()
        self.addCleanup(held.cleanup)
        self.tmp, self.n = Path(held.name).resolve(), 0

    def post(self, **k):
        self.n += 1
        (self.tmp / str(self.n)).mkdir()
        return Post(self.tmp / str(self.n), **k)

    def refused(self, post, why, *extra, voice=0, code=1):
        got, said = post.run(*extra, voice=voice)
        self.assertEqual((got, post.made()), (code, {}), said)
        self.assertIn(why, said)

    def test_it_writes_both_records_bound_to_the_option_his_approval_and_every_file(self):
        p = self.post()
        code, said = p.run()
        self.assertEqual(code, 0, said)
        self.assertIn('Nothing was sent', said)
        made = p.made()
        self.assertEqual(set(made), {'manifest.draft.json', 'captions.json'})
        self.assertEqual(pm.problems(json.loads(made['manifest.draft.json']), draft=True), [])
        receipt = json.loads(made['captions.json'])
        when = receipt['offday'].pop('recorded_at')
        self.assertTrue(pm.checked_time(when))
        self.assertEqual(receipt['offday'], {'week': WEEK, 'item': 'off-tue-lamp', 'option_id': 'lamp', 'idea_sha256': p.body['idea']['sha256'], 'approved_at': '2026-11-05T10:00:00Z',
                                             'draft_sha256': sha(made['manifest.draft.json']), 'files': {'meme': p.spec['assets'][0]['sha256']}})
        self.assertEqual({k: v for k, v in receipt.items() if k != 'offday'}, p.receipt)
        # Written again after a change, the post keeps the time it was first recorded.
        p.spec['qa']['checked_at'] = '2026-11-06T08:00:00Z'
        self.assertEqual(p.run()[0], 0)
        again = json.loads(p.made()['captions.json'])['offday']
        self.assertEqual(again['recorded_at'], when)
        self.assertEqual(again['draft_sha256'], sha(p.made()['manifest.draft.json']))

    def test_the_words_may_name_the_post_by_its_item_which_a_move_never_changes(self):
        self.assertEqual(self.post(named='engine:2026-11-02:lamp').run()[0], 0)
        self.refused(self.post(named='engine:2026-11-02:other'), 'for another post')

    def test_it_refuses_an_option_he_has_not_approved_as_it_reads_now(self):
        p = self.post()
        p.queue['documents'][0]['updated_by'] = 'Claude'
        self.refused(p, 'no answer from Krish')
        p = self.post()
        p.queue['documents'] = []
        self.refused(p, 'no answer from Krish')
        for verdict in ('improve', 'reject', None):
            p = self.post()
            p.body['idea']['verdict'] = verdict
            self.refused(p, 'has not approved the idea')
        p = self.post()
        p.ideas['offdays']['tue'][0]['copy'] = 'Changed copy.'
        self.refused(p, 'changed since Krish approved it')
        look = {'direction': {'look': 'A dark room'}}
        self.assertEqual(self.post(option=look).run()[0], 0)
        p = self.post(option=look)
        del p.body['direction']
        self.refused(p, 'has not approved the visual direction')
        p = self.post()
        p.ideas['offdays']['tue'][0]['id'] = 'another'
        self.refused(p, 'holds no option lamp')

    def test_it_files_an_option_the_growth_repository_offered_from_the_file_it_offered_it_with(self):
        source, pitch = {'label': 'Source', 'url': 'https://example.com/lamp'}, {'see': 'A lamp', 'lands': 'It is dark'}
        one = {'schema': 'growth-offdays/1', 'week_of': WEEK, 'days': {'2026-11-10': [{'concept_id': 'lamp', 'lane': 'meme', 'formats': ['instagram:image'],
               'source_url': source['url'], 'draft': 'Made-up copy.', 'hook': 'A lamp', 'pitch': pitch, 'needs': [], 'ready': True, 'inspiration': 'any shape'}]}}
        two = {'schema': 'growth-offdays/2', 'week': WEEK, 'options': [{'id': 'lamp', 'day': 'tue', 'copy': 'Made-up copy.', 'hook': 'A lamp', 'pitch': pitch, 'source': source, 'lane': 'meme', 'format': 'Meme'}]}
        for offered in (one, two):
            p = self.post(option={'pitch': pitch})
            p.ideas = offered
            code, said = p.run()
            self.assertEqual(code, 0, said)
            self.assertEqual(json.loads(p.made()['captions.json'])['offday']['idea_sha256'], p.body['idea']['sha256'])
            p = self.post(option={'pitch': pitch, 'copy': 'Other copy.'})
            p.ideas = offered
            self.refused(p, 'changed since Krish approved it')
            p = self.post(item='off-tue-other')
            p.ideas = offered
            self.refused(p, 'holds no option other')

    def test_it_refuses_a_missing_or_failing_receipt(self):
        def words(p): p.spec['channels']['x']['words'] += ' More.'
        def line(p):
            p.spec['channels']['instagram']['words'] = CLAIM
            p.receipt['channels']['instagram']['words_sha256'] = sha(CLAIM.encode())
        changes = [(lambda p: p.receipt.update(schema='x'), 'no receipt'), (lambda p: p.receipt['checks'].remove('voice'), 'checks passed: voice'), (lambda p: p.receipt.pop('claim'), 'names no claim'),
                   (lambda p: p.receipt.update(claim='Something else'), 'do not carry the claim'), (lambda p: p.receipt.update(piece_id='x'), 'for another post'), (words, 'not the ones the captions step checked'),
                   (line, 'missing their subscribe line'), (lambda p: p.receipt['channels'].pop('x'), 'other channels'), (lambda p: p.receipt['channels']['x']['review'].update(would_send=False), 'no passing blind review'),
                   (lambda p: p.spec['qa'].update(state='held'), 'held, not passed'), (lambda p: p.spec.update(piece_id='1' * 8), 'for another post')]
        for change, why in changes:
            p = self.post()
            change(p)
            with self.subTest(why):
                self.refused(p, why)
        self.refused(self.post(), 'breaks the voice rules', voice=1)
        self.refused(self.post(), 'could not be asked', voice=2, code=2)
        # Every file needs its passing repeat gate receipt, even when SPEC says it was checked before the gate began.
        for checked in ('2026-11-06T07:00:00Z', '2026-12-09T07:00:00Z'):
            for receipt in (None, [], [{'schema': 'repeat-gate/1', 'passed': False, 'blocked': []}], [{'schema': 'repeat-gate/1', 'passed': True, 'blocked': [], 'assets': [{'sha256': 'f' * 64}]}]):
                p = self.post(checked=checked)
                p.spec['repeat_gate'] = receipt
                self.refused(p, 'repeat gate')

    def test_it_refuses_a_file_that_moved_or_is_not_there(self):
        p = self.post()
        (p.folder / '4 Social' / 'meme.png').write_bytes(b'new bytes')
        self.refused(p, 'has changed since SPEC was written')
        for given in (None, '4 Social/none.png', '../spec.json'):
            p = self.post()
            p.spec['assets'][0]['file'] = given
            self.refused(p, 'no file there')
        p = self.post(files=('snackable_video', 'vertical_cover'))
        for e in p.spec['channels'].values():
            e.update(assets=['snackable_video'], cover={'asset': 'vertical_cover', 'sha256': p.spec['assets'][1]['sha256'], 'cover_offset_ms': 1})
        self.refused(p, '3 Video folder')
        video = p.folder / '3 Video' / 'cut.mp4'
        video.parent.mkdir()
        video.write_bytes(b'made-up bytes of snackable_video')
        p.spec['assets'][0]['file'] = '3 Video/cut.mp4'
        self.refused(p, 'video validation receipt is missing')

    def test_it_never_writes_over_a_sealed_record_and_only_writes_in_the_posts_own_folder(self):
        p = self.post()
        (p.folder / '0 Publish').mkdir()
        (p.folder / '0 Publish' / 'manifest.json').write_text('sealed', encoding='utf-8')
        code, said = p.run()
        self.assertEqual((code, p.made()), (1, {'manifest.json': b'sealed'}))
        self.assertIn('never written over', said)
        for name in ('2026-11-12 Thu off.day - A lamp', 'anything'):
            p = self.post()
            p.folder = p.folder.rename(p.base / name)
            self.refused(p, "the post's own folder")

    def test_a_carousel_needs_its_passing_receipt_and_may_name_the_past_piece_it_comes_from(self):
        slides, option = [f'carousel_slide_{n}' for n in range(1, 5)], {'kind': 'explainer', 'format': 'Carousel'}
        past = 'https://makeyourmindup.ai/p/made-up'
        p = self.post(files=slides, option=option).carousel()
        self.assertEqual(p.run('--repurposes', past)[0], 0)
        bound = json.loads(p.made()['captions.json'])['offday']
        self.assertEqual((bound['repurposes'], bound['carousel_receipt_sha256']), (past, sha((p.base / 'carousel-receipt.json').read_bytes())))
        self.refused(self.post(files=slides, option=option), 'not approvable')
        self.refused(self.post(files=slides, option=option).carousel(passed=False), 'not approvable')
        for address in (past + '?utm_source=a', past + '#a', 'http://makeyourmindup.ai/p/a', 'https://makeyourmindup.ai'):
            self.refused(self.post(files=slides, option=option).carousel(), 'own https address', '--repurposes', address)
        self.refused(self.post(files=slides, option={**option, 'repurposes': past}).carousel(), 'another past piece', '--repurposes', past + '-2')
        self.refused(self.post(files=slides, option={**option, 'set': 'simple-advice'}).carousel(), 'is about practical_move', '--repurposes', past)
        self.refused(self.post(), 'only for a carousel', '--repurposes', past)

    def test_a_voiceover_may_name_its_subject_when_its_option_does_not(self):
        voiceover = {'kind': 'voiceover', 'format': 'Voiceover short'}
        p = self.post(option=voiceover)
        self.assertEqual(p.run('--subject', 'practical_move')[0], 0)
        self.assertEqual(json.loads(p.made()['captions.json'])['offday']['subject'], 'practical_move')
        self.refused(self.post(option={**voiceover, 'subject': 'good_news'}), 'is about good_news', '--subject', 'practical_move')
        self.refused(self.post(), 'only for a voiceover', '--subject', 'practical_move')

    def test_an_explainer_may_say_it_gives_the_reader_one_thing_to_do_and_nothing_else(self):
        # Ruling (Krish, 2026-12-27): "Count explainers". He was not asked about how-tos and quizzes.
        slides, option = [f'carousel_slide_{n}' for n in range(1, 5)], {'kind': 'explainer', 'format': 'Carousel'}
        p = self.post(files=slides, option=option).carousel()
        self.assertEqual(p.run('--subject', 'practical_move')[0], 0)
        self.assertEqual(json.loads(p.made()['captions.json'])['offday']['subject'], 'practical_move')
        self.refused(self.post(files=slides, option=option).carousel(), 'only as practical_move', '--subject', 'good_news')
        for name in ('how-to', 'quiz'):
            self.refused(self.post(files=slides, option={**option, 'set': name}).carousel(), 'no lane', '--subject', 'practical_move')
        self.refused(self.post(files=slides, option=option).carousel(), 'takes no --subject', '--subject', 'practical_move',
                     '--repurposes', 'https://makeyourmindup.ai/p/made-up')


class Filing(unittest.TestCase):
    """--file, against send.py's own stand-in for the library. Nothing here is sent anywhere."""

    def setUp(self):
        held = tempfile.TemporaryDirectory()
        self.addCleanup(held.cleanup)
        self.p = Post(Path(held.name).resolve())
        self.assertEqual(self.p.run()[0], 0)

    def engine(self, bound=None):
        asked = []

        def call(method, path, body=None):
            asked.append((method, body))
            return 200, json.dumps({'ok': True, 'post_folder': bound or (body or {}).get('post_folder', {}).get('folder'), 'making': None})
        return call, asked

    def test_only_the_flag_files_and_it_sends_the_two_records_then_binds_the_folder(self):
        with mock.patch.object(pm, 'file_offday') as filed, mock.patch.object(making, '_engine_call', return_value=NOT_THERE):
            self.p.run()
            filed.assert_not_called()
            self.p.run('--file')
            filed.assert_called_once()
        library, (call, asked) = send.FakeEngine(), self.engine()
        pm.file_offday(self.p.spec['piece_id'], self.p.folder, library, call, out=lambda line: None)
        self.assertEqual({path for _, path, _ in library.files}, {f'3 Posts/{self.p.folder.name}/0 Publish/{n}' for n in pm.OFFDAY_RECORDS})
        self.assertEqual({sha(b) for b in library.objects.values()}, {sha(b) for b in self.p.made().values()})
        self.assertEqual([m for m, _ in asked], ['GET', 'POST'])
        self.assertEqual(asked[1][1]['post_folder'], {'folder': self.p.folder.name})

    def test_a_record_sealed_in_the_library_or_a_library_that_cannot_be_asked_stops_it_before_anything_is_written(self):
        path = f'/api/library/file?path=3%20Posts/{urllib.parse.quote(self.p.folder.name)}/0%20Publish/manifest.json'
        before = self.p.made()
        self.p.spec['qa']['checked_at'] = '2026-11-06T09:00:00Z'
        answers = [((200, '{"ok": true}'), 'already holds a sealed'), ((503, '{"ok": false, "error": {"code": "library_index_unavailable"}}'), 'could not be asked'),
                   ((404, 'Not found'), 'could not be asked'), ((404, '{"error": {"code": "another"}}'), 'could not be asked'), (making.MakingError('made-up outage'), 'could not be asked')]
        for answer, why in answers:
            with self.subTest(why), mock.patch.object(pm, 'file_offday') as filed, mock.patch.object(making, '_engine_call', side_effect=[answer]) as asked:
                code, said = self.p.run('--file')
                self.assertEqual((code, self.p.made()), (1, before))
                self.assertIn(why, said)
                filed.assert_not_called()
                asked.assert_called_once_with('GET', path, None)

    def test_a_post_bound_to_another_folder_sends_nothing(self):
        library, (call, _) = send.FakeEngine(), self.engine('2026-11-10 Tue off.day - Another')
        with self.assertRaisesRegex(pm.ManifestError, 'bound to another folder'):
            pm.file_offday(self.p.spec['piece_id'], self.p.folder, library, call)
        self.assertEqual(library.calls, [])


if __name__ == '__main__':
    unittest.main()
