"""One gate on every way out of the working folder (docs/ve/cards/library/NEWS-BILL.md, "Every way out").

Three things are held here. Every script that copies, sends, embeds or writes a file is on one of the page's two lists, so a new
route shows itself. Every script on the first list asks the gate. And each of those routes, called as it is used, stops a file in the
News Bill look whose cards nobody has answered, lets the same file go once each is answered, and never stops another look's."""
import contextlib
import hashlib
import io
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / part) for part in ('scripts', 'scripts/covers', 'scripts/post-pack', 'scripts/quick-edit', 'scripts/pages')]
import bill_cards  # noqa: E402

PAGE = (ROOT / 'docs/ve/cards/library/NEWS-BILL.md').read_text(encoding='utf-8').partition('### Every way out')[2].partition('### What a refusal means')[0]
WAYS, _, OTHERS = PAGE.partition('nothing leaves by them')
MOVES = re.compile(r"shutil\.(?:copy|copyfile|copy2|copytree|move)\b|copyFileSync|cpSync|Copy-Item|upload-url|b64encode|toString\('base64'\)|\.put\(|write_bytes|data:image|copy_new|"
                   r"writeFileSync\(\w+, \w+\)|recordings/upload|method=['\"]PUT")
ASKS = re.compile(r'bill_cards\.(?:refusal|gate)\(')
LINE = 'Junk made up 31% of questions.'


def named(part):
    return re.findall(r'`(scripts/[^`]+)`', part)


class EveryScriptIsOnAList(unittest.TestCase):
    def test_a_script_that_moves_files_is_a_way_out_or_says_why_it_is_none(self):
        listed = named(PAGE)
        skins = [name[:-1] for name in listed if name.endswith('/*')]
        found = [path.relative_to(ROOT).as_posix() for path in sorted((ROOT / 'scripts').rglob('*'))
                 if path.suffix in ('.py', '.mjs', '.js', '.ts', '.ps1', '.sh') and 'node_modules' not in path.parts and MOVES.search(path.read_text(encoding='utf-8', errors='replace'))]
        self.assertGreater(len(found), 40)
        missing = [name for name in found if name not in listed and not any(name.startswith(skin) for skin in skins)]
        self.assertEqual(missing, [], 'each of these copies, sends, embeds or writes files. Does a finished picture or cut leave its working folder by it? Then ask bill_cards.refusal in it '
                                      'and add it to the first table of "Every way out" in NEWS-BILL.md, with a test here. If not, add it to the second table with the reason')
        for name in listed:
            self.assertTrue(name.endswith('/*') or (ROOT / name).is_file(), f'{name} is listed and is gone')

    def test_every_way_out_asks_the_one_gate(self):
        ways = named(WAYS)
        self.assertGreaterEqual(len(ways), 13)
        for name in ways:
            with self.subTest(route=name):
                self.assertRegex((ROOT / name).read_text(encoding='utf-8'), ASKS)
        # And whoever asks it is on the list of ways out.
        asking = [path.relative_to(ROOT).as_posix() for path in sorted((ROOT / 'scripts').rglob('*.py')) if ASKS.search(path.read_text(encoding='utf-8')) and path.name != 'bill_cards.py']
        self.assertEqual(sorted(asking), sorted(set(ways)))
        self.assertEqual(sorted(self.tried()), sorted(set(ways)), 'a way out with no test of what it does')

    @staticmethod
    def tried():
        return {route for name in dir(EveryWayOutStops) if name.startswith('test_') for route in getattr(getattr(EveryWayOutStops, name), 'routes', ())}


def through(*routes):
    def mark(test):
        test.routes = routes
        return test
    return mark


