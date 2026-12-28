#!/usr/bin/env python3
"""post-pack: one post's launch set, sorted into the folder it gets in Krish's
makeyourmindup asset library, with a READ ME that says what every file is for.

Krish, 2026-10-06: "I want every single asset in there, permanent and for
individual posts, categorized properly, clear what to use them for, and every
new post gets its own new folder with all assets including the article HTML I
can copy paste, video scripts, etc etc".

    python build.py post.json [--out DIR] [--replace]
    python build.py --inspect FOLDER [--compare ARTICLE] [--report REVIEW.html] [--max-days N]
    python build.py --restore VERSION [--out DIR]  # local only, no board report
    python build.py --self-test

post.json names the post and its files (README.md has every field):

    {"date": "2026-10-05", "subchannel": "follow.the.money", "subject": "Who gets paid",
     "links": {"Substack": "https://..."},
     "files": [{"kind": "substack-copy", "file": "out/substack.html"},
               {"kind": "video", "shape": "tall", "file": "out/who-gets-paid-9x16.mp4"},
               {"kind": "thumbnail", "shape": "tall", "file": "thumbs/thumb-tall-1080x1920.jpg"},
               {"category": "social", "file": "img/quote.png", "purpose": "..."}]}

It writes DIR/<post folder>/, by default under .cache/post-pack/ (git ignores
it), named `YYYY-MM-DD Mon follow.the.money - Who gets paid` (a launch post is
`YYYY-MM-DD Launch - <Subject>`):

    READ ME.txt              every file, what it is for and where it goes
    0 Publish/               publish.html: start here, every channel in order, with Copy buttons (publish_kit.py)
    1 Article/               substack-copy.html, web-page.html, the text that passed the fact check, the email with pictures off
    2 Covers and images/     the cover, the pictures in the post, share cards
    3 Video/                 the script, the YouTube and Substack words, the finished videos and a thumbnail for each
    4 Social/                the LinkedIn post and its card

Then `send.py` sends the folder to the engine, and Krish's always-on machine
writes it into the library on Drive (README.md). Nothing here touches Drive.
It copies; the files it was given stay where they are.
"""
import argparse
import contextlib
import hashlib
import html.parser
import io
import json
import re
import shutil
import sys
import tempfile
from datetime import date, datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import library
from pack_integrity import (ARCHIVED, DRAFT, MANIFEST, PackError, build_time, checked_draft, cover_notes, cover_reference, is_link, matches_pack,
                            output_directory, pack_lock, read_manifest, sha256_of)
from pack_review import review, verified_version, write_report
import story_check  # noqa: E402
import copy_lint  # noqa: E402  the name rule (no_name), the one regex for his name
import visual_gate  # noqa: E402
import making  # noqa: E402  records the pack on the piece's board row
import edge_check  # noqa: E402
import plan_files  # noqa: E402  USUAL: each cut's script name in the pack
from library import ARTICLE, COVERS, POST_README, POSTS, PUBLISH, SOCIAL, VIDEO, LibraryError, archive, brand  # noqa: E402

DEFAULT_OUT = library.ROOT / '.cache' / 'post-pack'

SECTION_NAMES = {'publish': PUBLISH, 'article': ARTICLE, 'covers': COVERS, 'images': COVERS, 'video': VIDEO, 'social': SOCIAL}
for _section in library.POST_SECTIONS:
    SECTION_NAMES[_section.lower()] = _section

# Every kind of file a post's launch set holds: its section, the name it gets
# (None keeps the file's own name) and what it is for, in words Krish reads.
KINDS = {
    'publish-kit': (PUBLISH, 'publish.html',
                    'Start here. Open it in a browser: every channel in the order to publish, the file to upload for each, '
                    'and a Copy button for every word to paste (docs/AMPLIFICATION.md).'),
    'substack-copy': (ARTICLE, 'substack-copy.html',
                      'Paste into Substack: open it on a computer, press Copy title, Copy subtitle and Copy post in turn, '
                      "and paste each into Substack's editor. The pictures go with the words."),
    'web-page': (ARTICLE, 'web-page.html',
                 'The piece as its branded web page, in one file with its fonts and pictures inside. '
                 'Open it in a browser to read or share it.'),
    'fact-checked-text': (ARTICLE, 'text-that-passed-the-fact-check.md',
                          'The exact words that passed the fact check. If a word changes, the check has to run again.'),
    'email-pictures-off': (ARTICLE, 'email-pictures-off.html',
                           'The email as Outlook and many work inboxes first show it, with every picture hidden. '
                           'Read it before publishing: a point that lives only in a picture is lost there.'),
    'cover': (COVERS, 'substack-feed-1200x800.png',
              "The cover at 3:2 (1200 x 800), the shape of Substack's feed on a phone. Do not upload it to Substack: "
              'its upload box crops it. Upload substack-cover-1200x630.png.'),
    'substack-cover': (COVERS, 'substack-cover-1200x630.png',
                       "The post's cover. Upload it in Substack's post settings, as the cover image: it is the 1200 x 630 (1.91:1) "
                       'the upload box asks for, so Substack does not crop it.'),
    'share-card-cover': (COVERS, 'share-card-1200x675.png',
                         'The cover as a 16:9 share card. Attach it to a LinkedIn post, and anywhere a link preview takes a picture.'),
    'square-cover': (COVERS, 'square-1080x1080.png',
                     "The square cover, for Substack's archive list and the Instagram feed. Post it as an Instagram feed post."),
    'vertical-cover': (COVERS, 'vertical-cover-1080x1920-shorts-tiktok-reels.png',
                       'The vertical cover for the 90-second video. Set it as the cover on YouTube Shorts, TikTok and Instagram Reels.'),
    'cover-crops': (COVERS, 'cover-crops.png',
                    "What Substack's feed, share card and archive each show of the cover. For checking; it is never posted."),
    'phone-check': (COVERS, 'phone-images.png',
                    "Every picture in the post at a phone's width. For checking; it is never posted."),
    'image': (COVERS, None,
              'A picture in the article. The Substack copy already holds it in place; use this file to post it anywhere else.'),
    'share-card': (COVERS, None, 'A card for sharing the post on social media and in messages.'),
    'video-script': (VIDEO, 'video-script', 'The script to record the video from.'),
    'video-words': (VIDEO, 'youtube-and-substack-words.txt',
                    'The YouTube title and description, and the Substack title and subtitle, ready to paste.'),
    'video': (VIDEO, None, None),  # named and described by the archive rule, below
    'thumbnail': (VIDEO, None, None),  # named by the archive rule beside its video, below
    'captions': (VIDEO, None, 'Captions for the video. Upload them with it wherever the platform takes a captions file.'),
    'linkedin-post': (SOCIAL, 'linkedin-post.txt', 'The LinkedIn post. Paste it into LinkedIn as the post text.'),
    'linkedin-card': (SOCIAL, 'linkedin-card', 'The picture for the LinkedIn post. Attach it to the post.'),
    'publish-manager': (PUBLISH, 'publish-manager.html',
                        'Start here. One self-contained page: the article with its pictures, every picture, every channel\'s words and the '
                        'scripts, each with its own Copy button (scripts/post-pack/publish_manager.py).'),
}
TEXT_KINDS = {'linkedin-post', 'video-script', 'fact-checked-text'}  # may be given as "text" in place of "file"
SHARE_PURPOSE = 'A smaller copy of the video, under the 30 MiB a chat upload allows, for sending in a chat. Post the full-size one.'

# A thumbnail for every video size, every time (Krish, 2026-10-12: "I always
# want a video thumbnail for all video sizes produced as an asset every
# time"). scripts/pages/build.py --thumbs draws both from the cover facts.
THUMB_PURPOSE = {
    'wide': 'The thumbnail for the wide 16:9 video. Set it as the YouTube thumbnail and as the Substack video\'s thumbnail.',
    'tall': 'The thumbnail for the tall 9:16 video. Set it as the cover on Reels and TikTok.',
}
THUMB_SIZE = {'wide': (1280, 720), 'tall': (1080, 1920)}  # the smallest each may be; the shape must match exactly
THUMB_MAX_BYTES = 2 * 1024 * 1024  # YouTube refuses a custom thumbnail over 2 MB
THUMB_TYPES = ('jpg', 'jpeg', 'png')


def long_date(iso):
    day = date.fromisoformat(iso)
    return f'{brand.WEEK[day.weekday()]} {day.day} {day.strftime("%B")} {day.year}'


def safe_name(name):
    """A file name made safe by the archive rule, keeping its extension."""
    stem, dot, extension = name.rpartition('.')
    if not dot or not stem:
        raise PackError(f'"{name}" has no file type at the end (such as .png)')
    clean = archive.safe_text(stem)
    if not clean:
        raise PackError(f'"{name}" has nothing a file name can keep')
    return f'{clean}.{extension.lower()}'


def words_text(package_path):
    """The engine's package answer as text to paste: the YouTube title, other
    titles and description, and the Substack title and subtitle."""
    try:
        words = archive.read_package(package_path)
    except archive.ArchiveError as error:
        raise PackError(str(error))
    text = lambda key: words.get(key).strip() if isinstance(words.get(key), str) else ''
    lines = []
    if text('title') or text('description'):
        lines += ['YOUTUBE']
        if text('title'):
            lines += [f'Title: {text("title")}']
        others = [a['title'].strip() for a in words.get('alternates') or []
                  if isinstance(a, dict) and isinstance(a.get('title'), str) and a['title'].strip()]
        if others:
            lines += ['Other titles:'] + [f'- {title}' for title in others]
        if text('description'):
            lines += ['Description:', text('description')]
    if text('substack_title') or text('substack_subtitle'):
        lines += ([''] if lines else []) + ['SUBSTACK']
        if text('substack_title'):
            lines += [f'Title: {text("substack_title")}']
        if text('substack_subtitle'):
            lines += [f'Subtitle: {text("substack_subtitle")}']
    lines += ['', 'Which titles go up is your choice. Nothing has been posted.']
    return '\n'.join(lines) + '\n'


