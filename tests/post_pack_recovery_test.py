"""Local correction drill for the editor. No credentials, provider, board write or upload.

Run with --demo NEW_DIRECTORY to keep four offline review files. The register,
captions and slide copy are synthetic. They carry no editorial authorisation.
"""
import csv
from datetime import date
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / 'scripts/post-pack'
sys.path.insert(0, str(TOOLS))
import build  # noqa: E402
import making  # noqa: E402
import pack_review  # noqa: E402
import pack_edits  # noqa: E402
import pack_evidence  # noqa: E402
import pack_integrity  # noqa: E402
import pack_phrases  # noqa: E402
import send  # noqa: E402
import piece_manifest  # noqa: E402

PIECE = '8287846b-6618-4a19-9fb8-23ad4eca2718'


def article(total):
    lead = f'The weekly register contains {total} distinct entries.\n\nThere are 42 rows. Count each ID once.'
    if total == 42:
        return lead + '\n\nLook at the first row. Its ID is R-01. Row 25 has a different ID, R-25.'
    return lead + """

## Where did the other 18 go?

Look at the first row. Its ID is R-01. Now look at row 25. There it is again.

The same thing happens to the next 17 IDs. If you count every row, those 18 entries get counted twice. All 42 rows still belong in the register.

## Which answer belongs in the headline?

For a question about the number of rows, use 42. For a question about distinct entries, use 24.

Before you repeat a number from a spreadsheet, try asking one question.

What does a row stand for?"""


def checked(total, parent='a'):
    return dict(parent_sha256=parent * 64, text_sha256=hashlib.sha256(article(total).encode()).hexdigest())


def fixture(root, total, piece=None, headline='The weekly register'):
    """Two source versions. The first export had 42 different IDs. The correction has 18 repeats."""
    ids = list(range(1, total + 1)) + list(range(1, 43 - total))
    source = root / f'export-{total}.csv'
    with source.open('w', encoding='utf-8', newline='') as f:
        csv.writer(f).writerows([['row_number', 'entry_id'], *enumerate((f'R-{n:02d}' for n in ids), 1)])
    with source.open(encoding='utf-8') as f:
        rows = list(csv.DictReader(f))
    distinct = len({r['entry_id'] for r in rows})
    if len(rows) != 42 or distinct != total:
        raise ValueError('Bad synthetic register')
    captions = root / 'short.srt'
    captions.write_text('1\n00:00:00,000 --> 00:00:01,760\nThe file has 42 rows.\n\n'
                        f'2\n00:00:01,760 --> 00:00:04,000\n{distinct} distinct entries.\n', encoding='utf-8', newline='\n')
    slides = root / 'carousel-copy.txt'
    example = 'R-01 repeats on row 25.' if distinct == 24 else 'Row 25 has its own ID.'
    question = '42 or 24?' if distinct == 24 else 'How many entries?'
    slides.write_text(f'{question}\n\n42 rows represent {distinct} distinct entries.\n\n'
                      f'ID check\n{42 - distinct} rows duplicate earlier entries.\n{example}\n\n'
                      f'One list, two counts.\nTotal\n42 rows\n{"Includes repeats." if distinct == 24 else "No repeats."}\n'
                      f'Distinct\n{distinct} entries\nOnce per entry.\n\nCount each ID\nonly once.\nmakeyourmindup.ai\n',
                      encoding='utf-8', newline='\n')
    record = dict(date='2026-12-21', subchannel='follow_the_money', subject='The weekly register',
                  headline=headline, piece_id=piece, files=[
                      dict(kind='fact-checked-text', text=article(distinct)),
                      dict(kind='captions', file=captions.name),
                      dict(category='social', file=slides.name, purpose='Review the carousel words before making the slides.')])
    post = root / 'post.json'
    post.write_text(json.dumps(record), encoding='utf-8')
    return post


def with_draft(post, total, checked_at, piece=PIECE):
    record = json.loads(post.read_text(encoding='utf-8'))
    draft = {'schema': piece_manifest.SCHEMA, 'piece_id': piece,
             'qa': {'state': 'passed', 'checked_at': checked_at},
             'assets': [{'name': 'vertical_cover', 'drive_id': 'b' * 25,
                         'sha256': hashlib.sha256(str(total).encode()).hexdigest(), 'order': 1}],
             'channels': {'linkedin': {'words': article(total), 'alt_text': [f'The weekly register has {total} distinct entries.'], 'assets': ['vertical_cover']}}}
    (post.parent / 'manifest.draft.json').write_bytes(piece_manifest.encode(draft))
    record['files'].append(dict(category='publish', file='manifest.draft.json', purpose='Review the exact assets and channel copy.'))
    post.write_text(json.dumps(record), encoding='utf-8')
    return post


def rewritten_copy(root, out):
    """Replace every file. Five new passages still claim the first export's count."""
    build.build(fixture(root, 42, PIECE), out, today='2026-12-20', checked=checked(42))
    post = with_draft(fixture(root, 24, PIECE), 24, '2026-12-21T10:00:00Z')
    path = root / 'manifest.draft.json'
    draft = json.loads(path.read_bytes())
    draft['schema'] = piece_manifest.SCHEMA_TITLED
    draft['assets'][0]['drive_id'] = 'offline-fixture-no-lookup'
    draft['channels']['linkedin'].update(words='Our latest export.\n42 distinct entries in 42 rows.',
                                         title='42 distinct entries in this file',
                                         alt_text=['A table with 42 distinct entries.'])
    path.write_bytes(piece_manifest.encode(draft))
    (root / 'short.srt').write_bytes(b'1\r\n00:00:00,000 --> 00:00:01,760\r\n'
                                     b'I count 42 distinct\r\nentries in the export.\r\n')
    (root / 'carousel-copy.txt').write_text('The latest register\n\n42 rows\n42 distinct entries\n', encoding='utf-8')
    return Path(build.build(post, out, today='2026-12-21', replace=True, checked=checked(24, 'b'))['path'])


