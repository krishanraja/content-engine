#!/usr/bin/env python3
"""send: sends files to the engine's library, for Krish's always-on Windows
machine to write into his makeyourmindup asset library on Drive.

Krish, 2026-10-06: "make sure the brand kit is always updated here [the
library's Drive folder]", then "I want every single asset in there, permanent
and for individual posts, categorized properly, clear what to use them for,
and every new post gets its own new folder with all assets including the
article HTML I can copy paste, video scripts, etc etc".

    python send.py PACK                               a post's pack from build.py
    python send.py FOLDER --as "1 Brand kit (permanent)/Channel art" --purpose "..."
    python send.py --brand-kit KIT                    the unpacked brand kit, or its .zip
    python send.py ... --dry-run                      show what would be sent, send nothing
    python send.py --self-test

For each file it works out the sha256, asks the engine for an upload URL
(POST /api/library/upload-url), puts the bytes there and confirms
(POST /api/library/confirm). A file the library already has at that path is
skipped. Every path is checked against the library's rule first, and if one
fails nothing is sent.

It authenticates exactly as scripts/engine.py does, with that file's own code:
the engine key from ENGINE_OPERATOR_TOKEN, or on Krish's Windows machines from
Windows Credential Manager. The key is never printed.

The architecture doc's rule 0a.5 says agents never write into Krish's Drive.
This is his explicit instruction for this one folder, carried out by his own
machine (scripts/library-sync.ps1), and it covers that folder only.
"""
import argparse
import contextlib
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parent / 'covers'))
import bill_cards  # noqa: E402  the News Bill's one gate on every way out
import engine  # noqa: E402  scripts/engine.py: the engine's address and key
import library  # noqa: E402
import making  # noqa: E402  records the send on the piece's board row
from library import BRAND_KIT, LibraryError  # noqa: E402

from pack_integrity import ARCHIVED, MANIFEST, PackError, cover_notes, current_pack, has_article, pack_lock, private_review, sha256_of  # noqa: E402
CLUTTER = {'thumbs.db', 'desktop.ini', '__pycache__'}
KIT_FOLDER = 'makeyourmindup-brand-kit'  # the folder inside the published kit's zip
# What each part of the brand kit is for, by its first folder (lower case). The v5 kit (krishanraja/makeyourmindup
# brand-kit/makeyourmindup-brand-kit.zip, built by scripts/brand-kit-v5/build.py) has four: logos, fonts, colours and
# Channel art. The v4 parts (guidelines, tokens, photography, applications) went with the v5 lock (25 Nov 2026).
BRAND_KIT_PURPOSES = {
    'logos': 'An official logo file. Use it as it is: never redraw, retype or tilt the logo.',
    'fonts': 'A brand font, with its open licence. Install it to set type in the house style.',
    'colours': 'The colour palette, with every colour\'s code, and the colour tokens for code and design tools.',
    'channel art': 'A profile image or banner for one channel, or the bios and descriptions, ready to upload as it is.',
}
BRAND_KIT_DEFAULT = 'Part of the makeyourmindup brand kit.'

PLAIN = {  # the engine's answers, in plain words
    'unauthorized': 'the engine refused the key. Check ENGINE_OPERATOR_TOKEN (WORKBENCH.md, "Pick up from any tool")',
    'library_store_unconfigured': 'the engine has no storage address set',
    'library_store_unavailable': "the engine's library storage cannot be reached, or its bucket is missing (has the migration been applied?)",
    'library_store_misconfigured': "the engine's library bucket is not set up as the migration sets it",
    'library_index_unavailable': "the engine's library list cannot be read",
    'library_file_too_large': f'the file is over the library\'s {library.MAX_BYTES // (1024 * 1024)} MiB a file',
    'library_file_conflict': 'the library holds a file with this sha256 and a different size',
    'library_object_conflict': 'the stored bytes do not match this file',
    'library_object_missing': 'the upload did not arrive',
    'library_file_not_found': 'the engine has no record of this file',
    'rate_limited': 'too many requests at once; wait a minute and send again (files already sent are skipped)',
}


class SendError(RuntimeError):
    """A reason to stop, in words a person can act on."""


def hashes(path):
    sha, md5 = hashlib.sha256(), hashlib.md5()
    with open(path, 'rb') as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b''):
            sha.update(block)
            md5.update(block)
    return sha.hexdigest(), md5.hexdigest()


def size_text(n):
    for unit in ('bytes', 'KB', 'MB', 'GB'):
        if n < 1000 or unit == 'GB':
            return f'{n} {unit}' if unit == 'bytes' else f'{n:.1f} {unit}'
        n /= 1000


def default_client(environ=os.environ):
    """Who is sending, as the engine records it: codex inside Codex, else claude_code."""
    return 'codex' if any(name.startswith('CODEX') for name in environ) else 'claude_code'