def plan(post, base):
    """Every file the pack will hold, checked before anything is copied:
    [{'section', 'name', 'purpose', 'source' or 'text'}]."""
    if not isinstance(post, dict):
        raise PackError('the post file must hold one JSON object')
    folder = library.post_folder(post.get('date'), post.get('subject'), post.get('subchannel'),
                                 bool(post.get('launch')), post.get('day'))
    # The folder the piece is bound to wins (main reads it from the engine first): one piece, one folder in 3 Posts.
    bound = post.get('post_folder')
    if bound and bound != folder:
        if not library.is_post_folder(bound) or bound[:10] != folder[:10]:
            raise PackError(f'this piece is bound to the post folder "{bound}", which is not a post folder for {folder[:10]}: '
                            'tell Krish, never make a second folder')
        folder = bound
    subject = folder.split(' - ', 1)[1]
    # Its series, passed to the story gate; the series line itself is retired (house rule SERIES_OPENER, 2026-10-21).
    series = None if post.get('launch') else library.subchannel_name(post.get('subchannel')).replace('.', '_')
    entries = post.get('files', [])
    cover_run = None
    if post.get('cover_set') and isinstance(entries, list):
        try:
            path = base / post['cover_set']
            cover_run = CoverRun(path, folder[:10], post.get('piece_id'))
            entries = entries + cover_run.entries + face_entries(path, folder[:10])
        except (ValueError, OSError, KeyError, TypeError, RuntimeError) as exc:
            raise PackError(str(exc)) from exc
    if not isinstance(entries, list) or not entries:
        raise PackError('"files" must list the files to include')
    planned = []

    def source_of(entry, label):
        raw = entry.get('file')
        if not isinstance(raw, str) or not raw.strip():
            raise PackError(f'{label}: give the "file" to include')
        path = (base / raw).resolve()
        if not path.is_file():
            raise PackError(f'{label}: {path} is not a file')
        return path

    for index, entry in enumerate(entries, 1):
        if not isinstance(entry, dict):
            raise PackError(f'file {index} must be an object')
        kind = entry.get('kind')
        label = f'file {index} ({kind or entry.get("category") or "no kind"})'
        given_purpose = entry.get('purpose')
        if given_purpose is not None:
            if not library_purpose(given_purpose):
                raise PackError(f'{label}: "purpose" must be one line of up to 200 characters')
            given_purpose = given_purpose.strip()
        if kind is not None and kind not in KINDS:
            raise PackError(f'{label}: "{kind}" is not a kind this tool knows; use one of {", ".join(KINDS)}, '
                            'or a "category" with a "purpose"')
        if kind == 'video':
            shape = entry.get('shape')
            if shape not in ('tall', 'wide'):
                raise PackError(f'{label}: a video needs "shape": "tall" (9:16) or "wide" (16:9)')
            source = source_of(entry, label)
            goes = archive.video_places(shape, entry.get('post_to'), bool(entry.get('tiktok')))
            if not goes:
                raise PackError(f'{label}: "post_to" leaves this video nowhere to go')
            extension = source.suffix.lstrip('.').lower() or 'mp4'
            fitted = archive._shorten(subject, library.PART_MAX - len(archive.file_name('x', shape, goes, extension)) + 1)
            name = archive.file_name(fitted, shape, goes, extension)
            purpose = given_purpose or f'The finished {archive.SHAPES[shape]} video. Post it to ' + \
                and_list([archive.IN_FULL.get(place, place) for place in goes]) + '.'
            planned.append({'kind': kind, 'shape': shape, 'logos': [l for l in (entry.get('logos') or []) if isinstance(l, str)], 'evidence': entry.get('evidence') if isinstance(entry.get('evidence'), dict) else None, 'section': VIDEO, 'name': name, 'purpose': purpose, 'source': source})
            share = entry.get('share')
            if share is not None:
                share_path = (base / share).resolve() if isinstance(share, str) else None
                if not share_path or not share_path.is_file():
                    raise PackError(f'{label}: its "share" copy is not a file')
                planned.append({'kind': kind, 'shape': shape, 'share': True, 'logos': [l for l in (entry.get('logos') or []) if isinstance(l, str)], 'evidence': entry.get('evidence') if isinstance(entry.get('evidence'), dict) else None, 'section': VIDEO, 'name': f'share/{name}', 'purpose': SHARE_PURPOSE, 'source': share_path})
            continue
        if kind == 'thumbnail':
            shape = entry.get('shape')
            if shape not in ('tall', 'wide'):
                raise PackError(f'{label}: a thumbnail needs "shape": "wide" (for the 16:9 video) or "tall" (for the 9:16 video)')
            source = source_of(entry, label)
            extension = source.suffix.lstrip('.').lower()
            if extension not in THUMB_TYPES:
                raise PackError(f'{label}: a thumbnail is a JPEG or PNG picture, which YouTube, Reels and TikTok all take; {source.name} is not')
            thumb_size_or_refuse(source, shape, label)
            extension = 'jpg' if extension == 'jpeg' else extension
            fitted = archive._shorten(subject, library.PART_MAX - len(archive.thumbnail_name('x', shape, extension)) + 1)
            planned.append({'kind': kind, 'shape': shape, 'logos': [l for l in (entry.get('logos') or []) if isinstance(l, str)], 'evidence': None,
                            'section': VIDEO, 'name': archive.thumbnail_name(fitted, shape, extension),
                            'purpose': given_purpose or THUMB_PURPOSE[shape], 'source': source})
            continue
        if kind:
            section, fixed, purpose = KINDS[kind]
        else:
            category = str(entry.get('category') or '').strip().lower()
            if category not in SECTION_NAMES:
                raise PackError(f'{label}: give a "kind", or a "category" (article, covers, video or social) with a "purpose"')
            section, fixed, purpose = SECTION_NAMES[category], None, None
        purpose = given_purpose or purpose
        if not purpose:
            raise PackError(f'{label}: say what the file is for in "purpose", in one plain line')
        if 'text' in entry:
            if kind not in TEXT_KINDS:
                raise PackError(f'{label}: only {", ".join(sorted(TEXT_KINDS))} may be given as "text"')
            if not isinstance(entry['text'], str) or not entry['text'].strip():
                raise PackError(f'{label}: "text" is empty')
            if kind == 'video-script':
                story_gate(entry, entry['text'], label, series, post.get('piece_id'))
            name = entry.get('name') or script_name(entry, '.md') or (fixed if '.' in fixed else f'{fixed}.md')
            planned.append({'kind': kind, 'logos': [l for l in (entry.get('logos') or []) if isinstance(l, str)], 'evidence': entry.get('evidence') if isinstance(entry.get('evidence'), dict) else None, 'section': section, 'name': safe_name(name), 'purpose': purpose,
                            'text': entry['text'].strip() + '\n'})
            continue
        source = source_of(entry, label)
        if kind == 'video-script':
            story_gate(entry, source.read_text(encoding='utf-8-sig'), label, series, post.get('piece_id'))
        if kind == 'image':
            edge_gate(entry, source, label)
        if kind == 'video-words':
            planned.append({'kind': kind, 'logos': [l for l in (entry.get('logos') or []) if isinstance(l, str)], 'evidence': entry.get('evidence') if isinstance(entry.get('evidence'), dict) else None, 'section': section, 'name': fixed, 'purpose': purpose, 'text': words_text(source)})
            continue
        if entry.get('name'):
            name = entry['name']
        elif kind == 'video-script' and script_name(entry, source.suffix.lower() or '.md'):
            name = script_name(entry, source.suffix.lower() or '.md')
        elif fixed and '.' in fixed:
            name = fixed
        elif fixed:
            name = f'{fixed}{source.suffix.lower()}'
        else:
            name = source.name
        planned.append({'kind': kind, 'logos': [l for l in (entry.get('logos') or []) if isinstance(l, str)], 'evidence': entry.get('evidence') if isinstance(entry.get('evidence'), dict) else None, 'section': section, 'name': safe_name(name), 'purpose': purpose, 'source': source})

    # A direct thumbnail or cover can have valid dimensions and a matching Library receipt while
    # still missing the piece's repeat check. Only the complete run carries that evidence.
    for image in planned:
        if image.get('kind') not in ('thumbnail', 'substack-cover', 'vertical-cover') or 'source' not in image:
            continue
        sibling = image['source'].with_name('covers.json')
        if sibling.is_file() and (not cover_run or sibling != cover_run.path):
            import repeat_gate
            if repeat_gate.binds(folder[:10]):
                raise PackError('An individual Library image has no pack repeat check. ' + COVER_ROUTE)
    if cover_run:
        # Attach only the locally verified record, never a value supplied by post.json.
        for item in planned:
            if item.get('source') == cover_run.path and item['name'] == 'covers.json':
                item['cover_run'] = cover_run
                break
        else:
            raise PackError('Missing the cover receipt. Build again with the complete set.')
    cover_set_or_refuse(planned)

    seen = {}
    for item in planned:
        relative = f'{item["section"]}/{item["name"]}'
        key = relative.lower()  # Windows and Drive ignore capitals
        if key in seen:
            raise PackError(f'two files would both be "{relative}": give one of them a "name"')
        seen[key] = item
        code = library.refusal(f'{POSTS}/{folder}/{relative}')
        if code:
            raise PackError(f'"{relative}" cannot go into the library: {library.explain(code)}')
        size = item['source'].stat().st_size if 'source' in item else len(item['text'].encode('utf-8'))
        if size > library.MAX_BYTES:
            raise PackError(f'"{relative}" is {size // (1024 * 1024)} MiB; the library takes files up to '
                            f'{library.MAX_BYTES // (1024 * 1024)} MiB')
        item['path'] = relative
    return folder, planned


# Krish, 2026-10-12, with a screenshot of Substack's cover upload box
# ("Recommended: 1200 x 630 px (1.91:1)"): "Once again, the Substack cover
# image is incorrect. Why is this? Why did this not get fixed last time?"
# Then: "the cover crops need to be all individual images, a vertical cover
# thumbnail for the shorts/tiktok etc as well, every post moving forward".
# scripts/pages/build.py --cover draws each beside cover.png, each designed
# for its own shape; every pack with a cover carries all of them, and none
# is built without them. (kind, the drawer's file, its size)
COVER_SET = (
    ('substack-cover', 'cover-1200x630.png', (1200, 630)),
    ('share-card-cover', 'cover-1200x675.png', (1200, 675)),
    ('square-cover', 'cover-1080x1080.png', (1080, 1080)),
    ('vertical-cover', 'cover-1080x1920.png', (1080, 1920)),
)
SUBSTACK_COVER_FILE = COVER_SET[0][1]
# Covers and thumbnails come only from the v5 Library's cover systems (Ruling, Krish, 2026-11-26; config/asset-routes.json):
COVER_ROUTE = visual_gate.COVER_ROUTE