def register_notes(path):
    """A private calculation for the walkthrough. It confers no engine check."""
    with path.open(encoding='utf-8') as f:
        rows = list(csv.DictReader(f))
    ids = [row['entry_id'] for row in rows]
    total = len(set(ids))
    return [pack_review.SourceNote(article(total).split('\n')[0], 'Synthetic calculation',
                                   f'{len(ids)} rows. {len(ids) - total} repeats. {total} distinct IDs.', path.name),
            pack_review.SourceNote('Compare the first row with row 25.', 'Source rows',
                                   f'Row 1 · {ids[0]}\nRow 25 · {ids[24]}', path.name)]


def forecast_example(root):
    """One separate draft comparison. Only the private inputs and report survive."""
    def forecast(source, day):
        with source.open(encoding='utf-8') as stream:
            ids = [row['entry_id'] for row in csv.DictReader(stream)]
        total = len(set(ids))
        fee_pence = 250 * total
        return f"""What would it cost to review the register?

The export dated {day} contains {len(ids)} rows. A row records an observation. The team pays for the first review of each distinct ID. A second observation stays in the file so the reviewer can see what happened.

Which rows belong together?

Start with row 1. Its ID is {ids[0]}. Then look at row 25, which carries {ids[24]}. To check the rest, keep the rows in their original order and underline each ID the first time it appears.

The register has {total} distinct IDs. That leaves {len(ids) - total} repeated observations. Keep the underlined entries for the fee calculation.

How much is one review?

In this example one review costs £2.50. At that rate, the team would pay for {total} reviews. If it paid per observation instead, it would have to include every row.

The estimate for the week is £{fee_pence // 100}.{fee_pence % 100:02d}. Before using the figure, check the date of the export and which unit the invoice uses. This is a synthetic example. Nobody was billed."""

    before = root / 'forecast-before.md'
    edit = root / 'forecast-edit.md'
    before.write_text(forecast(root / 'export-42.csv', '2026-12-14'), encoding='utf-8', newline='\n')
    edit.write_text(forecast(root / 'export-24.csv', '2026-12-21'), encoding='utf-8', newline='\n')
    report = root / '04-check-the-forecast.html'
    with tempfile.TemporaryDirectory() as tmp:
        scratch = Path(tmp).resolve()
        post = scratch / 'post.json'
        spec = dict(date='2026-12-21', subchannel='follow_the_money', subject='The review estimate',
                    files=[dict(kind='fact-checked-text', text=before.read_text(encoding='utf-8'))])
        post.write_text(json.dumps(spec), encoding='utf-8')
        folder = Path(build.build(post, scratch / 'packs', today='2026-12-21')['path'])
        view = pack_review.review(folder, compare=edit)
        if view.status != 2 or not view.changed:
            raise ValueError('An edited estimate must stay on hold')
        view.rehearsal = True
        pack_review.write_report(view, report)
    return {path.name: build.sha256_of(path) for path in (before, edit, report)}


def rehearse(root):
    """Exercise the same public inspection and recovery helpers the CLI uses."""
    root.mkdir(mode=0o700, parents=True)
    out = root / 'packs'
    first = build.build(fixture(root, 42), out, today='2026-12-20')
    folder = Path(first['path'])
    marker = folder / build.MANIFEST
    original = marker.read_bytes()
    edit = root / 'edit.md'
    edit.write_text(article(24), encoding='utf-8', newline='\n')
    held = pack_review.review(folder, compare=edit)
    if held.status != 2 or not held.changed:
        raise ValueError('An edited article went undetected')
    held.evidence = register_notes(root / 'export-42.csv')
    held.rehearsal = True
    pack_review.write_report(held, root / '01-check-the-edit.html')
    source = fixture(root, 24)
    rebuilt = build.build(source, out, replace=True, today='2026-12-22')
    corrected = marker.read_bytes()
    checked = pack_review.review(folder)
    if checked.status or not checked.changed:
        raise ValueError('The correction could not be verified')
    checked.evidence = register_notes(root / 'export-24.csv')
    checked.rehearsal = True
    pack_review.write_report(checked, root / '02-review-the-files.html')
    # Only the disposable copy loses a caption. The real lock and inspector
    # provide a read-only view of the stopped job without repairing anything.
    with pack_integrity.pack_lock(out, folder.name), tempfile.TemporaryDirectory(dir=out, prefix='.building-') as work:
        stage = Path(work) / 'pack'
        shutil.copytree(folder, stage)
        (stage / '3 Video/short.srt').unlink()
        stopped = pack_review.review(folder)
        if stopped.status != 2 or len(stopped.interrupted) != 2 or not stopped.current:
            raise ValueError('An incomplete staged build went undetected')
        stopped.rehearsal = True
        pack_review.write_report(stopped, root / '03-interrupted-build.html')
    replay = build.build(source, out, replace=True, today='2026-12-22')
    if 'previous' in replay or marker.read_bytes() != corrected:
        raise ValueError('A replay changed the pack')
    old = build.restore_pack(out, rebuilt['previous'])
    if marker.read_bytes() != original:
        raise ValueError('Restore changed the original')
    build.restore_pack(out, old['previous'])
    if marker.read_bytes() != corrected or list(out.rglob(build.MANIFEST)) != [marker] or pack_review.review(folder, compare=edit).status:
        raise ValueError('The second recovery cycle did not restore one current package')
    # The local source receipts stay outside every deliverable package.
    log = {'mode': 'synthetic, offline', 'decisions_written': 0, 'uploads': 0, 'current_packs': 1,
           'incomplete_stage_held': True, 'versions': []}
    for count, raw in ((42, original), (24, corrected)):
        info = json.loads(raw)
        source = root / f'export-{count}.csv'
        log['versions'].append({'source': source.name, 'source_sha256': build.sha256_of(source), 'rows': 42, 'distinct': count,
                                'article_sha256': info['checked_text_sha256'], 'pack_sha256': hashlib.sha256(raw).hexdigest(),
                                'files': {file['path']: file['sha256'] for file in info['files']}})
    log['forecast_comparison'] = forecast_example(root)
    (root / 'receipt.json').write_text(json.dumps(log, indent=2) + '\n', encoding='utf-8')
    return folder