# ---------------------------------------------------------------- what to send

def walk(folder):
    """Every file under folder, as (relative posix path, Path), in order.
    Hidden files and folders, and the clutter Windows leaves, are left out."""
    found = []
    for path in Path(folder).rglob('*'):
        relative = PurePosixPath(*path.relative_to(folder).parts)
        if path.name in (MANIFEST, ARCHIVED) and path.parent != folder and not any(
                part.startswith('.') for part in relative.parts[:-1]):
            raise SendError('This folder contains another pack. Choose one complete current pack.')
        if any(part.startswith('.') or part.lower() in CLUTTER for part in relative.parts):
            continue
        if path.is_symlink():
            raise SendError('Use the original files. A link cannot be sent.')
        if path.is_file():
            if private_review(path):
                raise SendError('Keep private review reports outside the files for delivery.')
            found.append((str(relative), path))
    # Sorted by the posix path, so the order is the same on every machine:
    # Windows compares its own paths without regard to case.
    return sorted(found, key=lambda item: item[0])


def kit_root(folder):
    """The kit's own folder: the one given, or the makeyourmindup-brand-kit
    folder inside it when that is all it holds (the zip unpacked as it comes)."""
    folder = Path(folder)
    visible = [p for p in folder.iterdir() if not p.name.startswith('.')]
    if len(visible) == 1 and visible[0].is_dir() and visible[0].name == KIT_FOLDER:
        return visible[0]
    return folder


def unzip(zip_path, into):
    """Unpacks a zip into a new folder, refusing any entry that would land
    outside it."""
    into = Path(into).resolve()
    with zipfile.ZipFile(zip_path) as archive_file:
        for info in archive_file.infolist():
            name = info.filename
            parts = PurePosixPath(name).parts
            if '\\' in name or name.startswith('/') or re.match(r'[A-Za-z]:', name) or '..' in parts:
                raise SendError(f'the zip holds "{name}", which would land outside the kit: it is not unpacked')
            target = (into / Path(*parts)).resolve() if parts else into
            if target != into and into not in target.parents:
                raise SendError(f'the zip holds "{name}", which would land outside the kit: it is not unpacked')
            if info.is_dir():
                target.mkdir(parents=True, exist_ok=True)
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            with archive_file.open(info) as source, open(target, 'wb') as out:
                shutil.copyfileobj(source, out)
    return into


def brand_kit_purpose(relative):
    first = relative.split('/', 1)[0].lower() if '/' in relative else ''
    return BRAND_KIT_PURPOSES.get(first, BRAND_KIT_DEFAULT)


def tall_meme_problems(relative, path):
    """A 1080x1920 meme (its name says meme) is held to scripts/layout_centre.py before it is filed; [] otherwise."""
    if 'meme' not in str(relative).lower() or Path(path).suffix.lower() not in ('.png', '.jpg', '.jpeg', '.mp4', '.mov'):
        return []
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    import layout_centre
    try:
        if Path(path).suffix.lower() in ('.mp4', '.mov'):
            import subprocess
            size = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height',
                                   '-of', 'csv=p=0', str(path)], capture_output=True, text=True).stdout.strip()
            w, h = (int(x) for x in size.split(',')[:2])
        else:
            from PIL import Image
            with Image.open(path) as im:
                w, h = im.size
    except (OSError, ValueError, ImportError):
        return []
    if w * 16 != h * 9:
        return []
    return layout_centre.check([str(path)])


def is_edition(data):
    """The separate edition writer supplies only its two filenames and their purposes."""
    if set(data) != {'library_prefix', 'files'}:
        return False
    cfg = json.loads((library.ROOT / 'config/weekly-edition.json').read_text(encoding='utf-8'))
    prefix = data['library_prefix']
    if not isinstance(prefix, str) or not prefix.startswith(library.POSTS + '/'):
        return False
    name = prefix[len(library.POSTS) + 1:]
    expected = cfg['library']['folder'].format(edition_date=name[:10], name=cfg['name'])
    return (library.is_post_folder(name) and name == expected and len(data['files']) == 2
            and {entry['path'] for entry in data['files']} == {cfg['library']['draft'], cfg['library']['preview']})


class TransferPlan(list):
    """Keep the pack identity with its three-column file list through preflight and transfer."""

    def __init__(self):
        super().__init__()
        self.pack = {}
        self.digest = None
        self.expected = {}