def own_size(source, kind, size):
    """The size a cover is held to: that of its kind, or the one its look gives it, where the set's own receipt beside it says which look
    drew it and the file is that look's (cover_outputs.OF_LOOK). The bytes are held to that receipt by the visual gate."""
    receipt = Path(source).with_name('covers.json')
    if kind != 'substack-cover' or not receipt.is_file():
        return size
    try:
        look = json.loads(receipt.read_text(encoding='utf-8')).get('look')
    except (OSError, ValueError, AttributeError):
        return size
    name, own = visual_gate.cover_outputs.outputs(look if isinstance(look, str) else None)['substack']
    return own if Path(source).name == name else size


def cover_repeat_gate_or_refuse(cover_set, day, *, data=None):
    """The covers' repeat gate receipt (scripts/repeat_gate.py --format cover, written beside covers.json as
    repeat-gate.json): a blocked one refuses the pack whatever the day; from the gate's start date a missing one, a
    failed one or one for other bytes refuses too; a flag passes and is said. Ruling (Krish, 2026-12-07): the repeat gate
    stops an asset only when a deterministic check fails for a correction traced to his own words; everything else is
    flagged, never stopped."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    import repeat_gate
    from covers import cover_outputs
    cover_set = Path(cover_set)
    if data is None:
        data = json.loads(cover_set.read_text(encoding='utf-8'))
    images = [cover_set.parent / name for name, _ in cover_outputs.outputs(data.get('look')).values()]
    files = {file.name: sha256_of(file) for file in images if file.is_file()}
    receipt = repeat_gate.read_receipt(cover_set.parent / 'repeat-gate.json')
    required = repeat_gate.binds(day)
    problems, flags = repeat_gate.file_handoff(receipt, files, fmt='cover', piece=data.get('piece_id'), need=required)
    if problems:
        raise PackError('the covers are not handed off: ' + '; '.join(problems) + ' (run python3 scripts/repeat_gate.py '
                        f'--format cover --piece <piece ID> --files <the five cover files> --receipt {cover_set.parent / "repeat-gate.json"})')
    if not required:
        return 'earlier', len(flags)
    return ('unread' if receipt.get('unread') else receipt['source']), len(flags)


def face_entries(cover_set, day):
    """The covers with his face make_covers.py drew beside this set (scripts/covers/his_face.py), each named for what it is, with their own
    receipt. They pass the repeat gate as the set does. [] when the piece has none."""
    from covers import cover_outputs, his_face
    path = Path(cover_set).resolve().parent / his_face.FOLDER / 'covers.json'
    if not path.is_file():
        return []
    data = cover_outputs.receipt(path)
    if data.get('facts_sha256') != json.loads(Path(cover_set).read_text(encoding='utf-8')).get('facts_sha256'):
        raise PackError(f'the covers with his face in {path.parent} were drawn from other facts than the set beside them: draw the set again, or take that folder out')
    known, out = his_face.recorded(path.parent), []
    for row in data['files']:
        source = path.parent / row['file']
        cover_outputs.validate_file(source, row['format'], data)
        if row['sha256'] not in known:
            raise PackError(f'{source} is not recorded as a cover with his face: draw the set again')
        wide = row['format'] == 'youtube'
        out.append({'category': 'covers', 'file': str(source), 'name': f'face-cover-{"wide-1280x720" if wide else "tall-1080x1920"}{source.suffix}',
                    'purpose': f'The {"wide" if wide else "tall"} cover with his face, in v5. For ' + and_list(['one arm of the youtube cover test' if name == 'youtube' else name for name in row['his_face']['channels']]) + '.'})
    cover_repeat_gate_or_refuse(path, day, data=data)
    return [*out, {'category': 'covers', 'file': str(path), 'name': his_face.RECEIPTS[1], 'purpose': 'Which covers hold his face, why they are in v5, and the channels each is for.'}]


class CoverRun:
    """Keep the five images and both receipts together from selection to the final folder switch."""

    def __init__(self, path, day, piece):
        if path.name != 'covers.json' or is_link(path.parent) or is_link(path):
            raise PackError('Choose the original covers.json and its enclosing directory.')
        self.path = path = path.resolve()
        try:
            self.look = json.loads(path.read_text(encoding='utf-8')).get('look')   # which files the set holds; the receipt is checked whole below
        except (OSError, ValueError, AttributeError):
            self.look = None
        self.inputs = self.snapshot()
        self.entries = visual_gate.cover_outputs.pack_entries(path, piece)
        data = visual_gate.cover_outputs.receipt(path)
        state, count = cover_repeat_gate_or_refuse(path, day, data=data)
        wide = next(row for row in data['files'] if row['format'] == 'substack')
        crop = wide.get('crop_3x2')
        self.summary = dict(repeat=state, flags=count, repeat_sha256=self.inputs.get('repeat-gate.json'),
                            crop=bool(crop) if isinstance(crop, list) else None, other_day=data.get('date') != day)
        vertical = next(row for row in data['files'] if row['format'] == 'vertical')
        self.summary.update(self.check_channels(vertical.get('regions')))
        self.check()
        for note in cover_notes(self.summary):
            warn(note)

    def check_channels(self, regions):
        # F43 is advisory. Retain the counts and the exact guide version, never OCR text or tool errors.
        import channel_safe
        raw = channel_safe.CONFIG.read_bytes()
        zones = json.loads(raw)
        hits = {}
        for fmt in ('tall', 'vertical'):
            hits[fmt] = None
            if shutil.which('tesseract') and shutil.which('ffmpeg'):
                name, _ = visual_gate.cover_outputs.OUTPUTS[fmt]
                check = channel_safe.frame_violations(self.path.parent / name, 'cover_tall', table=zones)
                if check['pass'] is not None:
                    hits[fmt] = check['value']['count']
        return dict(channel_hits=hits, zones_sha256=hashlib.sha256(raw).hexdigest(),
                    placement=channel_safe.cover_overlaps(regions, zones))

    def snapshot(self):
        folder = self.path.parent
        if (folder / '.covers-running').exists() or is_link(folder / '.covers-running'):
            raise PackError('A cover render may still be running. Wait for the writer and inspect the set.')
        names = [name for name, _ in visual_gate.cover_outputs.outputs(self.look if isinstance(self.look, str) else None).values()]
        names.append(self.path.name)
        if (folder / 'repeat-gate.json').exists() or is_link(folder / 'repeat-gate.json'):
            names.append('repeat-gate.json')
        if any((folder / name).resolve() != folder / name or not (folder / name).is_file() for name in names):
            raise PackError('Choose the original five covers and receipts together in their render folder.')
        return {name: sha256_of(folder / name) for name in names}

    def check(self, planned=None):
        try:
            if planned is not None:
                selected = {item['source']: item['source_hash'] for item in planned if 'source' in item}
                if any(selected.get(self.path.parent / name) != digest for name, digest in self.inputs.items()
                       if name != 'repeat-gate.json'):
                    raise PackError('The planned images differ from the cover check. Rebuild from one complete render.')
            if self.inputs == self.snapshot():
                return
        except OSError:
            pass
        raise PackError('The covers or their receipts changed during the build. Check the set and build again.')


def cover_run(planned):
    return next((item['cover_run'] for item in planned if 'cover_run' in item), None)


def cover_set_or_refuse(planned):
    """A pack with a cover also carries the cover for every other place it is
    shown (COVER_SET): each given by its kind, or else the drawer's file beside
    the packed cover.png, added here with the cover's logos. Refuses when one
    is missing or is not its size."""
    cover = next((p for p in planned if p.get('kind') == 'cover' and 'source' in p), None)
    missing = []
    for kind, file, size in COVER_SET:
        given = [p for p in planned if p.get('kind') == kind]
        if not given and cover is not None:
            src = cover['source'].with_name(file)
            if not src.is_file():
                missing.append(f'{file} ({KINDS[kind][1]})')
                continue
            section, name, purpose = KINDS[kind]
            item = {'kind': kind, 'logos': list(cover.get('logos') or []), 'evidence': None,
                    'section': section, 'name': name, 'purpose': purpose, 'source': src}
            planned.insert(planned.index(cover), item)
            given = [item]
        for item in given:
            try:
                from PIL import Image
            except ImportError:
                warn('Pillow is not installed, so the covers\' sizes were not checked (pip install pillow)')
                return
            try:
                with Image.open(item['source']) as im:
                    got = im.size
            except Exception as e:  # noqa: BLE001
                raise PackError(f'the cover {item["source"].name} could not be opened as a picture ({e})')
            held_to = own_size(item['source'], kind, size)
            if got != held_to:
                raise PackError(f'the cover {item["source"].name} is {got[0]} x {got[1]}; as {item["name"]} it must be '
                                f'{held_to[0]} x {held_to[1]}. {COVER_ROUTE}')
    if missing:
        raise PackError(f'the cover has none of these beside it ({cover["source"].parent}): {", ".join(missing)}. Every post carries a cover '
                        'for every place it is shown. ' + COVER_ROUTE)


def thumb_size_or_refuse(source, shape, label):
    """A wide thumbnail is 16:9 and at least 1280 x 720, and under the 2 MB
    YouTube takes; a tall one is 9:16 and at least 1080 x 1920."""
    want_w, want_h = THUMB_SIZE[shape]
    try:
        from PIL import Image
    except ImportError:
        warn(f'{label}: Pillow is not installed, so the thumbnail\'s size was not checked (pip install pillow)')
        return
    try:
        with Image.open(source) as im:
            w, h = im.size
    except Exception as e:  # noqa: BLE001
        raise PackError(f'{label}: the thumbnail could not be opened as a picture ({e})')
    if w * want_h != h * want_w or w < want_w:
        raise PackError(f'{label}: the {archive.SHAPES[shape]} thumbnail is {w} x {h}; it must be {want_w} x {want_h}, or larger in the '
                        f'same shape. Draw it with scripts/pages/build.py COVER_FACTS --thumbs')
    if shape == 'wide' and source.stat().st_size > THUMB_MAX_BYTES:
        raise PackError(f'{label}: the wide thumbnail is {source.stat().st_size / 1e6:.1f} MB, over the 2 MB YouTube takes')


def thumbnail_gate_or_refuse(post, planned):
    """Krish, 2026-10-12: "I always want a video thumbnail for all video sizes
    produced as an asset every time." A pack that holds a video with no
    thumbnail of its shape is refused. A thumbnail packed before its video is
    fine. Only his own words in "thumbnail_override" let one through."""
    have = {item['shape'] for item in planned if item.get('kind') == 'thumbnail'}
    videos = [item for item in planned if item.get('kind') == 'video' and not item.get('share')]
    missing = [item for item in videos if item['shape'] not in have]
    override = post.get('thumbnail_override')
    if missing and not (isinstance(override, str) and override.strip().lower().startswith('krish')):
        size = {'wide': 'thumb-wide-1280x720.jpg', 'tall': 'thumb-tall-1080x1920.jpg'}
        raise PackError('every video size gets its own thumbnail, and these have none:\n  - ' + '\n  - '.join(
            f'{item["name"]} has no {archive.SHAPES[item["shape"]]} thumbnail: draw it with scripts/pages/build.py COVER_FACTS --thumbs '
            f'and add {{"kind": "thumbnail", "shape": "{item["shape"]}", "file": ".../{size[item["shape"]]}", "logos": [...]}}'
            for item in missing) + '\n  Or record Krish\'s own words in "thumbnail_override".')


def fact_checked_body(post, base):
    """The words of the piece, from its fact-checked-text entry, or ''."""
    for entry in post.get('files') or []:
        if isinstance(entry, dict) and entry.get('kind') == 'fact-checked-text':
            if isinstance(entry.get('text'), str):
                return entry['text']
            if isinstance(entry.get('file'), str):
                try:
                    return (base / entry['file']).read_text(encoding='utf-8-sig')
                except OSError:
                    return ''
    return ''


def visual_gate_or_refuse(post, planned, base):
    """Krish, 2026-10-10: every picture and video carries the real logos of
    the companies the piece names, a piece about volume shows real pages
    piled up, and the cover matches its production receipt. Only
    his own words in "visual_gate_override" let a pack through without."""
    found = visual_gate.problems(post, planned, fact_checked_body(post, base), base)
    override = post.get('visual_gate_override')
    if found and not (isinstance(override, str) and override.strip().lower().startswith('krish')):
        raise PackError('the pack fails the visual gate:\n  - ' + '\n  - '.join(found) +
                        '\n  Fix it (scripts/post-pack/visual_gate.py), or record Krish\'s own words in "visual_gate_override".')


# Every packed file a reader sees words in. The READ ME and the manifest are
# the engine's own notes, never posted, so they are not read.
NAME_GATE_TEXT = ('.md', '.txt', '.srt', '.vtt', '.json', '.html', '.htm')


class _PageWords(html.parser.HTMLParser):
    """What a reader of a packed page sees or hears read out: its text, and
    each tag's alt, title and aria-label. Never a src, an href, a data URI, or
    a script's or a style's code."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.words, self._code = [], 0

    def handle_starttag(self, tag, attrs):
        if tag in ('script', 'style'):
            self._code += 1
        for key, value in attrs:
            if key in ('alt', 'title', 'aria-label') and value and not value.startswith('data:'):
                self.words.append(value)

    def handle_endtag(self, tag):
        if tag in ('script', 'style') and self._code:
            self._code -= 1

    def handle_data(self, data):
        if not self._code:
            self.words.append(data)