class EveryWayOutStops(unittest.TestCase):
    """One cover, drawn in this look, with one card. `goes(call)` is asked three times: unanswered, answered, and for a plain picture."""

    def setUp(self):
        home = tempfile.TemporaryDirectory()
        self.addCleanup(home.cleanup)
        self.base = Path(home.name)
        patched = mock.patch.object(bill_cards, 'DRAWN', self.base / 'drawn')
        patched.start()
        self.addCleanup(patched.stop)
        self.made = self.base / 'made'
        self.made.mkdir()
        self.bill, self.plain = self.made / 'cover-1080x1920.png', self.base / 'plain' / 'cover-1080x1920.png'
        self.plain.parent.mkdir()
        Image.new('RGB', (108, 192), '#FF6A4D').save(self.bill)
        shutil.copyfile(self.bill, self.plain)
        self.claims = [bill_cards.card('figure', '31% rise in junk', LINE, 'The Journal, 9 April 2026: The count', 'https://thejournalpaper.net/count')]
        bill_cards.beside(self.bill, self.claims)

    def answer(self, folder=None):
        folder = folder or self.made
        for one in bill_cards.cards_of(folder):
            bill_cards.answer(folder, one['id'], 'Ada Reed', True)

    def stopped(self, call, errors, path):
        with self.assertRaises(errors) as held:
            call(path)
        self.assertRegex(str(held.exception), 'no reader has answered this card')
        self.assertIn('31% [rise in junk]', str(held.exception))

    def held_then_let_go(self, call, errors):
        self.stopped(call, errors, self.bill)
        # Copied away and renamed, it is the same file.
        away = self.base / 'away' / 'picture.png'
        away.parent.mkdir()
        shutil.copyfile(self.bill, away)
        self.stopped(call, errors, away)
        # On a machine that never drew it, the mark inside it says what it is.
        with mock.patch.object(bill_cards, 'DRAWN', self.base / 'elsewhere'), self.assertRaisesRegex(errors, 'its receipt is not beside it'):
            call(away)
        ending = away.with_suffix('.dat')
        shutil.copyfile(self.bill, ending)
        self.assertRegex(bill_cards.refusal([(ending.name, ending)]), 'no reader has answered this card')
        self.answer()
        call(self.bill)
        call(away)
        call(self.plain)

    @through('scripts/post-pack/build.py')
    def test_the_pack_builder(self):
        import build
        item = lambda path: [{'kind': 'image', 'section': 'Covers', 'name': path.name, 'path': f'Covers/{path.name}', 'source': path, 'source_hash': build.sha256_of(path)}]
        self.held_then_let_go(lambda path: build.reader_cards_or_refuse(item(path)), build.PackError)
        # The cards and the answers of a cut or a figure go into the pack beside it.
        self.assertEqual(sorted(row['name'] for row in build.reader_cards_or_refuse(item(self.bill))), ['bill-answers.json', f'{self.bill.name}.bill-cards.json'])

    @through('scripts/post-pack/send.py')
    def test_send_and_its_dry_run(self):
        import send
        prefix = '3 Posts/2026-11-13 Fri under.the.hood - A register/2 Covers and images'

        def folder_of(path):
            folder = Path(tempfile.mkdtemp(dir=self.base))
            shutil.copyfile(path, folder / 'cover.png')
            return folder
        self.held_then_let_go(lambda path: send.plan(folder_of(path), prefix, 'the covers'), send.SendError)
        # The command itself, on the folder the covers were drawn in, and with nothing sent.
        (self.made / 'bill-answers.json').unlink()
        bill_cards.beside(self.bill, self.claims)
        said = subprocess.run([sys.executable, str(ROOT / 'scripts/post-pack/send.py'), str(self.made), '--as', prefix, '--purpose', 'the covers', '--dry-run'], capture_output=True, text=True, timeout=60)
        self.assertNotEqual(said.returncode, 0)
        self.assertIn('no reader has answered this card', said.stdout + said.stderr)
        # The weekly email and a zip carry their pictures inside themselves.
        import base64
        import zipfile
        inside = Path(tempfile.mkdtemp(dir=self.base))
        page, packed = inside / 'edition.html', inside / 'covers.zip'
        embedded = lambda path: f'<html><img src="data:image/png;base64,{base64.b64encode(path.read_bytes()).decode()}"></html>'
        page.write_text(embedded(self.bill), encoding='utf-8')
        with self.assertRaisesRegex(send.SendError, 'no reader has answered this card'):
            send.plan(inside, prefix, 'the edition')
        page.write_text(embedded(self.plain), encoding='utf-8')
        send.plan(inside, prefix, 'the edition')
        with zipfile.ZipFile(packed, 'w', zipfile.ZIP_DEFLATED) as made:
            made.write(self.bill, 'covers/one.png')
        with self.assertRaisesRegex(send.SendError, 'no reader has answered this card'):
            send.plan(inside, prefix, 'the edition')
        # A plan made before the picture was swapped is asked again as it is sent.
        planned = send.TransferPlan()
        planned.append((f'{prefix}/cover.png', self.bill, 'a cover'))
        with self.assertRaisesRegex(send.SendError, 'no reader has answered this card'):
            send.send(planned, lambda *a, **k: self.fail('something was sent'), out=lambda *a: None)

    @through('scripts/post-pack/piece_manifest.py')
    def test_the_manifest_whatever_the_asset(self):
        import piece_manifest
        sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
        for name in ('vertical_cover', 'thumb_wide', 'substack_cover', 'carousel_slide_1', 'landing', 'meme', 'note_image', 'article_figure'):
            with self.subTest(asset=name):
                (self.made / 'bill-answers.json').unlink(missing_ok=True)
                spec = lambda path: {'piece_id': 'x', 'qa': {}, 'assets': [{'name': name, 'drive_id': 'x' * 30, 'sha256': sha(path)}], 'channels': {'youtube': {}}}
                self.assertRegex(piece_manifest.reader_problems(spec(self.bill), self.base)[0], 'no reader has answered this card')
                if not name.startswith('carousel'):   # a carousel with no receipt is stopped before it is asked for its cards
                    with self.assertRaisesRegex(piece_manifest.ManifestError, 'no reader has answered this card'):
                        piece_manifest.draft(spec(self.bill), self.base)
                # A machine that never drew it finds the receipt in a folder SPEC names, or in one beside it.
                with mock.patch.object(bill_cards, 'DRAWN', self.base / 'elsewhere'):
                    self.assertRegex(piece_manifest.reader_problems({**spec(self.bill), 'receipts': ['made']}, self.base)[0], 'no reader has answered this card')
                    self.assertRegex(piece_manifest.reader_problems(spec(self.bill), self.base)[0], 'no reader has answered this card')
                self.answer()
                self.assertEqual(piece_manifest.reader_problems(spec(self.bill), self.base), [])
                # A new piece is drawn in this look, so a sha256 no receipt knows is not taken on trust. A v5 piece says so, a
                # v5 receipt says it, and a SPEC checked before the look changed is v5.
                plain = spec(self.plain)
                self.assertRegex(piece_manifest.reader_problems(plain, self.base)[0], 'no receipt of the look it is drawn in was found.*"look": "v5" in SPEC')
                self.assertEqual(piece_manifest.reader_problems({**plain, 'look': 'v5'}, self.base), [])
                self.assertEqual(piece_manifest.reader_problems({**plain, 'qa': {'checked_at': '2026-12-27T09:00:00Z'}}, self.base), [])
                # An explicit News Bill choice takes precedence over the date fallback.
                earlier = {**plain, 'look': 'news-bill', 'qa': {'checked_at': '2026-12-27T09:00:00Z'}}
                self.assertIn('no receipt of the look', ' '.join(piece_manifest.reader_problems(earlier, self.base)))
                older = self.base / 'older'
                older.mkdir(exist_ok=True)
                (older / 'covers.json').write_text(json.dumps({'status': 'passed', 'files': [{'file': 'x.png', 'sha256': sha(self.plain)}]}), encoding='utf-8')
                self.assertEqual(piece_manifest.reader_problems(plain, self.base), [])
                self.assertRegex(' '.join(piece_manifest.reader_problems({**plain, 'look': 'news-bill'}, self.base)), 'SPEC says news-bill')
                self.assertEqual(piece_manifest.reader_problems({**plain, 'look': 'legacy'}, self.base), [])
                # One piece is in one look.
                both = {**plain, 'assets': [*plain['assets'], {**spec(self.bill)['assets'][0], 'name': 'meme'}]}
                self.assertRegex(' '.join(piece_manifest.reader_problems(both, self.base)), 'one piece is in one look')
                self.assertRegex(' '.join(piece_manifest.reader_problems({**spec(self.bill), 'look': 'v5'}, self.base)), 'one piece is in one look')
                shutil.rmtree(older)
        post = {'assets': [{'name': 'meme', 'file': 'cover-1080x1920.png'}]}
        self.assertEqual([line for line in piece_manifest.offday_file_problems(post, self.made) if 'reader' in line], [])
        (self.made / 'bill-answers.json').unlink()
        self.assertRegex(' '.join(piece_manifest.offday_file_problems(post, self.made)), 'no reader has answered this card')

    @through('scripts/covers/cover_in_cut.py')
    def test_a_cover_built_into_a_cut(self):
        import cover_in_cut

        def pick(path):
            covers = Path(tempfile.mkdtemp(dir=self.base)) / 'covers.json'
            shutil.copyfile(path, covers.with_name(path.name))
            covers.write_text(json.dumps({'status': 'passed', 'issues': [], 'files': [
                {'format': 'vertical', 'file': path.name, 'sha256': hashlib.sha256(path.read_bytes()).hexdigest(), 'dimensions': [108, 192]}]}), encoding='utf-8')
            return cover_in_cut.pick_cover(covers.parent, 108, 192)
        self.held_then_let_go(pick, cover_in_cut.Refused)

    @through('scripts/velib/filing.py')
    def test_a_finished_ve_cut(self):
        from velib import filing
        planned = {'subject': 'A register', 'files': [{'cut': 'short', 'library': 'x'}], 'archive_folder': 'x', 'date': '2026-11-13'}

        def call(path):
            with mock.patch.object(filing, 'plan', return_value=planned), mock.patch.object(filing.library, 'video_refusal', return_value=[]), \
                    mock.patch.object(filing, 'readiness', return_value=([], path, 'x')):
                return filing.file({}, self.base, ['short'], subject='A register', dry_run=True)
        self.held_then_let_go(call, ValueError)

    @through('scripts/quick-edit/archive.py')
    def test_the_archive(self):
        import archive
        cut, root = self.base / 'short.mp4', self.base / 'archive'
        cut.write_bytes(b'video')
        root.mkdir()

        def call(path):
            with mock.patch.object(archive, 'image_size', return_value=archive.THUMB_SIZE['tall']), mock.patch.object(archive, 'make_folder', side_effect=archive.ArchiveError('it got as far as the folder'), create=True):
                shutil.rmtree(root)
                root.mkdir()
                return archive.archive_videos(root, 'A register', tall=cut, tall_thumb=path, find_shares=False)
        self.held_then_let_go(call, archive.ArchiveError)

    @through('scripts/quick-edit/snackable.py', 'scripts/quick-edit/share.py')
    def test_a_shorter_or_a_smaller_copy_of_a_cut_keeps_its_cards(self):
        if not shutil.which('ffmpeg'):
            self.skipTest('ffmpeg is not on this machine')
        import share
        import snackable
        master = self.made / 'master.mp4'
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'lavfi', '-i', 'testsrc2=size=160x120:rate=30:duration=6', '-f', 'lavfi', '-i', 'sine=duration=6', '-shortest', str(master)], check=True)
        bill_cards.beside(master, self.claims)
        plan = lambda: {'master': str(master), 'master_sha256': snackable.sha256_file(master), 'in': 1.0, 'seconds': 2.0}
        with self.assertRaisesRegex(snackable.SnackError, 'no reader has answered this card'):
            snackable.render(plan(), self.base / 'snack.mp4')
        with self.assertRaisesRegex(SystemExit, 'no reader has answered this card'):
            share.share_copy(master, self.base / 'share.mp4', cap_mib=2)
        self.answer()
        (self.base / 'out').mkdir()
        for made, call in ((self.base / 'out/snack.mp4', lambda out: snackable.render(plan(), out)), (self.base / 'out/share.mp4', lambda out: share.share_copy(master, out, cap_mib=2))):
            with self.subTest(made=made.name):
                call(made)
                # Its encoder drops the mark, so it is marked again, with the claims and the answers of the cut it came from.
                self.assertTrue(bill_cards.marked(made))
                self.assertIsNone(bill_cards.refusal([(made.name, made)]))
                made.with_name(f'bill-answers.{made.stem}.json').unlink()
                self.assertRegex(bill_cards.refusal([(made.name, made)]), 'no reader has answered this card')

    @through('scripts/post-pack/publish_manager.py')
    def test_the_days_publish_page(self):
        import publish_manager
        (self.base / 'article.md').write_text('Words.', encoding='utf-8')

        def call(path):
            with mock.patch.object(publish_manager, 'resolve_images', return_value=[{'file': str(path), 'after_heading': None}]):
                try:
                    publish_manager.page({'body': 'article.md'}, self.base)
                except publish_manager.PublishCheckError:
                    raise
                except Exception:   # noqa: BLE001  past the gate, this page has none of its other parts
                    pass
        self.held_then_let_go(call, publish_manager.PublishCheckError)

    @through('scripts/post-pack/judge_assets.py')
    def test_the_judges(self):
        import judge_assets
        self.held_then_let_go(lambda path: judge_assets.body_of({'format': 'short-video', 'words': 'Words.', 'piece_id': 'x', 'assets': [{'name': 'one', 'file': str(path), 'view_url': 'https://thejournalpaper.net'}]}, self.base),
                              judge_assets.NotAsked)

    @through('scripts/post-pack/board_session.py')
    def test_a_picture_added_to_the_board(self):
        import board_session
        def call(path):
            with mock.patch.object(board_session, 'call', side_effect=KeyboardInterrupt), contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                try:
                    board_session.main(['00000000-0000-4000-8000-000000000000', 'add', str(path)])
                except KeyboardInterrupt:   # it reached the engine, which this test never calls
                    pass
        self.held_then_let_go(call, SystemExit)

    @through('scripts/post-pack/saturday_note.py')
    def test_the_saturday_note(self):
        import saturday_note

        def call(path):
            with mock.patch.object(saturday_note, 'words_findings', return_value=[]), mock.patch.object(saturday_note, 'image_refusal', return_value=None), \
                    mock.patch.object(saturday_note, 'not_the_library_card', return_value=None), mock.patch.object(saturday_note.voice_gate, 'check', side_effect=KeyboardInterrupt):
                try:
                    saturday_note.make('2026-11-14', 'Words.', image=path)
                except KeyboardInterrupt:
                    pass
        self.held_then_let_go(call, saturday_note.Refused)

    @through('scripts/pages/thumb_options.py')
    def test_thumbnail_options_on_drive(self):
        import thumb_options

        def call(path):
            out = Path(tempfile.mkdtemp(dir=self.base))
            shutil.copyfile(path, out / 'a.png')
            with mock.patch.object(thumb_options, 'load_set', return_value={}), mock.patch.object(thumb_options, 'set_problems', return_value=[]), \
                    mock.patch.object(thumb_options, 'drive_keys', side_effect=KeyboardInterrupt):
                try:
                    thumb_options.write_drive(out, [])
                except KeyboardInterrupt:
                    pass
        self.held_then_let_go(call, thumb_options.OptionsError)


if __name__ == '__main__':
    unittest.main()