def plan(folder, prefix=None, purpose=None, brand_kit=False, lib=library.MAKEYOURMINDUP):
    """[(library path, Path, purpose)] for everything in folder, checked
    against the library's rule. Raises SendError listing every problem."""
    folder = Path(folder)
    if not folder.is_dir():
        raise SendError(f'{folder} is not a folder')
    planned = TransferPlan()
    if (folder / ARCHIVED).exists() or any(p.name.startswith(('.building-', '.restoring-', '.previous-'))
                                            for p in folder.resolve().parents):
        raise SendError('A previous or unfinished pack cannot be sent. Restore and verify it first.')
    if any((p / MANIFEST).exists() or (p / ARCHIVED).exists() for p in folder.resolve().parents):
        raise SendError('Choose the whole current pack so every file can be verified together.')
    manifest = {}
    marker = folder / MANIFEST
    if not marker.is_file() and library.is_post_folder(folder.name) and (folder / library.POST_README).exists():
        raise SendError('This pack has lost its manifest. Restore or rebuild it before sending.')
    if marker.is_symlink():
        raise SendError('A pack manifest cannot be a link.')
    if marker.is_file():
        try:
            data = json.loads(marker.read_text(encoding='utf-8'))
            # The edition has an unversioned purpose list. A post pack always
            # has a schema, size and hash for every file, including the READ ME.
            if not isinstance(data, dict) or not isinstance(data.get('files'), list):
                raise SendError('The manifest is incomplete. Rebuild it before sending.')
            if not is_edition(data):
                data, planned.digest = current_pack(folder)
                if (prefix and prefix.strip().strip('/') != data['library_prefix']) or brand_kit or data.get('library'):
                    raise SendError('This pack has its own library destination. Check its post folder.')
                planned.expected = {folder / item['path']: item['sha256'] for item in data['files']}
            elif (prefix and prefix.strip().strip('/') != data['library_prefix']) or brand_kit:
                raise SendError('The weekly edition has its own library destination.')
            planned.pack = data
            manifest = {item['path']: item['purpose'] for item in data['files']}
            prefix = prefix or data.get('library_prefix')
            lib = data.get('library') or lib
        except (OSError, ValueError, KeyError, TypeError, RuntimeError) as error:
            raise SendError(f'Check the pack before sending. {error}') from error
    if lib not in library.LIBRARIES:
        raise SendError(library.explain('library_unknown'))
    if brand_kit:
        prefix = prefix or BRAND_KIT
    if not prefix and lib == library.HEARTSIDE:
        raise SendError('say which post these are, with --as "Posts/<post id>" (for example Posts/F01)')
    if not prefix:
        raise SendError('say where in the library these go, with --as: "1 Brand kit (permanent)", '
                        '"1 Brand kit (permanent)/Channel art" or "3 Posts/<post folder>"')
    prefix = prefix.strip().strip('/')
    files = walk(folder)
    if not files:
        raise SendError(f'{folder} has no files to send')
    problems = []
    for relative, path in files:
        target = f'{prefix}/{relative}'
        why = manifest.get(relative) or purpose or (brand_kit_purpose(relative) if brand_kit else None)
        code = library.refusal(target, lib)
        if code:
            problems.append(f'  {target}\n    cannot go into the {lib} library: {library.explain(code, lib)}')
        elif not why:
            problems.append(f'  {target}\n    says nothing about what it is for: rebuild the pack with build.py, or give --purpose')
        elif path.stat().st_size > library.MAX_BYTES:
            problems.append(f'  {target}\n    is over the library\'s {library.MAX_BYTES // (1024 * 1024)} MiB a file')
        elif path.stat().st_size == 0:
            problems.append(f'  {target}\n    is empty')
        planned.append((target, path, why))
        centre = tall_meme_problems(relative, path)
        if centre:
            problems.append(f'  {target}\n    is a tall meme that is not centred on the screen (Ruling, Krish, 2026-11-15):\n      '
                            + '\n      '.join(centre))
    # A picture or a cut in the News Bill look is sent only when a named reader has answered its cards. A dry run says so too.
    held = bill_cards.refusal([(target, path) for target, path, _ in planned], root=folder)
    if held:
        problems.append(f'  {held}')
    if planned.pack and not planned.digest and set(manifest) != {relative for relative, _ in files}:
        raise SendError('The weekly edition needs exactly its preview and draft.')
    if planned.digest and set(planned.expected) != {path for _, path, _ in planned}:
        raise SendError('The files to send differ from the verified pack. Build it again.')
    if problems:
        raise SendError('nothing was sent, because:\n' + '\n'.join(problems))
    return planned


# ---------------------------------------------------------------- the engine

RETRY_WAITS = (2, 4, 8, None)  # seconds before each retry; None is the last try