def _json_words(value):
    """Every string a JSON file holds, never its keys and never a data URI."""
    if isinstance(value, str):
        return [] if value.startswith('data:') else [value]
    if isinstance(value, list):
        return [w for v in value for w in _json_words(v)]
    if isinstance(value, dict):
        return [w for v in value.values() for w in _json_words(v)]
    return []


def packed_words(item):
    """The words a reader meets in one planned file, or None for a picture or a video."""
    suffix = Path(item['name']).suffix.lower()
    if suffix not in NAME_GATE_TEXT:
        return None
    raw = item['text'] if 'text' in item else item['source'].read_text(encoding='utf-8-sig', errors='replace')
    if suffix in ('.html', '.htm'):
        page = _PageWords()
        page.feed(raw)
        page.close()
        return '\n'.join(page.words)
    if suffix == '.json':
        try:
            return '\n'.join(_json_words(json.loads(raw)))
        except ValueError:
            return raw
    return raw


def name_gate_or_refuse(planned):
    """Krish, 2026-10-28: "Remember, no content refers to Krish, ever. I still
    see that popping up from time to time. Even articles written are not
    authored by Krish. My face only, for assets and the video format." Every
    packed text file (the article, its pages, scripts, captions and channel
    words) is read with the copy lint's name rule, and any hit stops the
    pack. A picture of his face is never read, whatever its file is called.
    There is no override: the ruling says "ever" (house rule NO_NAME)."""
    found = []
    for item in planned:
        words = packed_words(item)
        if words is None:
            continue
        found += [f'{item["path"]}: {json.dumps(hit["match"], ensure_ascii=False)}'
                  for hit in copy_lint.copy_lint(words, 'article_body') if hit['id'] == 'no_name']
    if found:
        raise PackError('the pack names Krish, and no public word may (house rule NO_NAME):\n  - ' + '\n  - '.join(found) +
                        '\n  Take the name out of the words. There is no override: "no content refers to Krish, ever."')