class PackRecovery(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.out = self.root / 'output'
        self.pack = Path(build.build(fixture(self.root, 42, PIECE), self.out, today='2026-11-16', checked=checked(42))['path'])
        self.social = self.pack / '4 Social/carousel-copy.txt'

    def cli(self, *args):
        return subprocess.run([sys.executable, str(TOOLS / 'build.py'), '--inspect', str(self.pack), *args],
                              capture_output=True, text=True, encoding='utf-8', cwd=self.root,
                              env={**os.environ, 'PYTHONIOENCODING': 'utf-8'})

    def test_rehearsal(self):
        root = self.root / '.cache' / 'demo'
        folder = rehearse(root)
        forecast = (root / '04-check-the-forecast.html').read_text(encoding='utf-8')
        for value in ('£105.00', '£60.00', 'R-01', 'R-25', '2026-12-14', '2026-12-21'):
            self.assertIn(f'<bdi>{value}</bdi>', forecast)
        self.assertIn('Synthetic rehearsal', forecast)
        self.assertIn('Jump to a passage · 5', forecast)
        self.assertNotIn('<bdi>£2.50</bdi>', forecast)
        self.assertEqual([folder / build.MANIFEST], list(root.rglob(build.MANIFEST)))
        with self.assertRaises(FileExistsError):
            rehearse(root)
        report = pack_review.review(folder)
        self.assertTrue(report.changed)
        self.assertEqual('42', pack_review.difference(report.before, report.after)[0][1])
        self.assertEqual('24', pack_review.difference(report.before, report.after)[1][1])
        compared = pack_review.review(folder, compare=root / 'edit.md')
        self.assertIn('4 of 4 files differ', compared.file_summary())
        self.assertEqual(4, pack_review.file_details(compared).count('>Changed<'))

    def test_private_sources_match_the_pack_and_never_authorise_an_edit(self):
        path = self.root / 'check.json'
        claim = article(42).split('\n')[0]
        quote = 'The first export has 42 different IDs.'
        pins = {**checked(42), 'sources_sha256': 'e' * 64}
        record = {'ok': True, 'gate': {'ok': True}, 'piece_id': PIECE, 'checked_article': pins,
                  'fact_check': {'claims': [
                      {'sentence': claim, 'verdict': 'verified_on_file', 'independent': {'verdict': 'unclear'},
                       'on_file': {'verdict': 'supported', 'primary': True, 'quote': 'Other passage. |  ' + quote}},
                      {'sentence': 'There are 42 rows.', 'verdict': 'verified_web', 'independent': {
                          'verdict': 'supported', 'url': 'https://example.test/report?private=yes', 'evidence': '42 rows.'}}]},
                  'receipts': [{'sentence': claim, 'quote': quote, 'source': {'url': None, 'title': '<b>Register</b>'}}]}
        pins['parent_sha256'] = pack_evidence.parent_sha256(pins, record['fact_check'], record['receipts'])
        self.pack = Path(build.build(fixture(self.root, 42, PIECE), self.root / 'pinned',
                                     today='2026-11-16', checked=pins)['path'])
        path.write_text(json.dumps(record), encoding='utf-8')
        edit = self.root / 'edit.md'
        edit.write_text(article(24), encoding='utf-8')
        report = self.root / 'private.html'
        result = self.cli('--compare', str(edit), '--evidence', str(path), '--report', str(report))
        self.assertEqual(2, result.returncode)
        self.assertIn(quote, result.stdout)
        html = report.read_text(encoding='utf-8')
        for view in (html, result.stdout):
            self.assertIn('Claim 1 · Receipt 1 · Packed line 1', view)
            self.assertIn('Claim 2 · Packed line 3', view)
        for part in ('&lt;b&gt;Register&lt;/b&gt;', quote, 'Web check summary', 'example.test', 'packed article only'):
            self.assertTrue(part in html, part)
        self.assertFalse('private=yes' in html)
        self.assertFalse('<b>Register' in html)
        receipt = record['receipts'][0]
        url = 'https://example.test/c?private=yes'
        for title in (url, 'Register ' + url[:25], url.upper(), 'example.test?private=yes'):
            path.write_text(json.dumps({**record, 'receipts': [{**receipt, 'source': {'url': url, 'title': title}}]}))
            result = pack_review.review(self.pack, evidence=path)
            self.assertEqual(1, result.status)
            self.assertEqual('', pack_review.source_details(result))
            self.assertEqual('example.test', pack_evidence._source(url, title))
            self.assertNotIn('private=yes', pack_review.render(result).lower())
        modified = json.loads(json.dumps(record))
        modified['receipts'][0]['quote'] = modified['fact_check']['claims'][0]['on_file']['quote'] = '24 different IDs.'
        for delta in (modified, {'receipts': []}, {'receipts': [receipt, receipt]},
                      {'receipts': [{**receipt, 'source': {**receipt['source'], 'title': 'Other register'}}]},
                      {'receipts': [{**receipt, 'source': {**receipt['source'], 'url': 'https://example.test/wrong'}}]},
                      {'checked_article': {**pins, 'sources_sha256': 'c' * 64}},
                      {'piece_id': 'different'}, {'checked_article': checked(24)}, {'checked_article': checked(42, 'b')},
                      {'gate': {'ok': False}}, {'receipts': [None]}, {'receipts': [{**record['receipts'][0], 'quote': '24'}]}):
            path.write_text(json.dumps({**record, **delta}), encoding='utf-8')
            invalid = pack_review.review(self.pack, evidence=path)
            self.assertEqual(1, invalid.status)
            self.assertEqual('', pack_review.source_details(invalid))
            self.assertIn('Check the source record.', invalid.lines())
        self.assertEqual(1, self.cli('--evidence', str(path)).returncode)
        path.unlink()
        self.assertEqual(1, self.cli('--evidence', str(path)).returncode)

    def test_repeated_claims_and_lines_are_identified_without_guessing(self):
        claim = {'sentence': 'There are 42 rows.', 'verdict': 'verified_on_file',
                 'on_file': {'verdict': 'supported', 'quote': '42 rows with IDs.'}}
        row = {'sentence': claim['sentence'], 'quote': claim['on_file']['quote'],
               'source': {'title': 'Register', 'url': 'https://example.test/a?signed=private'}}
        notes = list(pack_evidence._notes({'fact_check': {'claims': [claim, claim]}, 'receipts': [row, row]}))
        self.assertEqual(notes[1].location('Title\n\nThere are 42 rows.\n'),
                         'Claims 1, 2 · Receipt 2 · Packed line 3')
        self.assertEqual(notes[0].location('There are 42 rows. There are 42 rows.'),
                         'Claims 1, 2 · Receipt 1 · This wording appears more than once')
        self.assertEqual(notes[0].location('The export has 42 rows.'),
                         'Claims 1, 2 · Receipt 1 · Check the wording in the packed article')
        self.assertEqual(notes[1].source, 'Register · example.test')
        note = pack_evidence.SourceNote('24', 'Passage on file', '24 IDs', 'Register', claims=(1,))
        misleading = '124 24% −24 £24.00 R-24 2026-12-24 0.24 24,000'
        self.assertIn('Check the wording', note.location(misleading))
        self.assertEqual(note.location(misleading + '\n24 IDs'), 'Claim 1 · Packed line 2')

    def test_multiple_edits_have_readable_line_numbers_and_escaped_text(self):
        before = '42 people.\n\nKeep this.\n\nRemove this.\n\nHere too.\n\nSame ending.'
        after = '24 people.\n\nKeep this.\n\nHere too.\n\nSame ending.\n<script>Do not run()</script>'
        report = pack_review.Review(self.pack, before=before, after=after, compared=True)
        html = pack_review.passage_details(report, 'Packed article', 'Proposed edit')
        self.assertEqual(3, len(pack_review.changed_passages(before, after)))
        for word in ('1. Changed', '2. Removed', '3. Added', 'Packed article · line 5',
                     'Proposed edit · line 8', '&lt;script&gt;Do not run()&lt;/script&gt;'):
            self.assertIn(word, html)
        self.assertNotIn('<script>', html)
        self.assertIn('3 groups of lines', '\n'.join(report.lines()))
        large = '\n'.join(['Repeat'] * 3000)
        self.assertEqual([(1, large, 1, large + 'x')], pack_review.changed_passages(large, large + 'x'))

    def test_figure_links_keep_each_version_and_the_exact_source_line(self):
        pad = 'This row is unchanged. ' * 40
        before = 'First\n' + pad + 'On 2026-11-09 we paid £1,250.50 for R-01.\nThe change was −12.5%.'
        after = 'First\n' + pad + 'On 2026-12-21 we paid £1,205.05 for R-18.\nThe change was +10.2%.'
        groups = pack_review.changed_passages(before, after)
        places, note = pack_edits.index(groups)
        self.assertFalse(note)
        self.assertEqual([(p.value, p.line) for p in places[0, 0]],
                         [('2026-11-09', 2), ('£1,250.50', 2), ('R-01', 2), ('−12.5%', 3)])
        self.assertEqual([(p.value, p.line) for p in places[0, 1]],
                         [('2026-12-21', 2), ('£1,205.05', 2), ('R-18', 2), ('+10.2%', 3)])
        for side in (0, 1):
            text = groups[0][2 * side + 1]
            for p in places[0, side]:
                self.assertEqual(text[p.start:p.stop], p.value)
        html = pack_review.passage_details(pack_review.Review(self.pack, before=before, after=after),
                                           'Previous pack', 'Current pack')
        self.assertIn('Other figures and IDs · 2', html)
        self.assertEqual(html.count('class="figure"'), 8)
        for i in range(1, 9):
            for part in ('figure', 'jump'):
                self.assertEqual(html.count(f'id="{part}-{i}"'), 1)
                self.assertEqual(html.count(f'href="#{part}-{i}"'), 1)

    def test_insertions_do_not_create_false_old_prices_or_hide_identical_amounts(self):
        text = ('Same words. ' * 70) + 'The fee is £105.00.\n'
        proposal = text + 'After a second pass it is £60.00. <a href="x">42</a>'
        places, _ = pack_edits.index([(1, text, 1, proposal)])
        self.assertNotIn((0, 0), places)
        self.assertEqual([(p.value, p.line) for p in places[0, 1]], [('£60.00', 2), ('42', 2)])
        rendered = pack_edits.annotated(proposal, places[0, 1], 'Proposed edit')
        self.assertIn('£105.00.', rendered)
        self.assertIn('&lt;a href=&quot;x&quot;&gt;', rendered)
        self.assertNotIn('<a href="x">', rendered)
        self.assertEqual(pack_edits.index([(1, text, 1, text.replace('fee', 'total'))]), ({}, ''))
        self.assertEqual(pack_edits.index([(1, '42', 1, '24')]), ({}, ''))

    def test_large_edits_get_all_passages_or_a_complete_index(self):
        for old, new in [('old ' * 1500, 'new ' * 1500), ('x' * 120_001, 'y'),
                         ('Keep ' * 180, '4 ' * 121), ('a' * 950, '1' * 81)]:
            report = pack_review.Review(self.pack, before=old, after=new)
            html = pack_review.passage_details(report, 'Packed article', 'Proposed edit')
            self.assertIn('too large for a figure index', html)
            self.assertNotIn('href="#figure-', html)
            self.assertIn(old.strip(), html)
            self.assertIn(new.strip(), html)

    def test_directory_spelling_keeps_one_lock_and_one_history(self):
        # A lexical spelling of the same output root must have exactly the same identity.
        existing = self.root / 'another'
        existing.mkdir()
        out = existing / '..' / self.out.name
        pack = out / self.pack.name
        marker = self.pack / build.MANIFEST
        original = marker.read_bytes()
        digest = hashlib.sha256(original).hexdigest()
        self.assertEqual(digest, pack_integrity.current_pack(pack)[1])
        with pack_integrity.pack_lock(self.out, self.pack.name):
            self.assertTrue(pack_review.review(pack).interrupted)
            with self.assertRaisesRegex(build.PackError, 'lock'):
                build.build(self.root / 'post.json', out, replace=True, checked=checked(42))
        post = fixture(self.root, 24, PIECE)
        build.build(post, out, replace=True, today='2026-11-17', checked=checked(24, 'b'))
        self.assertEqual([digest], [item.digest for item in pack_review.review(pack).previous])
        build.restore_pack(out, digest[:12])
        self.assertEqual(original, marker.read_bytes())
        self.assertEqual([marker], list(self.out.rglob(build.MANIFEST)))

    def test_history_distinguishes_versions_with_the_same_date_and_file_count(self):
        post = fixture(self.root, 24, PIECE)
        build.build(post, self.out, replace=True, today='2026-11-16', checked=checked(24, 'b'))
        caption = self.root / 'short.srt'
        caption.write_bytes(caption.read_bytes().replace(b'file', b'table'))
        build.build(post, self.out, replace=True, today='2026-11-16', checked=checked(24, 'b'))
        report = pack_review.review(self.pack)
        self.assertEqual(2, len(report.previous))
        for text in ('Same article as the current pack.', 'Restoring affects 3 Video/short.srt.', '42 distinct entries.'):
            self.assertIn(text, '\n'.join(report.lines()))
            self.assertIn(text, pack_review.version_details(report))
        (self.pack / '3 Video/short.srt').unlink()
        damaged = pack_review.review(self.pack)
        self.assertEqual(1, damaged.status)
        self.assertTrue(all('distinct entries.' in v.excerpt for v in damaged.previous))

    def test_unfinished_work_is_named_without_unlocking_or_offering_a_partial_restore(self):
        marker = self.pack / build.MANIFEST
        original = marker.read_bytes()
        with pack_integrity.pack_lock(self.out, self.pack.name):
            lock = pack_integrity.lock_path(self.out, self.pack.name)
            waiting = pack_review.review(self.pack)
            self.assertEqual(2, waiting.status)
            self.assertIn(lock.name, pack_review.render(waiting))
            stage = self.out / '.building-example' / 'pack'
            shutil.copytree(self.pack, stage)
            self.assertIn('Files match the staged manifest', '\n'.join(pack_review.review(self.pack).lines()))
            (stage / '3 Video/short.srt').unlink()
            report = pack_review.review(self.pack)
            self.assertIn('Incomplete or changed files', pack_review.render(report))
            self.assertEqual([], report.previous)
            self.assertTrue(lock.is_dir())
            self.assertEqual(original, marker.read_bytes())
        self.assertEqual(2, pack_review.review(self.pack).status)
        stage.parent.rename(self.root / 'aside')
        self.assertEqual(0, pack_review.review(self.pack).status)

    def test_identical_replay_on_another_day_cannot_refresh_old_files(self):
        path = self.root / 'post.json'
        original = (self.pack / build.MANIFEST).read_bytes()
        receipt = making.pack_patch(self.pack)
        rebuilt = build.build(path, self.out, replace=True, checked=checked(42), today='2026-11-18')
        self.assertNotIn('previous', rebuilt)
        self.assertEqual(original, (self.pack / build.MANIFEST).read_bytes())
        self.assertEqual(receipt, making.pack_patch(self.pack))
        self.assertEqual(2, pack_review.review(self.pack, 1, date(2026, 11, 18)).status)
        self.assertEqual([self.pack], list(self.out.iterdir()))
        # A real change confined to the generated instructions still needs a new version.
        post = json.loads(path.read_text(encoding='utf-8'))
        post['links'] = {'Article': 'https://example.test/register'}
        path.write_text(json.dumps(post), encoding='utf-8')
        changed = build.build(path, self.out, replace=True, checked=checked(42), today='2026-11-18')
        self.assertIn('previous', changed)
        self.assertIn(post['links']['Article'], (self.pack / build.POST_README).read_text(encoding='utf-8'))
        report = pack_review.review(self.pack, 1, date(2026, 11, 18))
        self.assertEqual(0, report.status)
        self.assertIn('Only READ ME.txt differs', pack_review.render(report))

    def test_reused_alt_text_and_title_after_correcting_the_other_channel_words(self):
        def prepare(total, day, title, alt):
            post = with_draft(fixture(self.root, total, PIECE), total, f'2026-11-{day}T06:00:00Z')
            path = self.root / 'manifest.draft.json'
            draft = json.loads(path.read_bytes())
            draft['schema'] = piece_manifest.SCHEMA_TITLED
            draft['channels']['linkedin'].update(title=title, alt_text=[alt])
            path.write_bytes(piece_manifest.encode(draft))
            return build.build(post, self.out, replace=True, checked=checked(total, 'a' if total == 42 else 'b'))

        prepare(42, 15, '42 entries', '42 distinct entries.')
        prepare(24, 16, '42 entries', '42 distinct entries.')
        result = pack_review.review(self.pack)
        self.assertEqual(2, result.status)
        self.assertCountEqual(['Channel title · linkedin', 'Alt text · linkedin · vertical_cover'], result.reused)
        prepare(24, 17, '24 entries', '42 distinct entries.')
        self.assertEqual(['Alt text · linkedin · vertical_cover'], pack_review.review(self.pack).reused)
        prepare(24, 18, '24 entries', '24 distinct entries.')
        self.assertEqual(0, pack_review.review(self.pack).status)

    def test_missing_and_changed_derivatives_block_both_reports_and_plans(self):
        original = self.social.read_bytes()
        for replacement in (None, b'x' * len(original)):
            self.social.unlink() if replacement is None else self.social.write_bytes(replacement)
            with self.assertRaisesRegex(making.MakingError, 'carousel-copy'):
                making.pack_patch(self.pack)
            with self.assertRaisesRegex(send.SendError, 'carousel-copy'):
                send.plan(self.pack, purpose='An extra file.')
        self.social.write_bytes(original)
        with self.assertRaisesRegex(making.MakingError, 'another piece'):
            making.pack_patch(self.pack, piece_id='different')
        with self.assertRaisesRegex(send.SendError, 'destination'):
            send.plan(self.pack, prefix='3 Posts/elsewhere')

    def test_replay_and_filing_check_the_same_build(self):
        receipt = making.pack_patch(self.pack)['pack']
        self.assertEqual(receipt['packed_at'], '2026-11-16T00:00:00Z')
        self.assertEqual(receipt['pack_sha256'], build.sha256_of(self.pack / build.MANIFEST))
        planned = send.plan(self.pack)
        record = {'making': {'pack': {**receipt, 'parent_sha256': 'a' * 64}}, 'pack_current': True,
                  'checked_article': checked(42)}
        send.check_piece(planned, PIECE, lambda _: record)
        for stale in ({**record, 'checked_article': checked(42, 'b')}, {**record, 'making': {'pack': receipt}},
                      {**record, 'checked_article': None}, {**record, 'pack_current': False}, {'making': {}, 'pack_current': True}, {}):
            with self.assertRaisesRegex(send.SendError, 'record this build'):
                send.check_piece(planned, PIECE, lambda _: stale)
        with self.assertRaisesRegex(send.SendError, 'could not be checked'):
            send.check_piece(planned, PIECE, lambda _: (_ for _ in ()).throw(TimeoutError('offline')))
        last = planned[-1][1]
        last.write_bytes(b'changed between plan and transfer')
        fake = send.FakeEngine()
        with self.assertRaisesRegex(send.SendError, 'changed after verification'):
            send.send(planned, fake)
        self.assertFalse(fake.calls)

    def test_recovery_candidate_survives_a_partial_current_pack(self):
        update = build.build(fixture(self.root, 24, PIECE), self.out, replace=True, today='2026-11-17', checked=checked(24, 'b'))
        self.social.unlink()
        review = self.cli('--report', 'damage.html')
        self.assertEqual(1, review.returncode)
        self.assertIn(update['previous'], review.stderr)
        self.assertIn('Missing file', (self.root / 'damage.html').read_text(encoding='utf-8'))
        with self.assertRaisesRegex(send.SendError, 'previous'):
            send.plan(self.out / update['previous'] / 'pack', prefix='3 Posts/' + self.pack.name, purpose='Original.')
        build.restore_pack(self.out, update['previous'])
        restored = pack_review.review(self.pack)
        self.assertEqual(0, restored.status)
        self.assertTrue(restored.refused)
        self.assertTrue(self.social.is_file())

    def test_report_is_private_non_executable_and_never_overwrites_files(self):
        edit = self.root / 'revision.md'
        edit.write_text('<script>alert(1)</script> The register has 24 entries.', encoding='utf-8')
        dest = self.root / 'one.html'
        run = self.cli('--compare', str(edit), '--report', str(dest))
        self.assertEqual(2, run.returncode, run.stderr)
        self.assertIn('Next', run.stdout)
        self.assertIn('Nothing sent.', run.stdout)
        html = dest.read_text(encoding='utf-8')
        self.assertNotIn('<script>', html)
        self.assertIn('&lt;script&gt;', html)
        self.assertIn("default-src 'none'", html)
        if os.name != 'nt':
            self.assertEqual(0o600, dest.stat().st_mode & 0o777)
        self.assertEqual(1, self.cli('--report', str(dest)).returncode)
        self.assertEqual(html, dest.read_text(encoding='utf-8'))
        self.assertEqual(1, self.cli('--report', str(self.pack / 'review.html')).returncode)
        self.assertFalse((self.pack / 'review.html').exists())

    def test_full_figures_in_the_review(self):
        for old, new in (('$15.50', '$15.40'), ('1,402,000', '1,405,000'), ('−60%', '−20%'), ('42', '24'),
                         ('2026-12-21', '2026-12-22'), ('€42.10', '€42.90'), ('2', '24')):
            with self.subTest(number=old):
                before, after = 'The total is ' + old + '.', 'The total is ' + new + '.'
                parts = pack_review.difference(before, after)
                self.assertEqual([old, new], [part[1] for part in parts])
                result = pack_review.Review(self.pack, before=before, after=after, compared=True)
                self.assertIn(old, result.message()[1])
                self.assertIn('<mark>' + new + '</mark>', pack_review.render(result))
                self.assertIn('Before    ' + before, result.lines())

    def test_checked_build_requires_a_current_matching_parent_and_an_intact_draft(self):
        marker = self.pack / build.MANIFEST
        original = marker.read_bytes()
        post = fixture(self.root, 24, PIECE)
        for check in (None, checked(42), {}, checked(24, 'x')):
            with self.assertRaises(build.PackError):
                build.build(post, self.out, replace=True, checked=check)
        with_draft(post, 24, '2026-11-16T09:00:00Z', 'another-piece')
        with self.assertRaisesRegex(build.PackError, 'another piece'):
            build.build(post, self.out, replace=True, checked=checked(24, 'b'))
        (self.root / 'manifest.draft.json').write_text('{}', encoding='utf-8')
        with self.assertRaisesRegex(build.PackError, 'draft is incomplete'):
            build.build(post, self.out, replace=True, checked=checked(24, 'b'))
        self.assertEqual(marker.read_bytes(), original)
        self.assertFalse(list(self.out.glob('.previous-*')))

    def test_review_catches_reused_channel_words_and_assets_after_qa_date_change(self):
        post = fixture(self.root, 42, PIECE)
        with_draft(post, 42, '2026-11-15T06:00:00Z')
        build.build(post, self.out, replace=True, checked=checked(42))
        post = fixture(self.root, 24, PIECE)
        with_draft(post, 42, '2026-11-15T06:00:00Z')
        with self.assertRaisesRegex(build.PackError, 'Repeat QA'):
            build.build(post, self.out, replace=True, checked=checked(24, 'b'))
        post = fixture(self.root, 24, PIECE)
        with_draft(post, 42, '2026-11-15T09:00:00Z')
        build.build(post, self.out, replace=True, checked=checked(24, 'b'))
        review = pack_review.review(self.pack)
        self.assertEqual(2, review.status)
        self.assertIn('Channel text · linkedin', review.reused)
        self.assertIn('Draft asset · vertical_cover', review.reused)
        self.assertIn('Check the reused files.', pack_review.render(review))

    def test_partial_corrections_keep_reminding_the_editor_about_outdated_assets(self):
        old_slides = self.social.read_bytes()
        old_captions = (self.root / 'short.srt').read_bytes()
        post = fixture(self.root, 24, PIECE)
        (self.root / 'short.srt').write_bytes(old_captions)
        (self.root / 'carousel-copy.txt').write_bytes(old_slides)
        build.build(post, self.out, replace=True, checked=checked(24, 'b'))
        self.assertEqual(2, len(pack_review.review(self.pack).reused))
        post = fixture(self.root, 24, PIECE)
        (self.root / 'carousel-copy.txt').write_bytes(old_slides)
        build.build(post, self.out, replace=True, checked=checked(24, 'b'))
        check = self.cli('--report', str(self.root / 'part.html'))
        self.assertEqual(check.returncode, 2)
        self.assertIn('Reused    4 Social/carousel-copy.txt', check.stdout)
        self.assertIn('4 Social/carousel-copy.txt', (self.root / 'part.html').read_text(encoding='utf-8'))
        build.build(fixture(self.root, 24, PIECE), self.out, replace=True, checked=checked(24, 'b'))
        self.assertEqual(self.cli().returncode, 0)
        build.build(post, self.out, replace=True, checked=checked(24, 'c'))
        review = pack_review.review(self.pack)
        self.assertTrue(review.new_check)
        self.assertIn('source check changed', review.message()[1])
        self.assertEqual(2, review.status)

    def test_rewritten_copy_points_to_the_earlier_quantity_and_each_location(self):
        self.pack = rewritten_copy(self.root, self.root / 'rewritten')
        marker = (self.pack / build.MANIFEST).read_bytes()
        report = self.root / 'earlier.html'
        run = self.cli('--report', str(report))
        self.assertEqual(run.returncode, 2, run.stdout)
        self.assertNotIn('Reused    ', run.stdout)
        page = report.read_text(encoding='utf-8')
        for name, n in [('3 Video/short.srt', 3), ('4 Social/carousel-copy.txt', 4),
                        ('Channel text · linkedin', 2), ('Channel title · linkedin', 1), ('Alt text 1 · linkedin', 1)]:
            self.assertIn(f'{name} · line {n} · 42 distinct entries (article: 24 distinct entries)', run.stdout)
            self.assertIn(f'<bdi>{name}</bdi> · line {n}', page)
        self.assertEqual(5, run.stdout.count('Wording   '))
        self.assertEqual(1, run.stdout.count('Check     '))
        self.assertIn('5 lines still say “42 distinct entries”.', run.stdout)
        self.assertIn('A quote or a comparison can be intentional.', page)
        self.assertNotIn('offline-fixture-no-lookup', page)
        self.assertNotIn('offline-fixture-no-lookup', run.stdout)
        self.assertEqual(marker, (self.pack / build.MANIFEST).read_bytes())
        self.assertEqual(2, pack_review.review(self.pack, compare=self.root / 'carousel-copy.txt').status)

    def test_rewriting_the_words_twice_cannot_hide_the_earlier_count(self):
        for n in (1, 2):
            post = fixture(self.root, 24, PIECE)
            text = f'Version {n}.\nThe file contains 42 distinct entries in 42 rows.'
            (self.root / 'carousel-copy.txt').write_text(text, encoding='utf-8')
            build.build(post, self.out, replace=True, checked=checked(24, 'b'))
            result = pack_review.review(self.pack)
            self.assertEqual(2, result.status)
            self.assertEqual(['42 distinct entries'], [m.wording for m in result.mentions])
            self.assertIn('One line still says “42 distinct entries”.', result.lines())
            self.assertEqual(result.previous[-1].digest[:12], result.mention_version)
        build.build(fixture(self.root, 24, PIECE), self.out, replace=True, checked=checked(24, 'b'))
        self.assertEqual(0, pack_review.review(self.pack).status)

    def test_quantities_do_not_borrow_digits_or_assume_one_meaning_for_a_count(self):
        post = fixture(self.root, 24, PIECE)
        decoys = ['142', '£42', '42%', 'R-42', '−42', '42,000', '42.00', '2026-12-42']
        path = self.root / 'carousel-copy.txt'
        path.write_text('\n'.join([n + ' distinct entries.' for n in decoys] +
                                  ['42 rows.', '42 distinct groups.', '42.\nDistinct entries.']), encoding='utf-8')
        build.build(post, self.out, replace=True, checked=checked(24, 'b'))
        self.assertEqual(0, pack_review.review(self.pack).status)
        for current in ['24 distinct entries. 42 distinct entries.', '42 distinct groups. 24 distinct entries.',
                        '24 distinct entries. 35 distinct entries.', 'No count here.']:
            self.assertFalse(pack_phrases._changed(article(42), current))
        self.assertEqual({('42', ('distinct', 'entries')): '24 DISTINCT ENTRIES'},
                         pack_phrases._changed(article(42), '24 DISTINCT ENTRIES.'))

    def test_wording_limits_and_change_during_read_never_show_unchecked_copy(self):
        for data in (b'\xff', b'x' * (256 * 1024 + 1)):
            post = fixture(self.root, 24, PIECE)
            (self.root / 'carousel-copy.txt').write_bytes(data)
            build.build(post, self.out, replace=True, checked=checked(24, 'b'))
            view = pack_review.review(self.pack)
            self.assertFalse(view.mentions)
            self.assertIn('Check the original', view.mention_note)
            self.assertIn('Manual check', pack_review.mention_details(view))
            self.assertIn(view.mention_note, pack_review.render(view))
        current = pack_review.review(self.pack).current
        (self.pack / '3 Video/short.srt').write_text('Private 42 distinct entries.', encoding='utf-8')
        with self.assertRaisesRegex(build.PackError, 'changed during review'):
            pack_phrases.earlier_quantities(current, article(42))

    def test_long_lists_identify_the_limit_and_preserve_the_first_line_numbers(self):
        post = fixture(self.root, 24, PIECE)
        (self.root / 'carousel-copy.txt').write_text('42 distinct entries.\n' * 49, encoding='utf-8')
        build.build(post, self.out, replace=True, checked=checked(24, 'b'))
        view = pack_review.review(self.pack)
        self.assertEqual(2, view.status)
        self.assertEqual(list(range(1, 49)), [m.line for m in view.mentions])
        self.assertIn('At least 48 lines still say', view.message()[1])
        self.assertIn('Check the original', view.mention_note)
        found, note = pack_phrases.earlier_quantities(view.current, 'x' * 262145)
        self.assertEqual([], found)
        self.assertIn('Check the original', note)

    def test_reintroduced_captions_from_two_checks_ago_stay_visible(self):
        captions = self.root / 'short.srt'
        original = captions.read_bytes()
        post = fixture(self.root, 24, PIECE)
        build.build(post, self.out, replace=True, checked=checked(24, 'b'))
        self.assertEqual(0, pack_review.review(self.pack).status)
        captions.write_bytes(original)
        slides = self.root / 'carousel-copy.txt'
        slides.write_bytes(slides.read_bytes() + b'\n')
        build.build(post, self.out, replace=True, checked=checked(24, 'c'))
        report = pack_review.review(self.pack)
        self.assertEqual(2, report.status)
        self.assertEqual(['3 Video/short.srt'], report.reused)

    def test_restore_with_a_short_code_needs_one_unambiguous_verified_manifest(self):
        marker = self.pack / build.MANIFEST
        original = marker.read_bytes()
        update = build.build(fixture(self.root, 24, PIECE), self.out, replace=True, checked=checked(24, 'b'))
        code = hashlib.sha256(original).hexdigest()[:12]
        review = pack_review.review(self.pack)
        self.assertIn('--restore ' + code, pack_review.render(review))
        collision = self.out / ('.previous-' + code + '0' * 52 + '-second')
        collision.mkdir()
        with self.assertRaisesRegex(build.PackError, 'one version'):
            build.restore_pack(self.out, code)
        collision.rmdir()
        self.assertEqual(code, pack_review.verified_version(self.out, code)[-1][:12])
        restored = build.restore_pack(self.out, code.upper())
        self.assertEqual(original, marker.read_bytes())
        self.assertNotEqual(restored['previous'], update['previous'])
        self.assertNotIn(code, [prior.digest[:12] for prior in pack_review.review(self.pack).previous])

    def test_malformed_metadata_has_a_readable_refusal(self):
        marker = self.pack / build.MANIFEST
        full = json.loads(marker.read_text(encoding='utf-8'))
        for invalid in (dict(full, piece_id=[]), dict(full, headline='\udcff'), dict(full, packed_at='2100-01-01T00:00:00Z',
                                                                              packed_on='2100-01-01')):
            marker.write_text(json.dumps(invalid), encoding='utf-8')
            review = pack_review.review(self.pack)
            self.assertEqual(1, review.status)
            self.assertIn('Keep this pack on hold.', pack_review.render(review))

    def test_old_or_unbound_pack_never_reaches_the_engine(self):
        marker = self.pack / build.MANIFEST
        full = json.loads(marker.read_text(encoding='utf-8'))
        legacy = {k: v for k, v in full.items() if not k.startswith('checked_')}
        with patch.object(making, 'read', side_effect=AssertionError('server read')), \
                patch.object(send, 'Engine', side_effect=AssertionError('upload')), \
                patch.object(sys, 'argv', ['send.py', str(self.pack)]):
            for record in (dict(full, piece_id=None), dict(legacy, piece_id=None), legacy):
                marker.write_text(json.dumps(record), encoding='utf-8')
                with self.assertRaisesRegex(SystemExit, 'piece ID and current check'):
                    send.main()
        marker.write_text(json.dumps({'library_prefix': full['library_prefix'],
                                      'files': [dict(path=f['path'], purpose=f['purpose']) for f in full['files']]}), encoding='utf-8')
        with self.assertRaises(send.SendError):
            send.plan(self.pack)

    def test_loose_folder_cannot_include_a_nested_pack_a_subset_or_a_private_review(self):
        args = dict(prefix=send.BRAND_KIT, purpose='Review copy.')
        for path in [self.out, self.pack / '4 Social']:
            with self.assertRaisesRegex(send.SendError, 'pack'):
                send.plan(path, **args)
        folder = self.root / 'loose'
        folder.mkdir()
        pack_review.write_report(pack_review.review(self.pack), folder / 'review.html')
        with self.assertRaisesRegex(send.SendError, 'private review'):
            send.plan(folder, **args)
        (folder / 'review.html').rename(folder / 'slide-copy.txt')
        with self.assertRaisesRegex(send.SendError, 'private review'):
            send.plan(folder, **args)

    def test_first_rename_fails_without_an_empty_archive_or_lost_work(self):
        marker = self.pack / build.MANIFEST
        before = marker.read_bytes()
        with patch.object(Path, 'rename', side_effect=PermissionError('open file')), self.assertRaises(PermissionError):
            build.build(fixture(self.root, 24, PIECE), self.out, replace=True, checked=checked(24, 'b'))
        self.assertEqual(marker.read_bytes(), before)
        self.assertEqual([self.pack], list(self.out.iterdir()))
        self.assertEqual([], pack_review.review(self.pack).previous)

    def test_bad_source_and_failed_reads_leave_the_current_pack_intact(self):
        source = self.root / 'post.json'
        with patch.object(making, 'read', side_effect=making.MakingError('timeout')):
            with self.assertRaisesRegex(build.PackError, 'could not be read'):
                build.build_context(source)
        for value in (None, False, [], 42):
            source.write_text(json.dumps(value), encoding='utf-8')
            self.assertEqual('', making.piece_id_of(source))
            with self.assertRaisesRegex(build.PackError, 'JSON object'):
                build.build(source, self.out, replace=True)
        self.assertEqual(0, pack_review.review(self.pack).status)

    def test_no_network_for_local_inspection_and_dry_run(self):
        with patch.object(making, 'read', side_effect=AssertionError('server read')), \
                patch.object(send, 'Engine', side_effect=AssertionError('upload')), \
                patch.object(sys, 'argv', ['send.py', str(self.pack), '--dry-run']), patch('builtins.print'):
            send.main()
        edit = self.root / 'edit.md'
        self.assertEqual(1, self.cli('--compare', str(edit)).returncode)
        edit.write_bytes(b' \n')
        self.assertEqual(1, self.cli('--compare', str(edit)).returncode)
        edit.write_bytes(article(42).replace('\n', '\r\n').encode('utf-8-sig') + b'\r\n')
        self.assertEqual(0, self.cli('--compare', str(edit)).returncode)
        self.assertEqual(2, self.cli('--max-days', '0').returncode)


if __name__ == '__main__':
    if len(sys.argv) == 3 and sys.argv[1] == '--demo':
        path = Path(sys.argv[2]).resolve()
        try:
            rehearse(path)
        except (OSError, ValueError) as error:
            sys.exit(f'Choose a new, private folder. {error}')
        print(f'Open {path / "01-check-the-edit.html"}, then 02-review-the-files.html, 03-interrupted-build.html '
              'and 04-check-the-forecast.html. Synthetic files only. Nothing sent.')
    else:
        unittest.main()