class Engine:
    """The engine's library routes on the engine key, through scripts/engine.py."""

    def __init__(self, client):
        try:
            self.token = engine.operator_key()
        except engine.NoKey as no_key:
            raise SendError(str(no_key))
        self.client = client

    def post(self, path, body):
        # Retried here so no session writes its own retry loop (G7). Safe: a repeated upload answers 409, which
        # the send treats as landed, and confirm checks the bytes.
        for wait in RETRY_WAITS:
            try:
                status, text = engine.call('POST', path, {**body, 'client': self.client}, self.token, timeout=120)
            except engine.Unreachable as unreachable:
                if wait is None:
                    raise SendError(str(unreachable))
                time.sleep(wait)
                continue
            if status >= 500 and wait is not None:
                time.sleep(wait)
                continue
            break
        try:
            return status, json.loads(text)
        except json.JSONDecodeError:
            return status, {'ok': False, 'error': {'code': f'http_{status}'}}

    def put(self, url, path, headers):
        parts = urlsplit(url)
        if parts.scheme != 'https' or parts.username or parts.password or parts.fragment \
                or not parts.path.startswith('/storage/v1/object/upload/sign/'):
            raise SendError('the engine gave an upload address that is not its signed storage upload: nothing was put')
        size = path.stat().st_size
        with open(path, 'rb') as handle:
            request = urllib.request.Request(url, data=handle, method='PUT',
                                             headers={**headers, 'Content-Length': str(size)})
            for wait in RETRY_WAITS:
                handle.seek(0)
                try:
                    with urllib.request.urlopen(request, timeout=600) as response:
                        return response.status
                except urllib.error.HTTPError as error:
                    if error.code < 500 or wait is None:
                        return error.code
                except urllib.error.URLError as error:
                    if wait is None:
                        raise SendError(f'the upload could not reach storage ({error.reason})')
                time.sleep(wait)


def refusal_text(status, body):
    error = body.get('error') if isinstance(body, dict) else None
    code = error.get('code') if isinstance(error, dict) else error
    reason = error.get('reason') if isinstance(error, dict) else None
    words = PLAIN.get(code, f'the engine answered {status}')
    if reason:
        words = f'{library.explain(reason)} ({reason})'
    return f'{words} [{code or status}]'


def send(planned, engine_api, out=print, lib=library.MAKEYOURMINDUP):
    """Sends each planned file. Returns {'sent', 'already', 'confirmed_only'}.
    A request names its library only when it is not makeyourmindup, the engine's default."""
    named = {} if lib == library.MAKEYOURMINDUP else {'library': lib}
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'quick-edit'))
    import quality
    expected = getattr(planned, 'expected', {})
    planned = list(planned)
    # Refuse a known partial transfer before making the first request. Check
    # again at each write in case a file changes while the transfer runs.
    if expected:
        if len(planned) != len(expected) or {path for _, path, _ in planned} != set(expected):
            raise SendError('The file list changed after verification. Rebuild before retrying.')
        for target, path, _ in planned:
            if not path.is_file() or path.is_symlink() or expected[path] != sha256_of(path):
                raise SendError(f'{target} changed after verification. Rebuild before retrying.')
    held = bill_cards.refusal([(target, path) for target, path, _ in planned])
    if held:
        raise SendError(held)
    # The bed-shape receipt: no video reaches a post's folder unless ve or quick-edit made its bed (config/music-bed.json).
    refused = [line for target, path, why in planned for line in library.video_refusal(path, target)]
    if refused:
        raise SendError('Video delivery blocked: ' + '; '.join(refused))
    import bed_shape
    for target, path, why in planned:
        # A file Krish approved by name and destination (config/filing-exceptions.json) skips the receipt gates only.
        if quality.is_delivery_video(target) and not bed_shape.filing_exception(path, target):
            problems = quality.delivery_problems(path, str(path)+'.validation.json', target)
            if problems:
                raise SendError('Video delivery blocked: ' + '; '.join(problems))
    done = {'sent': 0, 'already': 0, 'confirmed_only': 0}
    for target, path, why in planned:
        sha, md5 = hashes(path)
        if expected and expected.get(path) != sha:
            raise SendError(f'{target} changed after verification. Transfer stopped. Rebuild before retrying.')
        size = path.stat().st_size
        status, answer = engine_api.post('/api/library/upload-url', {'path': target, 'sha256': sha, 'md5': md5,
                                                                    'bytes': size, 'purpose': why, **named})
        if not (200 <= status < 300 and isinstance(answer, dict) and answer.get('ok') is True):
            raise SendError(f'{target}: {refusal_text(status, answer)}. Stopped; the files above went in.')
        if answer.get('already_there'):
            done['already'] += 1
            out(f'already there  {target}' + ('  (the newest again)' if answer.get('newest_again') else ''))
            continue
        upload = answer.get('upload')
        if upload:
            put = engine_api.put(upload['url'], path, upload.get('headers') or {})
            # 409: the bytes landed already (a second sender, or a retry); confirm checks them.
            if not (200 <= put < 300 or put == 409):
                raise SendError(f'{target}: the upload was refused ({put}). Stopped; the files above went in.')
        status, confirmed = engine_api.post('/api/library/confirm', {'path': target, 'sha256': sha, **named})
        if not (200 <= status < 300 and isinstance(confirmed, dict) and confirmed.get('ok') is True):
            raise SendError(f'{target}: {refusal_text(status, confirmed)}. Stopped; the files above went in.')
        if upload:
            done['sent'] += 1
            out(f'sent           {target}  ({size_text(size)})')
        else:
            done['confirmed_only'] += 1
            out(f'sent           {target}  (the library already held these bytes)')
    return done