def reader_cards_or_refuse(planned):
    """A set in the News Bill look is filed only when a named reader has answered every card of it: each figure, quote and picture
    beside its source's own sentence, date and link (scripts/covers/bill_cards.py). Code cannot tell whether a caption means what
    its source means, so nothing here stands in for that reader. The answers are packed beside the covers. Returns the files it
    adds. A set in any other look is not touched."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'covers'))
    import bill_cards
    found, homes = bill_cards.gate([(item['path'], item['source']) for item in planned if item.get('source') is not None])
    if found:
        raise PackError('a set in the News Bill look is filed only when a named reader has compared every figure, quote and picture with its '
                        f'source, and every line of ours with the article. {len(found)} to settle:\n' + '\n'.join(found) + '\n' + bill_cards.HOW.format(' or '.join(str(home) for home in homes) or 'FOLDER')
                        + '. Keep any other picture outside that folder')
    added = []
    for answers in dict.fromkeys(path for home in homes for path in sorted(home.glob('bill-answers*.json'))):
        if answers.is_file():
            name = bill_cards.ANSWERS if not added else f'bill-answers-{len(added) + 1}.json'
            added.append({'kind': None, 'logos': [], 'evidence': None, 'section': COVERS, 'name': name, 'path': f'{COVERS}/{name}', 'source': answers,
                          'purpose': 'Who compared each figure, quote and picture with its source, and on what day.', 'source_hash': sha256_of(answers)})
    # A cut or an article figure keeps its cards in a file of its own, which goes with it.
    for item in planned if homes else []:
        cards = item['source'].with_name(item['source'].name + bill_cards.BESIDE) if item.get('source') is not None else None
        if cards is not None and cards.is_file():
            added.append({'kind': None, 'logos': [], 'evidence': None, 'section': COVERS, 'name': item['name'] + bill_cards.BESIDE, 'path': f'{COVERS}/{item["name"]}{bill_cards.BESIDE}',
                          'source': cards, 'purpose': 'What this picture prints, with the sentence each line is from.', 'source_hash': sha256_of(cards)})
    return added


_warned = set()


def warn(message):
    """A problem that does not stop the pack, said once on stderr."""
    if message not in _warned:
        _warned.add(message)
        print(f'post-pack: WARNING {message}', file=sys.stderr)


def script_name(entry, suffix):
    """The pack name of a video script given no "name", by its cut: the short
    and the 15-minute feature (house rule FEATURE) each get their own
    (plan_files.USUAL, where recording_match.py looks for them), so neither
    lands on the long script's video-script.md. None for the long cut, or a
    script that names no cut: it keeps video-script.<ext>."""
    cut = entry.get('cut') if entry.get('cut') in plan_files.USUAL else None
    if cut in (None, 'long'):
        return None
    return Path(plan_files.USUAL[cut]).stem + (suffix or '.md')


def story_gate(entry, text, label, series=None, piece=None):
    """Krish, 2026-10-06 (walk log F75): a script that does not make sense out
    loud, or stops dead on the number, is not packed; nor one a 12-year-old
    could not follow (house rule R7), nor one of a minute or more that does
    not close on the one thing Krish would do (never a list of orders, 2026-10-31) and end
    on "The full story is free at makeyourmindup.ai." (house rule SCRIPT_CLOSE,
    SCRIPT_CLOSE_LINE; Ruling, Krish, 2026-11-14: the voice check wins;
    series is the post's subchannel as a lane_slot, passed on and no longer
    checked: the series line is retired, house rule SERIES_OPENER). piece is
    the post's piece_id: a long cut config/long-cuts.json lifts for it is held
    to its own length (long_cut.py; Ruling, Krish, 2026-11-14: "lift if worth
    it"), and a lift that does not hold refuses the long cut. Only his own
    words in "story_check_override" let one through."""
    # The cut a script says it is ("cut": "long" or "short", or its name),
    # so the length rule holds (house rule TWO_CUTS, Krish 2026-10-11).
    cut = entry.get('cut') if entry.get('cut') in story_check.CUTS else story_check.cut_of(entry.get('name') or entry.get('file') or '')
    if cut is None:
        warn(f'{label}: the script\'s length was checked against neither cut, so a 3-minute or 90-second '
             f'script of the wrong length would pass (house rule TWO_CUTS). Add "cut": "long" or "short" to the entry.')
    lift, lift_why = None, []
    if piece and cut == 'long':
        import long_cut
        lift, lift_why = long_cut.lift_for(piece)
    found = lift_why + story_check.problems(text, cut, series, lift)
    override = entry.get('story_check_override')
    if found and not (isinstance(override, str) and override.strip().lower().startswith('krish')):
        raise PackError(f'{label}: the script fails the story check:\n  - ' + '\n  - '.join(found) +
                        '\n  Fix it (scripts/post-pack/story_check.py), or record Krish\'s own words in "story_check_override".')


def edge_gate(entry, source, label):
    """Krish, 2026-10-07, of a source line cut off at the bottom of an article
    picture: "stuff like this can't happen". A picture with anything running
    off an edge is not packed. Only his own words in "edge_check_override"
    let one through."""
    try:
        found = edge_check.problems(source)
    except Exception as e:  # noqa: BLE001
        raise PackError(f'{label}: the picture could not be opened to check its edges ({e})')
    override = entry.get('edge_check_override')
    if found and not (isinstance(override, str) and override.strip().lower().startswith('krish')):
        raise PackError(f'{label}: the picture is cut off:\n  - ' + '\n  - '.join(found) +
                        '\n  Fix it (scripts/post-pack/edge_check.py), or record Krish\'s own words in "edge_check_override".')


def library_purpose(value):
    return isinstance(value, str) and value.strip() and len(value.strip()) <= 200 and not library.CONTROL.search(value)


def and_list(items):
    return items[0] if len(items) == 1 else ', '.join(items[:-1]) + ' and ' + items[-1]


def read_me(post, folder, planned, made):
    """READ ME.txt: what the post is, where it went, and every file in the
    order of the folders, each with what it is for."""
    when = post['date']
    if post.get('launch'):
        heading = f'Launch post, {long_date(when)}'
    else:
        name = library.subchannel_name(post['subchannel'])
        heading = f'{name}, {long_date(when)}'
    lines = [post['subject'].strip(), heading]
    if isinstance(post.get('headline'), str) and post['headline'].strip():
        lines += [f'Headline: {post["headline"].strip()}']
    links = post.get('links') or {}
    if links:
        lines += ['', 'Where it is published:']
        lines += [f'- {where}: {url}' for where, url in links.items()]
    run = cover_run(planned)
    if run:
        lines += ['', 'Check the covers', *cover_notes(run.summary), cover_reference(run.summary)]
    lines += ['', 'What is in this folder, what each file is for, and where it goes.']
    for section in library.POST_SECTIONS:
        items = sorted((item for item in planned if item['section'] == section), key=lambda item: item['name'].lower())
        if not items:
            continue
        lines += ['', section]
        for item in items:
            shows = f' Shows the real logos of {and_list(item["logos"])}.' if item.get('logos') else ''
            lines += [f'- {item["name"]}', f'  {item["purpose"]}{shows}']
    lines += ['', f'Packed by the engine on {long_date(made)}. Every post is made by hand: '
                  'nothing in this folder has been posted by the engine.']
    return '\n'.join(lines) + '\n'


def build_context(post_path):
    """The post folder the post's piece is bound to (making.py post_folder_of), or None for a post with no piece or a
    piece nothing bound yet; the pack's own report then binds the folder it was built in (the first pack binds). A piece
    whose binding cannot be read is refused: never a pack under a guessed name (Krish, 2026-11-18: "bound to the piece
    in a bullet proof way")."""
    piece_id = making.piece_id_of(post_path)
    if not piece_id:
        return None, None
    try:
        data = making.read(piece_id)
        bound = making.folder_from(data)
        if 'checked_article' in data and not data['checked_article']:
            raise PackError('The current article needs a fresh fact check. The existing pack is untouched.')
    except making.MakingError as error:
        raise PackError(f'the piece\'s post folder could not be read from the engine ({error}), so the pack is not built: '
                        'run it again once the engine answers')
    if bound:
        print(f'post-pack: this piece is bound to the post folder "{bound}"; packing under it')
    return bound, data.get('checked_article')


def build(post_path, out=DEFAULT_OUT, replace=False, today=None, bound=None, checked=None):
    """Builds the pack folder. Returns {'folder', 'path', 'files'}. `bound` is the post folder the piece is bound to
    (build_context), which wins over the name the subject gives."""
    post_path = Path(post_path)
    try:
        post = json.loads(post_path.read_text(encoding='utf-8-sig'))
    except (OSError, json.JSONDecodeError) as error:
        raise PackError(f'{post_path} could not be read as JSON ({error})')
    if isinstance(post, dict) and post.get('piece_id') is not None:
        if not isinstance(post['piece_id'], str) or not making.UUID.fullmatch(post['piece_id']):
            raise PackError('Use the piece ID from the board. Leave it out for a private local example.')
        post['piece_id'] = post['piece_id'].lower()
    if bound and isinstance(post, dict):
        post = {**post, 'post_folder': bound}
    links = post.get('links') if isinstance(post, dict) else None
    if links is not None and (not isinstance(links, dict) or any(
            not isinstance(url, str) or not re.fullmatch(r'https://\S+', url) for url in links.values())):
        raise PackError('"links" must map where it is published to an https:// link')
    try:
        folder, planned = plan(post, post_path.parent)
    except (LibraryError, archive.ArchiveError) as error:
        raise PackError(str(error))
    out = output_directory(out)
    out.mkdir(parents=True, exist_ok=True)
    with pack_lock(out, folder):
        if (out / folder).exists() and not replace:
            raise PackError(f'{out / folder} already exists: give --replace to build it again')
        for item in planned:
            if 'source' in item:
                item['source_hash'] = sha256_of(item['source'])
        thumbnail_gate_or_refuse(post, planned)
        visual_gate_or_refuse(post, planned, post_path.parent)
        name_gate_or_refuse(planned)
        planned += reader_cards_or_refuse(planned)
        clock = datetime.now(timezone.utc)
        made = today or clock.date().isoformat()
        packed_at = today + 'T00:00:00Z' if today else clock.isoformat(timespec='milliseconds').replace('+00:00', 'Z')
        def readme_at(day):
            return read_me(post, folder, planned, day)

        with tempfile.TemporaryDirectory(dir=out, prefix='.building-') as tmp:
            staged = Path(tmp) / 'pack'
            staged.mkdir()
            data = write_pack(staged, planned, post, readme_at(made), folder, made, packed_at, checked)
            run = cover_run(planned)
            if run:
                run.check(planned)
            return install_pack(staged, out, data, replace, readme_at=readme_at)


def readme_entry(text):
    raw = text.encode('utf-8')
    return {'path': POST_README, 'purpose': 'What every file in this folder is for, and where it goes.',
            'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def write_pack(dest, planned, post, readme, folder, made, packed_at, checked):
    manifest = []
    for item in planned:
        target = dest / item['path']
        target.parent.mkdir(parents=True, exist_ok=True)
        if 'source' in item:
            expected = item['source_hash']
            shutil.copyfile(item['source'], target)
        else:
            expected = hashlib.sha256(item['text'].encode('utf-8')).hexdigest()
            target.write_text(item['text'], encoding='utf-8', newline='\n')
        manifest.append({'path': item['path'], 'purpose': item['purpose'], 'bytes': target.stat().st_size, 'sha256': expected})
    (dest / POST_README).write_text(readme, encoding='utf-8', newline='\n')
    manifest.append(readme_entry(readme))
    data = {
        'schema_version': 1,
        'post_folder': folder,
        'library_prefix': f'{POSTS}/{folder}',
        'packed_on': made,
        'packed_at': packed_at,
        'piece_id': post.get('piece_id') or None,
        'headline': post.get('headline') or None,
        'files': manifest,
    }
    run = cover_run(planned)
    if run:
        data['cover_checks'] = run.summary
    articles = [dest / item['path'] for item in planned if item.get('kind') == 'fact-checked-text']
    if len(articles) > 1:
        raise PackError('Choose one checked article for this pack.')
    if articles:
        text = articles[0].read_text(encoding='utf-8-sig').strip()
        if not text:
            raise PackError('The checked article is empty. Keep the previous pack.')
        data['checked_text_path'] = articles[0].relative_to(dest).as_posix()
        data['checked_text_sha256'] = hashlib.sha256(text.encode('utf-8')).hexdigest()
    if articles and data['piece_id'] and checked is None:
        raise PackError('The current article needs a fresh fact check. The existing pack is untouched.')
    if checked is not None:
        if (not isinstance(checked, dict) or not re.fullmatch(r'[0-9a-f]{64}', str(checked.get('parent_sha256')))
                or not articles or checked.get('text_sha256') != data['checked_text_sha256']):
            raise PackError('The package needs the exact checked article. The previous pack is untouched.')
        data['checked_parent_sha256'] = checked['parent_sha256']
    if articles:
        checked_draft(dest, data)
    (dest / MANIFEST).write_text(json.dumps(data, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    return data


def same_build(old, data, readme_at):
    """Compare the whole candidate as it would have been written on the original day.

    The generated instructions also contain a build date. Ignoring the file altogether
    would lose edits to the links or instructions that appear only there.
    """
    if 'packed_at' not in old:
        return False
    try:
        build_time(old)
    except PackError:
        return False
    original = readme_entry(readme_at(old['packed_on']))
    files = [original if item['path'] == POST_README else item for item in data['files']]
    return {**data, 'files': files, 'packed_on': old['packed_on'], 'packed_at': old['packed_at']} == old


def install_pack(staged, out, data, replace, *, readme_at=None):
    """Caller holds pack_lock. Only the short switch between complete directories interrupts readers."""
    folder = data['post_folder']
    dest = out / folder
    if read_manifest(staged / MANIFEST) != data or not matches_pack(staged, data):
        raise PackError('The staged pack is incomplete or changed. Check the files and retry.')
    previous = None
    if dest.exists() or is_link(dest):
        if not replace:
            raise PackError(f'{dest} already exists: give --replace to build it again')
        active = dest / MANIFEST
        if is_link(dest) or active.is_symlink() or not active.is_file():
            raise PackError(f'{dest} was not made by this tool, so it is left alone')
        old = read_manifest(active)
        if old['post_folder'] != folder or old.get('piece_id') != data.get('piece_id'):
            raise PackError('This folder belongs to a different piece. Check the binding before rebuilding.')
        # A prior approval on identical draft bytes must not cross a new
        # checked parent. Fresh QA changes the draft, even for re-used art.
        if (readme_at and data.get('checked_parent_sha256')
                and old.get('checked_parent_sha256') != data['checked_parent_sha256']):
            prior = next((f.get('sha256') for f in old['files'] if isinstance(f, dict) and f.get('path') == DRAFT), None)
            if prior and any(f['path'] == DRAFT and f['sha256'] == prior for f in data['files']):
                raise PackError('The article was checked again. Repeat QA and rebuild the publish draft first.')
        # An identical replay keeps its original time and receipt. An explicit
        # restore must always reproduce the selected manifest byte for byte.
        replay = (same_build(old, data, readme_at) if readme_at
                  else sha256_of(staged / MANIFEST) == sha256_of(active))
        if replay and matches_pack(dest, old):
            return {'folder': folder, 'path': str(dest), 'files': [f['path'] for f in data['files']]}
        if (dest / ARCHIVED).exists() or (dest / ARCHIVED).is_symlink():
            raise PackError(f'{dest} already contains {ARCHIVED}. Check the folder before replacing it.')
        previous = Path(tempfile.mkdtemp(dir=out, prefix=f'.previous-{sha256_of(active)}-'))
        try:
            dest.rename(previous / 'pack')
        except BaseException:
            previous.rmdir()
            raise
    try:
        if previous:
            (previous / 'pack' / MANIFEST).rename(previous / 'pack' / ARCHIVED)
        staged.rename(dest)
    except BaseException:
        if previous:
            saved = previous / 'pack'
            if (saved / ARCHIVED).exists():
                (saved / ARCHIVED).rename(saved / MANIFEST)
            saved.rename(dest)
            previous.rmdir()
        raise
    result = {'folder': folder, 'path': str(dest), 'files': [f['path'] for f in data['files']]}
    if previous:
        result['previous'] = previous.name
    return result


def inspect_pack(folder, max_days=None, today=None):
    """Return the operator transcript and age warning for callers of the original inspection helper."""
    result = review(folder, max_days, today)
    if result.issue:
        raise PackError(result.issue)
    return result.lines(), bool(result.warning)


def restore_pack(out, version):
    """Restore one verified version locally without touching decisions or sending files."""
    out = output_directory(out)
    saved, marker, data, digest = verified_version(out, version)
    with pack_lock(out, data['post_folder']), tempfile.TemporaryDirectory(dir=out, prefix='.restoring-') as tmp:
        if marker.name == MANIFEST:
            marker.rename(saved / ARCHIVED)
        staged = Path(tmp) / 'pack'
        shutil.copytree(saved, staged, symlinks=True)
        (staged / ARCHIVED).rename(staged / MANIFEST)
        if sha256_of(staged / MANIFEST) != digest:
            raise PackError('Restore verification failed. The current pack is untouched.')
        return install_pack(staged, out, data, True)


# ---------------------------------------------------------------- self-test

def self_test():
    failures, count = [], 0
    cases_count, cases_failures = library.check_cases(library.read_cases())
    count += cases_count
    failures += cases_failures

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
        except PackError as error:
            if want not in str(error):
                failures.append(f'{label}: refused with {str(error)!r}, want {want!r}')
            return
        failures.append(f'{label}: gave {got!r}, want a refusal containing {want!r}')

    # Warnings are collected, not printed, so the self-test's own output stays clean.
    with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stderr(io.StringIO()) as said:
        _warned.clear()
        # Match the resolved output path when injecting a failed rename on Windows.
        tmp = Path(tmp).resolve()
        work = tmp / 'work'
        for name, body in (('out/substack.html', b'<p>post</p>'), ('out/page.html', b'<p>page</p>'),
                           ('body.md', b'The words.\n'), ('out/email-pictures-off.html', b'<p>email</p>'),
                           ('out/cover.png', b'cover'), ('img/1-look-or-pay.png', b'one'),
                           ('script.md', b"I've been following how money is changing because of AI.\n\nWhy does this matter? Say this.\n"), ('v-9x16.mp4', b'tall'), ('v-16x9.mp4', b'wide'),
                           ('share/v-9x16.mp4', b'tall share'), ('card.png', b'card')):
            (work / name).parent.mkdir(parents=True, exist_ok=True)
            (work / name).write_bytes(body)
        from PIL import Image, ImageDraw
        whole = Image.new('RGB', (340, 320), (183, 166, 255))
        ImageDraw.Draw(whole).rounded_rectangle((20, 40, 320, 280), 12, fill=(12, 21, 18))
        whole.save(work / 'img/1-look-or-pay.png')
        whole.save(work / 'card.png')
        whole.crop((0, 0, 340, 270)).save(work / 'img/cut.png')
        # The 1200 x 630 cover Substack's upload box asks for, beside cover.png
        # with its receipt, as scripts/pages/build.py --cover writes them.
        for _, file, size in COVER_SET:
            Image.new('RGB', size, (12, 21, 18)).save(work / 'out' / file)
            (work / 'out' / file.replace('.png', '.json')).write_text(json.dumps({'sha256': sha256_of(work / 'out' / file),
                                                                                 'template': 'receipt', 'proof': {'html': {'path': 'figure.html'}}, 'portrait': False, 'rows': []}), encoding='utf-8')
        Image.new('RGB', (1200, 800), (12, 21, 18)).save(work / 'img/three-two.png')
        # A thumbnail for each video size, with the drawer's receipt beside them
        # (scripts/pages/build.py --thumbs), so the visual gate takes them.
        (work / 'thumbs').mkdir()
        Image.new('RGB', (1280, 720), (12, 21, 18)).save(work / 'thumbs/thumb-wide-1280x720.jpg')
        Image.new('RGB', (1080, 1920), (12, 21, 18)).save(work / 'thumbs/thumb-tall-1080x1920.jpg')
        Image.new('RGB', (1080, 1350), (12, 21, 18)).save(work / 'thumbs/thumb-4x5.jpg')
        (work / 'thumbs/thumb.gif').write_bytes(b'GIF89a')
        (work / 'thumbs/thumbs.json').write_text(json.dumps({'template': 'receipt', 'proof': {'html': {'path': 'figure.html'}}, 'portrait': False, 'logos': [], 'files': [
            {'file': name, 'shape': shape, 'sha256': hashlib.sha256((work / 'thumbs' / name).read_bytes()).hexdigest()}
            for name, shape in (('thumb-wide-1280x720.jpg', 'wide'), ('thumb-tall-1080x1920.jpg', 'tall'))]}), encoding='utf-8')
        (work / 'package.json').write_text(json.dumps({'ok': True, 'package': {
            'title': 'When an AI agent shops for you, who gets paid?',
            'alternates': [{'title': 'Amazon blocked it. Shopify paid it.', 'why': 'x'}],
            'description': 'Two answers to one agent.',
            'substack_title': 'Who gets paid', 'substack_subtitle': 'Same agent, opposite answers.'}}), encoding='utf-8')
        post = {
            'date': '2026-10-05', 'subchannel': 'follow_the_money', 'subject': 'Who gets paid',
            'headline': 'When an AI agent does your shopping, who gets paid?',
            'links': {'Substack': 'https://home.makeyourmindup.ai/p/who-gets-paid'},
            'files': [
                {'kind': 'substack-copy', 'file': 'out/substack.html'},
                {'kind': 'web-page', 'file': 'out/page.html'},
                {'kind': 'fact-checked-text', 'file': 'body.md'},
                {'kind': 'email-pictures-off', 'file': 'out/email-pictures-off.html'},
                {'kind': 'cover', 'file': 'out/cover.png'},
                {'kind': 'image', 'file': 'img/1-look-or-pay.png'},
                {'kind': 'video-script', 'file': 'script.md'},
                {'kind': 'video-words', 'file': 'package.json'},
                {'kind': 'video', 'shape': 'tall', 'file': 'v-9x16.mp4', 'share': 'share/v-9x16.mp4'},
                {'kind': 'video', 'shape': 'wide', 'file': 'v-16x9.mp4'},
                {'kind': 'thumbnail', 'shape': 'tall', 'file': 'thumbs/thumb-tall-1080x1920.jpg'},
                {'kind': 'thumbnail', 'shape': 'wide', 'file': 'thumbs/thumb-wide-1280x720.jpg'},
                {'kind': 'linkedin-post', 'text': 'When an AI agent does your shopping, who gets paid?'},
                {'kind': 'linkedin-card', 'file': 'card.png'},
                {'category': 'social', 'file': 'card.png', 'name': 'quote card.png', 'purpose': 'A quote card for Instagram.'},
            ],
        }
        # the house drawer's receipt, so the visual gate takes the cover (visual_gate.py)
        (work / 'out' / 'cover.json').write_text(json.dumps({'sha256': hashlib.sha256((work / 'out' / 'cover.png').read_bytes()).hexdigest(),
                                                             'template': 'receipt', 'proof': {'html': {'path': 'figure.html'}}, 'portrait': False, 'rows': []}), encoding='utf-8')
        (work / 'post.json').write_text(json.dumps(post), encoding='utf-8')
        out = tmp / 'packs'
        built = build(work / 'post.json', out, today='2026-10-06')
        folder = '2026-10-05 Mon follow.the.money - Who gets paid'
        check('folder', built['folder'], folder)
        # script.md names no cut, so the length rule could not run: the pack is
        # built, with a warning that names the fix (house rule TWO_CUTS).
        check('a script with no cut warns that its length was checked against neither cut',
              ('file 7 (video-script)' in said.getvalue(), 'checked against neither cut' in said.getvalue(),
               'Add "cut": "long" or "short" to the entry.' in said.getvalue()), (True, True, True))
        pack = out / folder
        found = sorted(str(p.relative_to(pack)).replace('\\', '/') for p in pack.rglob('*') if p.is_file())
        expected = sorted([
            '.pack.json', 'READ ME.txt',
            '1 Article/substack-copy.html', '1 Article/web-page.html', '1 Article/text-that-passed-the-fact-check.md',
            '1 Article/email-pictures-off.html',
            '2 Covers and images/substack-feed-1200x800.png', '2 Covers and images/substack-cover-1200x630.png',
            '2 Covers and images/share-card-1200x675.png', '2 Covers and images/square-1080x1080.png',
            '2 Covers and images/vertical-cover-1080x1920-shorts-tiktok-reels.png', '2 Covers and images/1-look-or-pay.png',
            '3 Video/video-script.md', '3 Video/youtube-and-substack-words.txt',
            '3 Video/Who gets paid - tall 9x16 - Shorts, Reels, TikTok, LinkedIn.mp4',
            '3 Video/share/Who gets paid - tall 9x16 - Shorts, Reels, TikTok, LinkedIn.mp4',
            '3 Video/Who gets paid - wide 16x9 - YouTube, Substack.mp4',
            '3 Video/Who gets paid - tall 9x16 - thumbnail.jpg', '3 Video/Who gets paid - wide 16x9 - thumbnail.jpg',
            '4 Social/linkedin-post.txt', '4 Social/linkedin-card.png', '4 Social/quote card.png',
        ])
        check('the files and their folders', found, expected)
        for name in expected:
            if name != '.pack.json':
                check(f'a library path: {name}', library.refusal(f'{POSTS}/{folder}/{name}'), None)
        check('copied byte for byte', (pack / '3 Video/share/Who gets paid - tall 9x16 - Shorts, Reels, TikTok, LinkedIn.mp4').read_bytes(), b'tall share')
        check('a thumbnail copied byte for byte', (pack / '3 Video/Who gets paid - wide 16x9 - thumbnail.jpg').read_bytes(),
              (work / 'thumbs/thumb-wide-1280x720.jpg').read_bytes())
        check('originals kept', (work / 'v-9x16.mp4').read_bytes(), b'tall')
        for kind, file, _ in COVER_SET:
            check(f'{file} beside cover.png is packed as {KINDS[kind][1]}, byte for byte', (pack / COVERS / KINDS[kind][1]).read_bytes(),
                  (work / 'out' / file).read_bytes())
        readme = (pack / POST_README).read_text(encoding='utf-8')
        manifest = json.loads((pack / MANIFEST).read_text(encoding='utf-8'))
        check('article digest mismatch', matches_pack(pack, dict(manifest, checked_text_sha256='0' * 64)), False)
        check('manifest prefix', manifest['library_prefix'], f'{POSTS}/{folder}')
        check('manifest lists every file', sorted(f['path'] for f in manifest['files']), sorted(n for n in expected if n != '.pack.json'))
        for item in manifest['files']:
            if item['path'] != POST_README:
                count += 1
                if f'- {item["path"].split("/", 1)[1]}' not in readme or item['purpose'] not in readme:
                    failures.append(f'READ ME is missing {item["path"]} or what it is for')
            check(f'manifest hash: {item["path"]}', item['sha256'], sha256_of(pack / item['path']))
        for words in ('follow.the.money, Monday 5 October 2026', 'https://home.makeyourmindup.ai/p/who-gets-paid',
                      "Upload it in Substack's post settings", 'Post it to Shorts (YouTube Shorts), Reels (Instagram Reels), TikTok and LinkedIn.',
                      THUMB_PURPOSE['wide'], THUMB_PURPOSE['tall'],
                      'Packed by the engine on Tuesday 6 October 2026'):
            count += 1
            if words not in readme:
                failures.append(f'READ ME does not say {words!r}')
        check('no long dashes in the READ ME', [ch for ch in readme if ch in '\u2013\u2014'], [])
        check('the YouTube and Substack words', (pack / '3 Video/youtube-and-substack-words.txt').read_text(encoding='utf-8').splitlines()[:4],
              ['YOUTUBE', 'Title: When an AI agent shops for you, who gets paid?', 'Other titles:', '- Amazon blocked it. Shopify paid it.'])

        refused('built twice', lambda: build(work / 'post.json', out), 'already exists')
        again = build(work / 'post.json', out, replace=True, today='2026-10-06')
        check('built again with --replace', again['folder'], folder)

        from unittest.mock import patch
        check('same-day replay keeps one pack and no redundant history', list(out.iterdir()), [pack])

        next_day = build(work / 'post.json', out, replace=True, today='2026-10-07')
        check('next-day replay keeps the original time and receipt', read_manifest(pack / MANIFEST), manifest)
        check('next-day replay keeps one pack and no redundant history', 'previous' in next_day, False)
        # Change only the links in the generated READ ME. This is a real revision.
        (work / 'post.json').write_text(json.dumps({**post, 'links': {}}), encoding='utf-8')

        def rebuild():
            return build(work / 'post.json', out, replace=True, today='2026-10-07')

        with patch.object(shutil, 'copyfile', side_effect=OSError('disk full')):
            try:
                rebuild()
            except OSError as error:
                check('interrupted copy', str(error), 'disk full')
            else:
                failures.append('an interrupted copy succeeded')
        check('an interrupted copy leaves every old file intact', matches_pack(pack, manifest), True)
        with patch.object(shutil, 'copyfile', side_effect=lambda src, dst: dst.write_bytes(b'partial')):
            refused('a short copy', rebuild, 'staged pack is incomplete')
        check('a short copy leaves the old manifest intact', read_manifest(pack / MANIFEST), manifest)
        with pack_lock(out, folder):
            refused('concurrent replacement', rebuild, 'Another build or transfer holds')

        rename = Path.rename

        def fail_switch(path, target):
            if target == pack and path.parent.name.startswith('.building-'):
                raise OSError('switch failed')
            return rename(path, target)

        with patch.object(Path, 'rename', fail_switch):
            try:
                rebuild()
            except OSError as error:
                check('switch failed', str(error), 'switch failed')
            else:
                failures.append('a failed switch succeeded')
        check('a failed switch restores the previous manifest', read_manifest(pack / MANIFEST), manifest)
        check('a failed switch restores every previous file', matches_pack(pack, manifest), True)

        version = rebuild()['previous']
        check('replacement quarantines the old manifest', list(out.rglob(MANIFEST)), [pack / MANIFEST])
        check('the replacement is current', read_manifest(pack / MANIFEST)['packed_on'], '2026-10-07')
        lines, stale = inspect_pack(pack, 1, date(2026, 10, 8))
        check('age at the limit is current', stale, False)
        check('the editor sees the verified previous version', any(version in line for line in lines), True)
        check('past the chosen limit prompts a freshness check', inspect_pack(pack, 1, date(2026, 10, 9))[1], True)
        refused('future pack date', lambda: inspect_pack(pack, 1, date(2026, 10, 6)), 'future')
        replacement = restore_pack(out, version)['previous']
        check('restore selects the exact old manifest', read_manifest(pack / MANIFEST), manifest)
        check('restore leaves one current pack', list(out.rglob(MANIFEST)), [pack / MANIFEST])
        (out / replacement / 'pack' / POST_README).write_text('altered', encoding='utf-8')
        refused('tampered history', lambda: restore_pack(out, replacement), 'changed or is incomplete')
        refused('a version outside the output directory', lambda: restore_pack(out, '../' + version), 'intact previous')
        check('bad restore keeps current pack intact', matches_pack(pack, manifest), True)
        interrupted = Path(tempfile.mkdtemp(dir=out, prefix=f'.previous-{sha256_of(pack / MANIFEST)}-'))
        pack.rename(interrupted / 'pack')
        restore_pack(out, interrupted.name)
        check('restore after a hard stop before the manifest rename', matches_pack(pack, manifest), True)
        check('interrupted archive is quarantined after recovery', list(out.rglob(MANIFEST)), [pack / MANIFEST])

        def variant(**changes):
            changed = {**post, **changes}
            (work / 'variant.json').write_text(json.dumps(changed), encoding='utf-8')
            return build(work / 'variant.json', tmp / 'other')

        refused('a day that does not match', lambda: variant(day='Wed'), 'its day is Mon, not Wed')
        # One piece, one folder (Krish, 2026-11-18): the folder the piece is bound to wins over the subject's name, and a
        # bound folder for another date is refused, never a second folder.
        bound_name = post['date'] + ' Mon follow.the.money - Bound by his drop'
        check('a bound post folder wins over the subject', build(work / 'post.json', tmp / 'bound', bound=bound_name)['folder'], bound_name)
        refused('a bound folder for another date', lambda: build(work / 'post.json', tmp / 'bound2', bound='2026-10-07 Wed under.the.hood - Elsewhere'),
                'never make a second folder')
        refused('an unknown kind', lambda: variant(files=[{'kind': 'tiktok-dance', 'file': 'card.png'}]), 'not a kind this tool knows')
        refused('a file with no purpose', lambda: variant(files=[{'category': 'social', 'file': 'card.png'}]), 'say what the file is for')
        refused('a file that is missing', lambda: variant(files=[{'kind': 'cover', 'file': 'nope.png'}]), 'is not a file')
        (work / 'lone').mkdir()
        shutil.copyfile(work / 'out/cover.png', work / 'lone/cover.png')
        shutil.copyfile(work / 'out/cover.json', work / 'lone/cover.json')
        refused('a cover with none of the others beside it', lambda: variant(files=[{'kind': 'cover', 'file': 'lone/cover.png'}]),
                'cover-1200x630.png (substack-cover-1200x630.png), cover-1200x675.png')
        for _, file, _ in COVER_SET[1:]:
            shutil.copyfile(work / 'out' / file, work / 'lone' / file)
        refused('a cover missing only the Substack upload one', lambda: variant(files=[{'kind': 'cover', 'file': 'lone/cover.png'}]),
                'the cover has none of these beside it (')
        refused('a Substack cover that is not 1200 x 630', lambda: variant(files=[{'kind': 'substack-cover', 'file': 'img/three-two.png'}]),
                'is 1200 x 800; as substack-cover-1200x630.png it must be 1200 x 630')
        refused('a vertical cover that is not 1080 x 1920', lambda: variant(files=[{'kind': 'vertical-cover', 'file': 'img/three-two.png'}]),
                'it must be 1080 x 1920')
        refused('two files with one name', lambda: variant(files=[{'kind': 'image', 'file': 'card.png'}, {'kind': 'share-card', 'file': 'card.png', 'name': 'CARD.png'}]), 'would both be')
        refused('a type the library does not take', lambda: variant(files=[{'category': 'social', 'file': 'card.png', 'name': 'card.exe', 'purpose': 'x'}]), 'does not take this kind of file')
        refused('a video with no shape', lambda: variant(files=[{'kind': 'video', 'file': 'v-9x16.mp4'}]), 'needs "shape"')
        refused('a video for a place the archive rule does not know', lambda: variant(files=[{'kind': 'video', 'shape': 'tall', 'file': 'v-9x16.mp4', 'post_to': ['Facebook']}]), 'is not a place to post')
        refused('a link that is not https', lambda: variant(links={'Substack': 'http://x'}), 'https://')
        wide_video = {'kind': 'video', 'shape': 'wide', 'file': 'v-16x9.mp4'}
        wide_thumb = {'kind': 'thumbnail', 'shape': 'wide', 'file': 'thumbs/thumb-wide-1280x720.jpg'}
        refused('a video with no thumbnail of its shape', lambda: variant(files=[wide_video]),
                'has no wide 16x9 thumbnail: draw it with scripts/pages/build.py COVER_FACTS --thumbs')
        refused('the tall thumbnail does not stand in for the wide one', lambda: variant(files=[wide_video, {'kind': 'thumbnail', 'shape': 'tall', 'file': 'thumbs/thumb-tall-1080x1920.jpg'}]),
                'has no wide 16x9 thumbnail')
        check('a video and its thumbnail pack', bool(variant(subject='Wide and its thumbnail', files=[wide_video, wide_thumb])), True)
        check('a thumbnail may be packed before its video', bool(variant(subject='Thumbnail first', files=[wide_thumb])), True)
        check('Krish can let a video through without one in his own words',
              bool(variant(subject='Thumbnail override', thumbnail_override='Krish, 2026-10-12: post it with the frame YouTube picks', files=[wide_video])), True)
        refused('a thumbnail with no shape', lambda: variant(files=[{'kind': 'thumbnail', 'file': 'thumbs/thumb-wide-1280x720.jpg'}]), 'a thumbnail needs "shape"')
        refused('a thumbnail of the wrong size for its shape', lambda: variant(files=[{'kind': 'thumbnail', 'shape': 'wide', 'file': 'thumbs/thumb-tall-1080x1920.jpg'}]),
                'the wide 16x9 thumbnail is 1080 x 1920; it must be 1280 x 720')
        refused('a 4:5 picture is not a tall thumbnail', lambda: variant(files=[{'kind': 'thumbnail', 'shape': 'tall', 'file': 'thumbs/thumb-4x5.jpg'}]),
                'it must be 1080 x 1920')
        refused('a thumbnail that is not a JPEG or PNG', lambda: variant(files=[{'kind': 'thumbnail', 'shape': 'wide', 'file': 'thumbs/thumb.gif'}]), 'is a JPEG or PNG picture')
        refused('two thumbnails of one shape', lambda: variant(files=[wide_thumb, dict(wide_thumb)]), 'would both be')
        (work / 'hand').mkdir()
        shutil.copyfile(work / 'thumbs/thumb-wide-1280x720.jpg', work / 'hand/thumb-wide-1280x720.jpg')
        refused('a thumbnail the house drawer did not make fails the visual gate',
                lambda: variant(files=[{'kind': 'thumbnail', 'shape': 'wide', 'file': 'hand/thumb-wide-1280x720.jpg'}]), 'was not drawn by the house drawer')
        refused('a picture cut off at an edge', lambda: variant(files=[{'kind': 'image', 'file': 'img/cut.png'}]), 'is cut off')
        check('Krish can let a cut picture through in his own words', bool(variant(subject='Edge override', files=[{'kind': 'image', 'file': 'img/cut.png', 'edge_check_override': 'Krish, 2026-10-07: it bleeds on purpose'}])), True)
        # House rule NO_NAME (Krish, 2026-10-28: "no content refers to Krish, ever"): no override.
        (work / 'byline.html').write_text('<p class="byline">By Krish Raja \u00b7 5 October 2026</p>', encoding='utf-8')
        refused('a web page with his name in the byline', lambda: variant(files=[{'kind': 'web-page', 'file': 'byline.html'}]),
                'names Krish, and no public word may')
        (work / 'alt.html').write_text('<img src="data:image/png;base64,QUJD" alt="Krish on the follow.the.money cover">', encoding='utf-8')
        refused('a picture whose alt text names him', lambda: variant(files=[{'kind': 'substack-copy', 'file': 'alt.html'}]), '"Krish"')
        (work / 'linked.html').write_text('<p>The words.</p><img src="krish.png" alt="The cover"><a href="https://krishraja.com/">Read it</a>'
                                          '<script>var by = "Krish"</script>', encoding='utf-8')
        check('a page with his name only in a src, an href or a script packs', bool(variant(subject='Linked page', files=[{'kind': 'web-page', 'file': 'linked.html'}])), True)
        (work / 'captions.srt').write_text("1\n00:00:00,000 --> 00:00:02,000\nHi, I'm Krish.\n", encoding='utf-8')
        refused('captions that name him', lambda: variant(files=[{'kind': 'captions', 'file': 'captions.srt'}]), 'captions.srt: "Krish"')
        refused('a LinkedIn post that names him, with an override that never applies',
                lambda: variant(files=[{'kind': 'linkedin-post', 'text': 'More from Krish Raja at makeyourmindup.ai', 'story_check_override': 'Krish, 2026-10-28'}]),
                'linkedin-post.txt: "Krish Raja"')
        shutil.copyfile(work / 'img/1-look-or-pay.png', work / 'img/krish.png')
        check('a picture of his face named krish.png packs', bool(variant(subject='Face file', files=[{'kind': 'image', 'file': 'img/krish.png'}])), True)
        refused('a script that fails the story check', lambda: variant(files=[{'kind': 'video-script', 'text': 'One: the billion. Real, with small print.'}]), 'fails the story check')
        check('Krish can let one through in his own words', bool(variant(files=[{'kind': 'video-script', 'text': 'Hello.', 'story_check_override': 'Krish, 2026-10-06: record it as it is'}])), True)
        before = said.getvalue()
        refused('a script given its cut is held to that length', lambda: variant(files=[{'kind': 'video-script', 'text': 'Why does this matter? Say this.', 'cut': 'short'}]), 'the short cut is 6 spoken words')
        check('a script given its cut raises no warning', said.getvalue(), before)
        launch = variant(launch=True, subchannel=None, subject='Launch hello', files=[{'kind': 'video-script', 'text': 'Why are we here? Hello.'}])
        check('a launch post', launch['folder'], '2026-10-05 Launch - Launch hello')
        check('text given in the post file', (tmp / 'other' / launch['folder'] / '3 Video' / 'video-script.md').read_text(encoding='utf-8'), 'Why are we here? Hello.\n')
        # The 15-minute feature (house rule FEATURE): a third script given no "name" gets its own file, never the long one's.
        (work / 'scripts').mkdir()
        (work / 'scripts' / 'long.md').write_text('The long words.\n', encoding='utf-8')
        (work / 'scripts' / 'feature.md').write_text('The feature words.\n', encoding='utf-8')
        his = 'Krish, 2026-10-21: record it as it is'
        three = variant(subject='Three cuts', files=[
            {'kind': 'video-script', 'file': 'scripts/long.md', 'cut': 'long', 'story_check_override': his},
            {'kind': 'video-script', 'text': 'The short words.', 'cut': 'short', 'story_check_override': his},
            {'kind': 'video-script', 'file': 'scripts/feature.md', 'cut': 'feature', 'story_check_override': his}])
        video = tmp / 'other' / three['folder'] / '3 Video'
        check('long, short and feature scripts with no "name" are three distinct files in the pack, each with its own words',
              {n: (video / n).read_text(encoding='utf-8') for n in ('video-script.md', 'video-script-90-seconds.md', 'video-script-feature.md')},
              {'video-script.md': 'The long words.\n', 'video-script-90-seconds.md': 'The short words.\n', 'video-script-feature.md': 'The feature words.\n'})
        check('the pack names are where recording_match.py looks for each cut', [script_name({'cut': c}, '.md') for c in ('long', 'short', 'feature', None)],
              [None, 'video-script-90-seconds.md', 'video-script-feature.md', None])
        (out / folder / MANIFEST).unlink()
        refused('a folder this tool did not make', lambda: build(work / 'post.json', out, replace=True), 'was not made by this tool')
        check('a folder this tool did not make is left alone', (out / folder / POST_README).is_file(), True)
    return count, failures


def main():
    ap = argparse.ArgumentParser(description="One post's launch set, sorted into its folder for Krish's asset library.")
    ap.add_argument('post', nargs='?', help='the post file (README.md has every field)')
    ap.add_argument('--out', help=f'where to build the pack (default: {DEFAULT_OUT.relative_to(library.ROOT)})')
    ap.add_argument('--replace', action='store_true', help='build again over a pack this tool made before')
    ap.add_argument('--inspect', metavar='FOLDER', help='verify a local pack and list its verified restore candidates')
    ap.add_argument('--compare', metavar='ARTICLE', help='with --inspect, show the first edit and exit 2 when the text differs')
    ap.add_argument('--evidence', metavar='CHECK.json', help='with --inspect, compare a saved fact-check response to the packed article')
    ap.add_argument('--report', metavar='REVIEW.html', help='with --inspect, save a new private offline review outside the pack')
    ap.add_argument('--max-days', type=int, help='with --inspect, exit 2 when the pack exceeds this many UTC days')
    ap.add_argument('--restore', metavar='VERSION', help='restore a verified local version by its 12-character code or full archive name')
    ap.add_argument('--self-test', action='store_true', help='check the naming, the path rule and a build in a temporary folder')
    a = ap.parse_args()
    if a.max_days is not None and (not a.inspect or a.max_days < 0):
        ap.error('--max-days needs --inspect and a non-negative day count')
    if (a.compare or a.report or a.evidence) and not a.inspect:
        ap.error('--compare, --evidence and --report need --inspect FOLDER')
    if a.inspect:
        if a.post or a.restore or a.replace or a.out or a.self_test:
            ap.error('--inspect takes a folder with optional --compare, --evidence, --report and --max-days')
        try:
            result = review(a.inspect, a.max_days, compare=a.compare, evidence=a.evidence)
            print('\n'.join(result.lines()), file=sys.stderr if result.issue else sys.stdout)
            if a.report:
                print(f'Private review: {write_report(result, a.report)}')
        except (PackError, OSError, RuntimeError) as error:
            sys.exit(f'post-pack: {error}')
        sys.exit(result.status)
    if a.self_test:
        count, failures = self_test()
        if failures:
            print('\n'.join(failures), file=sys.stderr)
            sys.exit(f'post-pack self-test failed: {len(failures)} of {count} checks')
        print(f'post-pack self-test passed: {count} checks')
        return
    if a.restore:
        if a.post or a.replace:
            ap.error('--restore takes only a version and optional --out')
        try:
            result = restore_pack(a.out or DEFAULT_OUT, a.restore)
        except (PackError, OSError) as error:
            sys.exit(f'post-pack: {error}')
        print(f'Restored {result["path"]} locally. Check current approvals before use. Nothing sent.')
        if 'previous' in result:
            print(f'Previous version: {result["previous"]}')
        return
    if not a.post:
        ap.error('give the post file, or --self-test')
    try:
        bound, checked = build_context(a.post)
        result = build(a.post, a.out or DEFAULT_OUT, a.replace, bound=bound, checked=checked)
    except (PackError, LibraryError, OSError, UnicodeError) as error:
        sys.exit(f'post-pack: {error}')
    print(f'Packed {len(result["files"])} files into {result["path"]}')
    if 'previous' in result:
        print(f'Previous version: {result["previous"]} (use --restore with the same output directory)')
    for name in result['files']:
        print(f'  {name}')
    piece_id = making.piece_id_of(a.post)
    if piece_id:
        making.report(piece_id, making.pack_patch(result['path'], piece_id=piece_id) | making.visual_gate_patch(a.post), 'pack built, visual gate passed')
    print(f'Check the local files: python scripts/post-pack/build.py --inspect "{result["path"]}"')


if __name__ == '__main__':
    main()