# ---------------------------------------------------------------- self-test

class FakeEngine:
    """The four routes' behaviour, in memory, for the self-test."""

    def __init__(self):
        self.files, self.objects, self.puts, self.calls = {}, {}, [], []
        self.clock = 0
        self.fail_on = None

    def post(self, path, body):
        self.calls.append((path, body['path']))
        if self.fail_on and body['path'].endswith(self.fail_on):
            return 503, {'ok': False, 'error': {'code': 'library_store_unavailable'}}
        code = library.refusal(body['path'], body.get('library', library.MAKEYOURMINDUP))
        if code:
            return 400, {'ok': False, 'error': {'code': 'invalid_library_path', 'reason': code}}
        key = (body.get('library', library.MAKEYOURMINDUP), body['path'], body['sha256'])
        if path == '/api/library/upload-url':
            row = self.files.get(key)
            if row and row['ready']:
                newest = max((r for (lib, p, _), r in self.files.items() if lib == key[0] and p == body['path'] and r['ready']), key=lambda r: r['at'])
                again = newest is not row
                if again:
                    self.clock += 1
                    row['at'] = self.clock
                return 200, {'ok': True, 'already_there': True, 'newest_again': again, 'upload': None}
            self.files.setdefault(key, {'ready': False, 'at': None, 'bytes': body['bytes']})
            if body['sha256'] in self.objects:
                return 200, {'ok': True, 'already_there': False, 'upload': None}
            return 200, {'ok': True, 'already_there': False,
                         'upload': {'method': 'PUT', 'url': f'https://store.invalid/storage/v1/object/upload/sign/content-library/files/{body["sha256"]}',
                                    'headers': {'Content-Type': library.content_type(body['path'])}}}
        row = self.files.get(key)
        if not row:
            return 404, {'ok': False, 'error': {'code': 'library_file_not_found'}}
        if body['sha256'] not in self.objects:
            return 409, {'ok': False, 'error': {'code': 'library_object_missing'}}
        if not row['ready']:
            self.clock += 1
            row.update(ready=True, at=self.clock)
        return 200, {'ok': True}

    def put(self, url, path, headers):
        self.puts.append(url)
        self.objects[url.rsplit('/', 1)[1]] = path.read_bytes()
        return 200


def self_test():
    failures, count = [], 0

    def check(label, got, want):
        nonlocal count
        count += 1
        if got != want:
            failures.append(f'{label}: got {got!r}, want {want!r}')

    def refused(label, run, want):
        nonlocal count
        count += 1
        try:
            got = run()
        except SendError as error:
            if want not in str(error):
                failures.append(f'{label}: refused with {str(error)!r}, want {want!r}')
            return
        failures.append(f'{label}: gave {got!r}, want a refusal containing {want!r}')

    quiet = lambda line: None
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        pack = tmp / '2026-10-05 Mon follow.the.money - Who gets paid'
        for name, body in (('READ ME.txt', b'read me'), ('1 Article/substack-copy.html', b'<p>post</p>'),
                           ('2 Covers and images/substack-cover-1200x630.png', b'cover'),
                           ('4 Social/linkedin-card.png', b'cover'), ('.pack.json', b'')):
            (pack / name).parent.mkdir(parents=True, exist_ok=True)
            (pack / name).write_bytes(body)
        (pack / '.pack.json').write_text(json.dumps({'library_prefix': f'3 Posts/{pack.name}', 'files': [
            {'path': 'READ ME.txt', 'purpose': 'What every file is for.'},
            {'path': '1 Article/substack-copy.html', 'purpose': 'Paste into Substack.'},
            {'path': '2 Covers and images/substack-cover-1200x630.png', 'purpose': 'The cover.'},
            {'path': '4 Social/linkedin-card.png', 'purpose': 'The LinkedIn picture.'}]}), encoding='utf-8')

        def record_files():
            data = json.loads((pack / MANIFEST).read_text(encoding='utf-8'))
            data.update(schema_version=1, post_folder=pack.name, packed_on='2026-10-05')
            for item in data['files']:
                path = pack / item['path']
                item.update(sha256=hashes(path)[0], bytes=path.stat().st_size)
            (pack / MANIFEST).write_text(json.dumps(data), encoding='utf-8')

        record_files()
        fake = FakeEngine()
        planned = plan(pack)
        check('the pack goes under its post folder', [t for t, _, _ in planned], [
            f'3 Posts/{pack.name}/1 Article/substack-copy.html', f'3 Posts/{pack.name}/2 Covers and images/substack-cover-1200x630.png',
            f'3 Posts/{pack.name}/4 Social/linkedin-card.png', f'3 Posts/{pack.name}/READ ME.txt'])
        check('the purposes come from the pack', planned[0][2], 'Paste into Substack.')
        check('first send', send(planned, fake, quiet), {'sent': 3, 'already': 0, 'confirmed_only': 1})
        check('one upload for bytes sent twice', len(fake.puts), 3)
        check('every file ready', all(row['ready'] for row in fake.files.values()), True)
        check('sent again: all already there', send(plan(pack), fake, quiet), {'sent': 0, 'already': 4, 'confirmed_only': 0})
        check('nothing put the second time', len(fake.puts), 3)

        (pack / '1 Article/substack-copy.html').write_bytes(b'<p>post, corrected</p>')
        refused('an unrecorded edit stops transfer', lambda: plan(pack), 'Changed file')
        record_files()
        check('a changed file is sent again', send(plan(pack), fake, quiet), {'sent': 1, 'already': 3, 'confirmed_only': 0})
        (pack / '1 Article/substack-copy.html').write_bytes(b'<p>post</p>')
        record_files()
        lines = []
        check('the earlier version sent again', send(plan(pack), fake, lines.append)['already'], 4)
        check('says it is the newest again', any('the newest again' in line for line in lines), True)

        # The Heartside library: its own folder rule, named on every request.
        hs = tmp / 'heartside-F01'
        hs.mkdir()
        (hs / 'heartside_F01_becoming-the-mug_reel.mp4').write_bytes(b'reel')
        (hs / 'heartside_F01_becoming-the-mug_cover.jpg').write_bytes(b'cover')
        hs_planned = plan(hs, 'Posts/F01', 'Heartside post F01, for Codex to post.', lib=library.HEARTSIDE)
        check('a Heartside post goes under Posts/<post id>', [t for t, _, _ in hs_planned],
              ['Posts/F01/heartside_F01_becoming-the-mug_cover.jpg', 'Posts/F01/heartside_F01_becoming-the-mug_reel.mp4'])
        refused('a Heartside path is not a makeyourmindup path', lambda: plan(hs, 'Posts/F01', 'x'), 'cannot go into the makeyourmindup library')
        refused('a makeyourmindup path is not a Heartside path', lambda: plan(pack, lib=library.HEARTSIDE), 'cannot go into the heartside library')
        refused('a Heartside send needs its post', lambda: plan(hs, None, 'x', lib=library.HEARTSIDE), 'Posts/<post id>')
        refused('an unknown library', lambda: plan(hs, 'Posts/F01', 'x', lib='elsewhere'), 'not one of')
        hs_fake = FakeEngine()
        check('Heartside send', send(hs_planned, hs_fake, quiet, lib=library.HEARTSIDE), {'sent': 2, 'already': 0, 'confirmed_only': 0})
        check('Heartside files are kept apart', sorted({k[0] for k in hs_fake.files}), ['heartside'])
        check('makeyourmindup requests name no library', all(k[0] == 'makeyourmindup' for k in fake.files), True)

        (pack / '1 Article/stray.html').write_bytes(b'x')
        refused('a file the pack does not list', lambda: plan(pack), 'differs from the manifest')
        refused('a purpose cannot add it', lambda: plan(pack, purpose='A stray page.'), 'differs from the manifest')
        (pack / '1 Article/stray.html').unlink()

        loose = tmp / 'loose'
        (loose / 'art').mkdir(parents=True)
        (loose / 'art' / 'banner.png').write_bytes(b'banner')
        (loose / 'art' / ' bad name.png').write_bytes(b'bad')  # a leading space: Windows allows it, the library does not
        calls = len(fake.calls)
        refused('one bad name stops everything', lambda: send(plan(loose, '1 Brand kit (permanent)/Channel art', 'Art.'), fake, quiet), 'nothing was sent')
        check('nothing reached the engine', len(fake.calls), calls)
        (loose / 'art' / ' bad name.png').unlink()
        refused('no place in the library', lambda: plan(loose, purpose='Art.'), 'say where in the library')
        refused('outside the library', lambda: plan(loose, 'Video Engine/Inbox', 'Art.'), 'outside')
        refused('loose in a post folder', lambda: plan(loose, f'3 Posts/{pack.name}', 'Art.'), 'inside a post folder')

        fake.fail_on = 'banner.png'
        refused('the engine says no', lambda: send(plan(loose, '1 Brand kit (permanent)/Channel art', 'Art.'), fake, quiet),
                "the engine's library storage cannot be reached")
        fake.fail_on = None

        kit = tmp / 'unzipped' / KIT_FOLDER
        for name in ('logos/mark/mark.png', 'fonts/Anton/Anton-Regular.ttf', 'README.md', '.gitignore', 'colours/palette.txt'):
            (kit / name).parent.mkdir(parents=True, exist_ok=True)
            (kit / name).write_bytes(name.encode())
        kit_plan = plan(kit_root(kit.parent), brand_kit=True)
        check('the brand kit, its own folder found, hidden files left out', [t for t, _, _ in kit_plan], [
            '1 Brand kit (permanent)/README.md', '1 Brand kit (permanent)/colours/palette.txt',
            '1 Brand kit (permanent)/fonts/Anton/Anton-Regular.ttf', '1 Brand kit (permanent)/logos/mark/mark.png'])
        check('a logo says how to use it', kit_plan[3][2], BRAND_KIT_PURPOSES['logos'])
        check('the brand kit sent', send(kit_plan, fake, quiet)['sent'], 4)

        zipped = tmp / 'kit.zip'
        with zipfile.ZipFile(zipped, 'w') as z:
            z.writestr(f'{KIT_FOLDER}/logos/mark/mark.png', b'logos/mark/mark.png')
            z.writestr(f'{KIT_FOLDER}/colours/tokens.json', b'{}')
            z.writestr(f'{KIT_FOLDER}/Channel art/avatar-1080.png', b'avatar')
        unpacked = unzip(zipped, tmp / 'from-zip')
        zip_plan = plan(kit_root(unpacked), brand_kit=True)
        check('a zip unpacks into the same plan', [t for t, _, _ in zip_plan],
              ['1 Brand kit (permanent)/Channel art/avatar-1080.png', '1 Brand kit (permanent)/colours/tokens.json',
               '1 Brand kit (permanent)/logos/mark/mark.png'])
        check('channel art in the v5 kit says it is a profile image', zip_plan[0][2], BRAND_KIT_PURPOSES['channel art'])
        check('no v4 part of the kit is still named', sorted(BRAND_KIT_PURPOSES), ['channel art', 'colours', 'fonts', 'logos'])
        evil = tmp / 'evil.zip'
        with zipfile.ZipFile(evil, 'w') as z:
            z.writestr('../../escape.txt', b'x')
        refused('a zip entry that climbs out', lambda: unzip(evil, tmp / 'evil'), 'would land outside the kit')
        check('nothing landed outside', (tmp / 'escape.txt').exists() or (tmp.parent / 'escape.txt').exists(), False)

        api = Engine.__new__(Engine)
        for url in ('http://store.invalid/storage/v1/object/upload/sign/x', 'https://store.invalid/elsewhere/x',
                    'https://user:pw@store.invalid/storage/v1/object/upload/sign/x'):
            refused(f'an upload address that is not storage: {url}', lambda url=url: api.put(url, zipped, {}), 'nothing was put')
        check('the client inside Codex', default_client({'CODEX_HOME': 'x', 'PATH': 'x'}), 'codex')
        check('the client anywhere else', default_client({'PATH': 'x'}), 'claude_code')
        check('plain words for a refusal', refusal_text(400, {'ok': False, 'error': {'code': 'invalid_library_path', 'reason': 'path_escapes_library'}}),
              'it has a "." or ".." folder, which would leave the library (path_escapes_library) [invalid_library_path]')
        check('plain words for the guard', refusal_text(401, {'ok': False, 'error': 'unauthorized'}).startswith('the engine refused the key'), True)
    return count, failures


def check_piece(planned, piece, read=None):
    """Check a single server snapshot. A local roll-back never revives a filed build."""
    import post_binding
    try:
        answer = (read or making.read)(piece)
        record = answer.get('making') or {}
        if answer.get('post_folder_held'):
            raise SendError(f"The piece's post folder is held: {answer['post_folder_held']}")
        folder = answer.get('post_folder', making.bound_post_folder(record))
        why = post_binding.frozen_problem(record, planned.pack['post_folder'], folder)
        if why:
            raise SendError(why)
        saved = record.get('pack') or {}
        if has_article(planned.pack) or saved.get('parent_sha256') or 'checked_article' in answer or answer.get('pack_current') is False:
            parent = planned.pack.get('checked_parent_sha256')
            checked = answer.get('checked_article')
            if (answer.get('pack_current') is not True or not planned.digest or saved.get('pack_sha256') != planned.digest
                    or not parent or saved.get('parent_sha256') != parent or not isinstance(checked, dict)
                    or checked.get('parent_sha256') != parent or checked.get('text_sha256') != planned.pack.get('checked_text_sha256')
                    or piece != planned.pack.get('piece_id')):
                raise SendError('The checked article or pack has changed. Check the current facts and record this build before filing.')
    except (making.MakingError, ValueError, AttributeError, TypeError, OSError) as error:
        raise SendError(f'The piece’s record could not be checked. Retry after the engine is available. {error}') from error


def main():
    ap = argparse.ArgumentParser(description="Send files to the engine's library, for Krish's machine to write into his asset library on Drive.")
    ap.add_argument('folder', nargs='?', help='a pack from build.py, or any folder (with --as)')
    ap.add_argument('--as', dest='prefix', help='where in the library: "1 Brand kit (permanent)/Channel art", or "3 Posts/<post folder>" (a pack knows its own)')
    ap.add_argument('--library', default=library.MAKEYOURMINDUP, choices=library.LIBRARIES,
                    help='which library on Drive: makeyourmindup (default) or heartside, whose files go in "Posts/<post id>"')
    ap.add_argument('--brand-kit', help='the unpacked brand kit, or its .zip: goes into "1 Brand kit (permanent)"')
    ap.add_argument('--purpose', help='what the files are for, in one line, when the folder is not a pack')
    ap.add_argument('--client', default=default_client(), help='who is sending, as the engine records it (default: %(default)s)')
    ap.add_argument('--dry-run', action='store_true', help='show what would be sent, and send nothing')
    ap.add_argument('--self-test', action='store_true', help='check the planning and sending against a stand-in engine (no network)')
    a = ap.parse_args()
    if a.self_test:
        count, failures = self_test()
        if failures:
            print('\n'.join(failures), file=sys.stderr)
            sys.exit(f'send self-test failed: {len(failures)} of {count} checks')
        print(f'send self-test passed: {count} checks')
        return
    if a.brand_kit and a.library != library.MAKEYOURMINDUP:
        ap.error('the brand kit belongs to the makeyourmindup library')
    if bool(a.folder) == bool(a.brand_kit):
        ap.error('give a folder to send, or --brand-kit KIT')
    if a.purpose is not None and (library.CONTROL.search(a.purpose) or not 0 < len(a.purpose.strip()) <= 200):
        ap.error('--purpose must be one line of up to 200 characters')
    try:
        with contextlib.ExitStack() as stack:
            if a.brand_kit:
                source = Path(a.brand_kit)
                if source.is_file() and source.suffix.lower() == '.zip':
                    unpacked = stack.enter_context(tempfile.TemporaryDirectory(prefix='brand-kit-'))
                    source = unzip(source, unpacked)
                planned = plan(kit_root(source), a.prefix, a.purpose, brand_kit=True)
            else:
                folder = Path(a.folder).absolute()
                if not a.dry_run and library.is_post_folder(folder.name) and (folder / MANIFEST).is_file():
                    stack.enter_context(pack_lock(folder.parent, folder.name))
                planned = plan(folder, a.prefix, a.purpose, lib=a.library)
            if planned.pack and 'cover_checks' in planned.pack:
                for note in cover_notes(planned.pack['cover_checks']):
                    print('Cover check: ' + note, file=sys.stderr)
            if a.dry_run:
                for target, path, why in planned:
                    print(f'{target}  ({size_text(path.stat().st_size)})\n    {why}')
                print(f'Local plan only. Server checks still apply. {len(planned)} files would be sent. Nothing was sent.')
                return
            pack = planned.pack
            piece = str(pack.get('piece_id') or '')
            if planned.digest and has_article(pack):
                if not making.UUID.fullmatch(piece) or not pack.get('checked_parent_sha256'):
                    raise SendError('This checked pack needs its piece ID and current check. Rebuild it from the bound post before filing.')
            if pack and a.folder and not piece:
                piece = making.piece_id_of(Path(a.folder) / 'post.json')
            if piece and pack.get('post_folder'):
                check_piece(planned, piece)
            done = send(planned, Engine(a.client), lib=pack.get('library') or a.library)
            if piece and planned.digest:
                patch = making.pack_patch(a.folder, sent=True, piece_id=piece)
                if patch['pack']['pack_sha256'] != planned.digest:
                    raise SendError('The pack changed during transfer. Check the filed files before recording a send.')
                making.report(piece, patch, 'pack sent to the library')
    except (SendError, LibraryError, PackError, making.MakingError, OSError) as error:
        sys.exit(f'send: {error}')
    print(f'Sent {done["sent"] + done["confirmed_only"]}, already there {done["already"]}. '
          "Krish's always-on machine writes them into the library within about ten minutes.")


if __name__ == '__main__':
    sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parents[1]))
    import quiet_errors  # G7: one line on failure, the traceback to .cache/logs
    sys.exit(quiet_errors.run(main, 'send'))
