#!/usr/bin/env python3
"""piece_manifest: the piece's `0 Publish/manifest.json`, what Growth checks every go-live against (W2.8).

Growth posts what Krish approved (docs/GROWTH-HANDOFF.md). It reads this file by a direct download link and its sha256,
named in the go-live dispatch (`growth-go-live-manifest`, `piece_manifest`), and holds any Buffer draft that is not
exactly its channel's post here (growth-makeyourmindup engine/run/piece_manifest.py). The closed shape is Growth's,
copied from its main at 38fada1 into config/schema/piece-manifest.schema.json:

    {"schema": "content-engine-piece-manifest/1", "piece_id", "approval_sha256",
     "qa": {"state": "passed" | "held" | "failed", "checked_at"},
     "assets": [{"name", "drive_id", "sha256", "order"}],
     "channels": {channel: {"words", "alt_text": [text, ...] | null, "assets": [name, ...],
                            "cover": {"asset", "sha256", "cover_offset_ms": int | null},
                            "title": "..."  (1.1 only)}}}

Minor version 1.1 (2026-11-26): the captions step (scripts/post-pack/channel_captions.py; Ruling, Krish, 2026-11-26,
content-engine writes the captions at make time) adds an optional per-channel "title", the channel's post title (a
YouTube title). A manifest whose channels carry a title says schema content-engine-piece-manifest/1.1; one without
stays /1, byte for byte as before. Growth's verifier (engine/run/piece_manifest.py) must accept /1.1 and the optional
title before a titled manifest is dispatched to it.

Every posted video carries its designed cover (Ruling, Krish, 2026-11-15; docs/production/COVER-STANDARD.md, "Every
posted video carries its designed cover"). A channel that posts a video (instagram, facebook, tiktok, youtube, threads,
x) names its cover: an image asset in this manifest (vertical_cover, thumb_tall, thumb_wide, square_cover, or face_cover_tall and face_cover_wide with his face) and its
sha256, so the posting route knows which image is the cover. cover_offset_ms is the time in the cut where that same cover
is built in as the closing frames, or null when it is not: a route that cannot set a cover image (Buffer takes only a
frame time, thumbnailOffset) may post the video only when cover_offset_ms is set and its thumbnailOffset equals it;
otherwise the slot is held. Growth implements the posting side.

An off-day post Krish does not record (a meme, a carousel, a voiceover short) is approved as an idea first and made
later. `offday` below writes its draft and its captions receipt together, once its files are finished.

Three steps, and nothing here sends anything unless Krish's yes is given for that exact send:

    python3 piece_manifest.py draft SPEC.json --out "0 Publish/manifest.draft.json"
        The draft, before he approves: every field but approval_sha256. Its sha256 is what the board's Approve for
        publish binds, so his press approves exactly these words,
        files and alt text. Growth refuses a draft (no approval digest: manifest_unapproved).
    python3 piece_manifest.py seal --draft D --approval APPROVAL.json --out "0 Publish/manifest.json"
        After his press: APPROVAL.json is his picks/<day>-publish document as the board API returns it
        ({"id", "updated_by", "body"}). It must be his (updated_by Krish), approved, for this piece, and bound to this
        draft's sha256; approval_sha256 is the sha256 of its body's canonical JSON. Prints the manifest's sha256.
        A daily Note (piece_id note:<date>) also takes --note "0 Publish/daily-note.json", whose sha256 his press names,
        and reads the week's boards (--view, or the engine): nothing is sealed once he took the day or the source back.
    python3 piece_manifest.py dispatch --manifest M --url URL --run-id ID --slots SLOTS.json [--deliver --yes "..."]
        The go-live dispatch's client_payload: the slots Growth's drafts are (Growth's closed slot shape), each marked
        per_item_review true so every post is its own go-live (one decision per post), and piece_manifest {url, sha256}.
        Printed by default. --deliver sends the repository_dispatch to growth-makeyourmindup and needs --yes with
        Krish's words for this send (it is an external send).

    python3 piece_manifest.py offday SPEC.json --week 2026-11-09 --item off-tue-<option> --queue QUEUE.json
            --folder "<post folder>" [--ideas IDEAS.json] [--captions captions.json]
            [--subject good_news|practical_move] [--repurposes URL] [--file]
        The draft of an approved off-day post, and beside it captions.json (channel_captions.py's receipt) with what
        this step checked under "offday": the option, his approval of it, the draft's sha256 and every file's sha256.
        QUEUE.json is what `board_web.py read <Monday> queue` prints; --ideas is the week's ideas.json, the plan of the
        week the option came from when he moved it, or, for an option the growth repository offered, the growth-offdays
        file it offered it with. Each SPEC asset also says where its file is, inside the post folder ("file":
        "4 Social/meme.png"), and "repeat_gate" is always needed here. It asks Control Center for the voice check of the
        words and writes only on this computer. --file also sends the two records to the library through send.py and
        binds the post's folder to its record, after asking the library that it holds no sealed manifest.json. --subject
        is for a voiceover, or an explainer that gives the reader one thing to do (practical_move), whose option says none; --repurposes is for a carousel made from a past piece. Give
        either one again each time the post is filed.

SPEC.json (written by the session from the piece's record and its library folder):

    {"piece_id": "<uuid>", "qa": {"state": "passed", "checked_at": "2026-11-09T07:00:00Z"},
     "assets": [{"name": "short_video", "drive_id": "...", "sha256": "..."}, ...],   # in the order he uses them
     "channels": {"tiktok": {"words": "...", "alt_text": null, "assets": ["short_video"]}, ...},
     "look": "v5",                                  # only for a piece drawn in v5 whose pictures have no receipt here
     "carousel_receipt": "carousel-receipt.json",   # when it carries carousel_slide_<n>: scripts/carousel_make.py's
                                                    # passing receipt, or the draft is refused (not approvable)
     "repeat_gate": ["carousel/repeat-gate.json", "cut/repeat-gate.json"],
                                                    # scripts/repeat_gate.py's receipts, one per format checked: every
                                                    # asset's sha256 bound by a passing one (from 8 Dec 2026, by
                                                    # qa.checked_at), and a blocked one refuses whatever the date
     "cover_in_cut": ["short-with-cover.cover-in-cut.json"]}
                                                    # optional: scripts/covers/cover_in_cut.py's receipts, one for each
                                                    # posted cut with its cover built in. The draft then writes each
                                                    # channel's cover {asset, sha256, cover_offset_ms} from the receipt
                                                    # whose new cut is that channel's video, byte for byte, and refuses
                                                    # a receipt that matches no posted video or no cover image here

The repeat gate (Ruling, Krish, 2026-12-07): the repeat gate stops an asset only when a deterministic check fails for a
correction traced to his own words; everything else is flagged, never stopped. A flag passes the draft and is printed
with it, never written into Growth's closed shape.
"""
import argparse
import hashlib
import json
import re
import sys
import tempfile
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import asset_spec  # noqa: E402  config/asset-spec.json: the asset names the engine produces now

SCHEMA = 'content-engine-piece-manifest/1'
# Minor version 1.1: an optional per-channel title (the captions step). A manifest with no title stays /1.
SCHEMA_TITLED = 'content-engine-piece-manifest/1.1'
SCHEMAS = (SCHEMA, SCHEMA_TITLED)
TITLE_MAX = 100
SCHEMA_FILE = Path(__file__).resolve().parents[2] / 'config' / 'schema' / 'piece-manifest.schema.json'
# Growth's closed vocabularies (growth-makeyourmindup engine/run/release.py CHANNELS, engine/run/handoff.py, 38fada1).
CHANNELS = ('substack-notes', 'threads', 'x', 'instagram', 'facebook', 'tiktok', 'youtube', 'linkedin')
PIECE_ID = re.compile(r'^[A-Za-z0-9][A-Za-z0-9:._-]{0,119}$')
# A daily Note's piece_id: note:<its day> (config/daily-note.json piece_id).
NOTE_ID = re.compile(r'^note:(\d{4}-\d{2}-\d{2})$')
NAME = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]{0,99}$')
DRIVE_ID = re.compile(r'^[A-Za-z0-9_-]{10,100}$')
HEX64 = re.compile(r'^[0-9a-f]{64}$')
CHECKED_AT = re.compile(r'^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?(?:Z|[+-](?:[01]\d|2[0-3]):[0-5]\d)$')
RUN_ID = re.compile(r'^[A-Za-z0-9](?:[A-Za-z0-9:.-]{0,118}[A-Za-z0-9])?$')
SLOT_ID = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$')
BUFFER_ID = re.compile(r'^[a-f0-9]{24}$')
FORMAT = re.compile(r'^[a-z0-9][a-z0-9_-]{0,47}$')
PLACEMENT = re.compile(r'^[a-z][a-z0-9_]{0,31}$')
DUE_AT = re.compile(r'^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{3}|\.\d{6})?(?:Z|[+-]\d{2}:\d{2})$')
SLOT_KEYS = ('slot', 'channel', 'buffer_draft_id', 'payload_sha256', 'per_item_review', 'format', 'due_at', 'link_placement', 'publish_mode')
GO_LIVE = 'growth-go-live-manifest'
GROWTH_REPO = 'krishanraja/growth-makeyourmindup'
YES = re.compile(r'^Krish, (\d{4}-\d{2}-\d{2}): (\S.{3,})$', re.S)
# A viewer page is not the file's bytes: Growth downloads the manifest itself and hashes what it gets.
VIEWER = re.compile(r'^https://(?:drive|docs)\.google\.com/(?:file/d/[^/]+/(?:view|edit|preview)|open\b|document/)')
MAX_BYTES = 262144
# Every posted video carries its designed cover (Ruling, Krish, 2026-11-15).
VIDEO_ASSETS = ('short_video', 'long_video', 'feature_video', 'snackable_video')
COVER_ASSETS = ('vertical_cover', 'thumb_tall', 'thumb_wide', 'square_cover', 'face_cover_wide', 'face_cover_tall')
COVER_CHANNELS = ('instagram', 'facebook', 'tiktok', 'youtube', 'threads', 'x')
MAX_ASSETS = 40
DAYS = ('mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun')
OFFDAY_ITEM = re.compile(r'^off-(?P<day>mon|tue|wed|thu|fri|sat|sun)-(?P<option>[a-zA-Z0-9][a-zA-Z0-9_.:-]{0,59})$')
UUID = re.compile(r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$', re.I)
SUBJECTS = ('good_news', 'practical_move')
# What the growth repository can name a past piece by (_weekPackage.ts carouselId).
PAST_PIECE = re.compile(r'^https://[^\s/?#@]+/[!"$->@-~]+$')
OFFDAY_RECORDS = ('captions.json', 'manifest.draft.json')


class ManifestError(Exception):
    pass


def canonical(value):
    """The board API's canonical JSON (apps/control-plane/api/board/_contracts.ts canonical): keys sorted, no spaces."""
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False)


def sha256(data):
    return hashlib.sha256(data if isinstance(data, bytes) else data.encode('utf-8')).hexdigest()


def encode(manifest):
    """The file's bytes: stable, so the same manifest always has the same sha256."""
    return (json.dumps(manifest, indent=1, ensure_ascii=False, sort_keys=False) + '\n').encode('utf-8')


def checked_time(value):
    if not isinstance(value, str) or not CHECKED_AT.fullmatch(value):
        return False
    try:
        datetime.fromisoformat(value.replace('Z', '+00:00'))
        return True
    except ValueError:
        return False


def readable(value):
    # Match JS trim on a BOM as well as Python's additional blank characters.
    return isinstance(value, str) and bool(value.replace('\ufeff', '').strip())


def problems(value, draft=False):
    """Why this is not Growth's closed shape (or the draft's: everything but approval_sha256), [] when it is. Mirrors
    growth-makeyourmindup engine/run/piece_manifest.py validate()."""
    out = []
    keys = {'schema', 'piece_id', 'qa', 'assets', 'channels'} | (set() if draft else {'approval_sha256'})
    if not isinstance(value, dict) or set(value) != keys:
        return [f'the keys are exactly {sorted(keys)}']
    try:
        encode(value)
    except (UnicodeError, RecursionError):
        return ['the manifest must be valid UTF-8']
    if value['schema'] not in SCHEMAS:
        out.append(f'schema is {SCHEMA} (or {SCHEMA_TITLED} when a channel carries a title)')
    if not isinstance(value['piece_id'], str) or not PIECE_ID.fullmatch(value['piece_id']):
        out.append('piece_id is the piece\'s id')
    if not draft and not (isinstance(value['approval_sha256'], str) and HEX64.fullmatch(value['approval_sha256'])):
        out.append('approval_sha256 is the sha256 of his approval')
    qa = value['qa']
    if not isinstance(qa, dict) or set(qa) != {'state', 'checked_at'} or qa.get('state') not in ('passed', 'held', 'failed') \
            or not checked_time(qa.get('checked_at')):
        out.append('qa is {state: passed|held|failed, checked_at: a time with its zone}')
    assets = value['assets']
    names, orders = set(), set()
    if not isinstance(assets, list) or len(assets) > MAX_ASSETS:
        out.append(f'assets is a list of at most {MAX_ASSETS}')
        assets = []
    for a in assets:
        if not isinstance(a, dict) or set(a) != {'name', 'drive_id', 'sha256', 'order'} \
                or not (isinstance(a['name'], str) and NAME.fullmatch(a['name'])) \
                or not (isinstance(a['drive_id'], str) and DRIVE_ID.fullmatch(a['drive_id'])) \
                or not (isinstance(a['sha256'], str) and HEX64.fullmatch(a['sha256'])) \
                or isinstance(a['order'], bool) or not isinstance(a['order'], int) or not 1 <= a['order'] <= 2**53 - 1:
            out.append(f'asset {a!r:.80}: name (letters, digits, . _ -), drive_id, sha256 and order from 1')
            continue
        if asset_spec.asset_kind(a['name']) is None:
            out.append(f'asset {a["name"]}: not an asset the engine produces now (config/asset-spec.json: '
                       f'{", ".join(asset_spec.known_names())})')
        if a['name'] in names or a['order'] in orders:
            out.append(f'asset {a["name"]}: a name or order used twice')
        names.add(a['name'])
        orders.add(a['order'])
    channels = value['channels']
    if not isinstance(channels, dict) or not channels:
        out.append('channels has at least one channel')
        channels = {}
    for ch, e in channels.items():
        if ch not in CHANNELS:
            out.append(f'{ch}: not one of Growth\'s channels ({", ".join(CHANNELS)})')
            continue
        if not isinstance(e, dict) or not {'words', 'alt_text', 'assets'} <= set(e) <= {'words', 'alt_text', 'assets', 'cover', 'title'} \
                or not readable(e['words']) \
                or not isinstance(e['assets'], list) or any(not isinstance(n, str) or n not in names for n in e['assets']) or len(set(e['assets'])) != len(e['assets']):
            out.append(f'{ch}: words, alt_text and assets (names from assets, each once)')
            continue
        alt = e['alt_text']
        if alt is not None and not (isinstance(alt, list) and len(alt) == len(e['assets']) and all(isinstance(t, str) for t in alt)):
            out.append(f'{ch}: alt_text is null or one text per asset, in order')
        if 'title' in e:
            if value['schema'] != SCHEMA_TITLED:
                out.append(f'{ch}: a title needs schema {SCHEMA_TITLED}')
            elif not (readable(e['title']) and len(e['title']) <= TITLE_MAX):
                out.append(f'{ch}: title is the post title, at most {TITLE_MAX} characters')
        out.extend(cover_problems(ch, e, {a['name']: a for a in assets if isinstance(a, dict) and isinstance(a.get('name'), str)}))
    return out


def cover_problems(ch, entry, by_name):
    """Every posted video carries its designed cover (Ruling, Krish, 2026-11-15): [] when it does or posts no video."""
    posts_video = any(asset_spec.asset_kind(n) in VIDEO_ASSETS for n in entry.get('assets') or [])
    cover = entry.get('cover')
    if 'cover' not in entry:
        if posts_video and ch in COVER_CHANNELS:
            return [f'{ch}: a posted video carries its designed cover ("cover": {{"asset", "sha256", "cover_offset_ms"}}); '
                    'never an auto-picked frame (Ruling, Krish, 2026-11-15)']
        return []
    if not isinstance(cover, dict) or set(cover) != {'asset', 'sha256', 'cover_offset_ms'}:
        return [f'{ch}: cover is {{asset, sha256, cover_offset_ms}}. Omit the field for a post without a cover.']
    out = []
    held = by_name.get(cover['asset']) if isinstance(cover['asset'], str) else None
    if held is None or asset_spec.asset_kind(cover['asset']) not in COVER_ASSETS:
        out.append(f'{ch}: the cover is one of this manifest\'s cover images ({", ".join(COVER_ASSETS)})')
    elif cover['sha256'] != held.get('sha256'):
        out.append(f'{ch}: the cover\'s sha256 is not its asset\'s')
    offset = cover['cover_offset_ms']
    if offset is not None and (isinstance(offset, bool) or not isinstance(offset, int) or not 0 <= offset <= 2**53 - 1):
        out.append(f'{ch}: cover_offset_ms is the time of the built-in cover frame in ms, or null')
    return out


COVER_IN_CUT = 'content-engine-cover-in-cut/2'


def cover_receipt(given, base=Path('.')):
    """One scripts/covers/cover_in_cut.py receipt, read and checked: (new cut's sha256, cover's sha256, offset in ms)."""
    if isinstance(given, str):
        try:
            given = json.loads((Path(base) / given).read_text(encoding='utf-8'))
        except (OSError, ValueError):
            raise ManifestError('a cover_in_cut receipt cannot be read: give the .cover-in-cut.json file that '
                                'scripts/covers/cover_in_cut.py wrote beside the new cut')
    part = lambda name: given[name] if isinstance(given, dict) and isinstance(given.get(name), dict) else {}
    cut, cover, offset = part('out').get('sha256'), part('cover').get('sha256'), given.get('cover_offset_ms') if isinstance(given, dict) else None
    if not isinstance(given, dict) or given.get('schema') != COVER_IN_CUT or part('check').get('frame_matches_cover') is not True \
            or not all(isinstance(v, str) and HEX64.fullmatch(v) for v in (cut, cover)) \
            or isinstance(offset, bool) or not isinstance(offset, int) or offset < 0:
        raise ManifestError(f'a cover_in_cut receipt is not a passing {COVER_IN_CUT}: make the cut again with '
                            'scripts/covers/cover_in_cut.py')
    return cut, cover, offset


def covers_from_receipts(spec, base=Path('.')):
    """{channel: cover} from SPEC's cover_in_cut receipts. A receipt counts only for the exact cut it was written for: its
    new cut's sha256 is the posted video's, and its cover's sha256 is one of this manifest's cover images. Anything else
    is refused, and so is a cover typed on the channel that says something different."""
    given = spec.get('cover_in_cut')
    if given is None:
        return {}
    given = given if isinstance(given, list) else [given]
    receipts = {}
    for g in given:
        cut, cover, offset = cover_receipt(g, base)
        if receipts.setdefault(cut, (cover, offset)) != (cover, offset):
            raise ManifestError('two cover_in_cut receipts for one cut disagree')
    by_name = {a.get('name'): a.get('sha256') for a in spec['assets']}
    out, used = {}, set()
    for ch, e in spec['channels'].items():
        if ch not in COVER_CHANNELS or not isinstance(e, dict):
            continue
        cuts = [by_name.get(n) for n in e.get('assets') or [] if isinstance(n, str) and asset_spec.asset_kind(n) in VIDEO_ASSETS]
        found = [c for c in cuts if c in receipts]
        if not found:
            continue
        if len(cuts) > 1:
            raise ManifestError(f'{ch}: it posts {len(cuts)} videos and has one cover time, which cannot be right for both. '
                                'List one video on this channel')
        cover, offset = receipts[found[0]]
        names = [n for n, sha in by_name.items() if sha == cover and asset_spec.asset_kind(str(n)) in COVER_ASSETS]
        if not names:
            raise ManifestError(f'{ch}: the cover built into the cut is not one of this manifest\'s cover images '
                                f'({", ".join(COVER_ASSETS)}): list the same file the receipt names')
        typed = e.get('cover')
        name = typed['asset'] if isinstance(typed, dict) and typed.get('asset') in names else names[0]
        made = {'asset': name, 'sha256': cover, 'cover_offset_ms': offset}
        if typed is not None and (not isinstance(typed, dict) or {**typed, 'cover_offset_ms': offset if typed.get('cover_offset_ms') is None else typed['cover_offset_ms']} != made):
            raise ManifestError(f'{ch}: the cover typed here is not the one its cover_in_cut receipt records')
        out[ch] = made
        used.add(found[0])
    if set(receipts) - used:
        raise ManifestError('a cover_in_cut receipt is for another cut: its new cut\'s sha256 is not a video any channel posts here')
    return out


CAROUSEL_SLIDE = 'carousel_slide'


def carousel_problems(spec, base=Path('.')):
    """A carousel is approvable only with its passing receipt (Krish, 2026-11-26: "Tell the Content-engine story
    intelligence for makeyourmindup v5 session that it is to enforce carousel formatting"): SPEC's carousel_receipt (the
    carousel-receipt.json scripts/carousel_make.py writes, or its path) passed, 4 to 7 slides (config/carousel-format.json),
    its slides' sha256s those of SPEC's carousel_slide_<n> assets in order. [] when SPEC carries no carousel."""
    slides = [a for a in spec.get('assets') or [] if isinstance(a, dict)
              and asset_spec.asset_kind(str(a.get('name'))) == CAROUSEL_SLIDE]
    if not slides:
        return []
    slides.sort(key=lambda a: int(asset_spec.NUMBERED.match(a['name']).group('n')))
    rec = spec.get('carousel_receipt')
    home = Path(base) / rec if isinstance(rec, str) else None
    if home:
        try:
            rec = json.loads(home.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            rec = None
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    import carousel_format
    if not isinstance(rec, dict) or rec.get('schema') != 'carousel-receipt/1':
        # The real cause first: while the v5 Library is not on this checkout, carousel_make.py (the only receipt writer)
        # refuses, so no carousel made there can carry a receipt.
        absent = carousel_format.absent_refusal()
        if absent:
            return [f'the carousel carries no receipt because {absent}']
        return ['the carousel carries no receipt ("carousel_receipt": the carousel-receipt.json python3 scripts/carousel_make.py '
                'writes): a carousel that has not passed the format is not approvable']
    out = []
    if rec.get('passed') is not True:
        out.append('the carousel failed the format (' + '; '.join(map(str, (rec.get('problems') or [])[:3]))
                   + '): a carousel that fails is not approvable')
    if rec.get('made_by') != 'carousel_make' or not rec.get('deck_sha256') or not rec.get('set'):
        out.append('the carousel receipt was not written by python3 scripts/carousel_make.py (it names no deck, no set or '
                   'another maker): slides checked only for their count and layout are not approvable')
    shas = [s.get('sha256') for s in rec.get('slides') or [] if isinstance(s, dict)]
    if not rec.get('first_slide_sha256') or not shas or rec['first_slide_sha256'] != shas[0]:
        out.append('the carousel receipt does not bind its first slide to the one make_covers.py recorded in covers.json')
    span = carousel_format.rules()['slides']
    if not span['min'] <= len(slides) <= span['max']:
        out.append(f'{len(slides)} carousel slides: a carousel is {span["min"]} to {span["max"]}')
    if shas != [a.get('sha256') for a in slides]:
        out.append('the carousel receipt is not for these slides: its sha256s are not the carousel_slide assets\', in order')
    if carousel_format.look_of(carousel_format.rules(), rec.get('set'))[1] == 'news-bill':
        # Its figures, quotes and pictures are compared with their sources by a named reader, one card at a time.
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'covers'))
        if home is None:
            out.append('the carousel receipt is given as an object, so nobody can read who compared its cards with their sources: give '
                       '"carousel_receipt" as the path of carousel-receipt.json, which keeps bill-answers.json beside it')
    return out


def reader_problems(spec, base=Path('.')):
    """Why SPEC's assets may not be handed to Growth yet: any one drawn in the News Bill look, a cover, a thumbnail, a slide, a cut
    or a figure, needs a named reader's answer to each of its cards (scripts/covers/bill_cards.py). An asset here is only a
    sha256, so it is looked up in the receipts of the folders SPEC names ("receipts": ["covers", ...] and its carousel receipt),
    beside SPEC, and wherever it was drawn on this machine. A picture with no receipt is refused where it can be told to be one of this
    look: its file is in one of those folders, with the look's mark inside it. A sha256 that no receipt knows is refused, because
    the News Bill is the look a new piece is drawn in: name the folder it was made in, or say "look": "v5" in SPEC when the piece is
    a v5 one. A SPEC whose final checks ran before 28 December 2026 is v5, as every piece of then is (config/look.json, before). One
    piece is in one look, so a v5 piece with a News Bill picture in it is refused, and so is a News Bill piece with a v5 one. The one
    exception is a cover with his face: v5 beside the News Bill, by its own receipt, on a channel the cover plan names (his_face.py)."""
    scripts = Path(__file__).resolve().parents[1]
    sys.path[:0] = [str(scripts), str(scripts / 'covers')]
    import bill_cards
    import his_face
    import look
    base, named = Path(base), spec.get('receipts') or []
    named = [named] if isinstance(named, str) else [one for one in named if isinstance(one, str)]
    carousel = spec.get('carousel_receipt')
    homes = [base / one if (base / one).is_dir() else (base / one).parent for one in [*named, *([carousel] if isinstance(carousel, str) else [])]]
    homes += [base, *(path.parent for name in (*bill_cards.RECEIPTS, f'*{bill_cards.BESIDE}') for path in sorted(base.glob(f'*/{name}')))]
    shas = {a.get('sha256'): str(a.get('name')) for a in spec.get('assets') or [] if isinstance(a, dict) and a.get('sha256')}
    held = bill_cards.refusal([], shas=shas, homes=homes)
    out = [held] if held else []
    lost = {}
    for file in sorted({path for home in dict.fromkeys(homes) if home.is_dir() for path in home.iterdir()
                        if path.suffix.lower() in (*bill_cards.PICTURES, *bill_cards.VIDEOS) and path.is_file() and bill_cards.stated(path) is not None}):
        digest = hashlib.sha256(file.read_bytes()).hexdigest()
        if digest in shas:
            lost[digest] = file
    known = {sha for home in dict.fromkeys(homes) for sha in bill_cards.drawn_in(home)}
    out += [f'{shas[sha]}: {file.name} was drawn in the News Bill, and its receipt is not beside it: name the folder it was made in under "receipts"' for sha, file in lost.items() if sha not in known and bill_cards.drawn_at(sha) is None]
    faces = {sha: face for home in dict.fromkeys(homes) for sha, face in his_face.recorded(home).items() if sha in shas}
    try:
        built_in = covers_from_receipts(spec, base) if isinstance(spec.get('channels'), dict) else {}
    except ManifestError:
        built_in = {}   # draft says why
    out += his_face.misplaced({str(a.get('name')): a['sha256'] for a in spec.get('assets') or [] if isinstance(a, dict) and a.get('sha256')},
                              {ch: {**e, 'cover': built_in[ch]} if ch in built_in else e for ch, e in (spec.get('channels') or {}).items()}, faces, spec.get('piece_id'))
    if look.config()['default'] == bill_cards.LOOK:
        try:
            declared = look.canonical(spec['look']) if 'look' in spec else None
        except look.LookError as error:
            return [*out, f'SPEC: {error}']
        stills = {sha: name for sha, name in shas.items() if asset_spec.asset_kind(name) not in VIDEO_ASSETS}
        bill = {sha for sha in stills if sha in known or sha in lost or bill_cards.drawn_at(sha) is not None}
        plain = {sha for home in dict.fromkeys(homes) for sha in his_face.drawn_in_v5(home)} & set(stills) - set(faces)
        v5 = declared == 'v5'
        if declared == bill_cards.LOOK and plain:
            names = ', '.join(sorted(stills[s] for s in plain))
            out.append(f'one piece is in one look. SPEC says news-bill but the v5 receipt lists {names}. '
                       'Redraw those assets in the News Bill or choose v5 for the whole piece.')
        elif bill and (v5 or plain):
            out.append(f'one piece is in one look, and {", ".join(stills[s] for s in sorted(bill, key=stills.get))} was drawn in the News Bill while '
                       + (f'{", ".join(stills[s] for s in sorted(plain, key=stills.get))} was drawn in v5' if plain else 'SPEC says the piece is v5')
                       + '. Draw the whole piece in one: python3 scripts/look.py --piece <piece> --look <look>')
        checked = str((spec.get('qa') or {}).get('checked_at') or '')
        v5 = v5 or declared is None and not bill and bool(checked) and checked < look.config()['before']['day']
        out += [f'{name}: no receipt of the look it is drawn in was found: name the folder it was made in under "receipts", or, when the whole '
                'piece is v5, say "look": "v5" in SPEC' for sha, name in stills.items() if not v5 and sha not in bill and sha not in plain and sha not in faces]
    return out


def repeat_problems(spec, base=Path('.'), always=False):
    """(problems, flags) from SPEC's repeat gate receipts (scripts/repeat_gate.py): a blocked receipt always refuses; from
    the gate's start date (qa.checked_at), or `always`, every asset's sha256 must be bound by a passing receipt; flags
    pass."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    import repeat_gate
    given = spec.get('repeat_gate')
    given = given if isinstance(given, list) else ([given] if given else [])
    receipts = [repeat_gate.read_receipt(Path(base) / g if isinstance(g, str) else g) for g in given]
    need = always or repeat_gate.binds(str((spec.get('qa') or {}).get('checked_at') or '') or None)
    shas = [a.get('sha256') for a in spec.get('assets') or [] if isinstance(a, dict) and a.get('sha256')]
    problems, flags, bound = [], [], set()
    for r in receipts:
        found, flagged = repeat_gate.handoff_problems(r, [], need=need)
        problems += found
        flags += flagged
        if isinstance(r, dict) and r.get('passed') is True:
            bound |= {a.get('sha256') for a in r.get('assets') or []}
    if need:
        if not receipts:
            problems.append(repeat_gate.handoff_problems(None, [])[0][0])
        elif [s for s in shas if s not in bound]:
            problems.append(f'{len([s for s in shas if s not in bound])} asset(s) carry no passing repeat gate receipt for '
                            'their bytes: run python3 scripts/repeat_gate.py on them')
    return problems, flags


def draft(spec, base=Path('.')):
    """The draft manifest from SPEC: the closed shape without approval_sha256. Each asset's order is its place in SPEC.
    A SPEC with a carousel whose receipt did not pass is refused: it is not approvable (carousel_problems). So is one the
    repeat gate stopped, or, from its start date, one with an asset no passing repeat gate receipt binds."""
    if not isinstance(spec, dict):
        raise ManifestError('SPEC is {"piece_id", "qa", "assets": [...], "channels": {...}}')
    if not isinstance(spec.get('assets'), list) or not all(isinstance(a, dict) for a in spec['assets']):
        raise ManifestError('Every listed asset needs a name, Drive id and sha256.')
    if not isinstance(spec.get('channels'), dict):
        raise ManifestError('Choose at least one channel for this draft.')
    held = carousel_problems(spec, base)
    if held:
        raise ManifestError('the carousel is not approvable:\n  ' + '\n  '.join(held))
    unread = reader_problems(spec, base)
    if unread:
        raise ManifestError('\n  '.join(unread))
    stopped, _ = repeat_problems(spec, base)
    if stopped:
        raise ManifestError('the repeat gate holds it:\n  ' + '\n  '.join(stopped))
    assets = [{'name': a.get('name'), 'drive_id': a.get('drive_id'), 'sha256': a.get('sha256'), 'order': n}
              for n, a in enumerate(spec.get('assets') or [], 1) if isinstance(a, dict)]
    built_in = covers_from_receipts(spec, base)
    channels = {ch: {**e, 'cover': built_in[ch]} if ch in built_in else e for ch, e in spec['channels'].items()}
    titled = any(isinstance(e, dict) and 'title' in e for e in channels.values()) if isinstance(channels, dict) else False
    out = {'schema': SCHEMA_TITLED if titled else SCHEMA, 'piece_id': spec.get('piece_id'), 'qa': spec.get('qa'), 'assets': assets,
           'channels': {ch: {'words': e.get('words'), 'alt_text': e.get('alt_text'), 'assets': e.get('assets') or [],
                             **({'cover': e['cover']} if 'cover' in e else {}), **({'title': e['title']} if 'title' in e else {})}
                        if isinstance(e, dict) else e for ch, e in channels.items()}}
    bad = problems(out, draft=True)
    if bad:
        raise ManifestError('the manifest is not Growth\'s shape:\n  ' + '\n  '.join(bad))
    return out


def seal(draft_bytes, approval, note_bytes=None, views=None):
    """The manifest Growth reads: the draft plus approval_sha256, only when his approval binds this draft. A daily Note also
    needs its own record's exact bytes, which his press names, and the week's boards, to see that nothing was taken back."""
    if len(draft_bytes) > MAX_BYTES:
        raise ManifestError('The draft is too large to review on the board.')
    try:
        d = json.loads(draft_bytes.decode('utf-8'))
    except (UnicodeDecodeError, ValueError):
        raise ManifestError('the draft is not JSON')
    bad = problems(d, draft=True)
    if bad:
        raise ManifestError('the draft is not Growth\'s shape:\n  ' + '\n  '.join(bad))
    body = approval.get('body') if isinstance(approval, dict) and isinstance(approval.get('body'), dict) else {}
    # Day-wide yes records remain history. Only the exact publish press binds
    # the files and words (docs/PUBLISH_BOARDS.md, 12 November ruling).
    if not isinstance(approval, dict) or approval.get('updated_by') != 'Krish':
        raise ManifestError('the approval is not his: only a picks/<day>-publish document Krish wrote counts')
    note = NOTE_ID.fullmatch(d['piece_id'])
    if note:
        # A daily Note is no piece, so it has its own press (scripts/post-pack/daily_note.py; config/daily-note.json).
        # A bad date gives no day, and is refused here with the rest.
        try:
            day = ('mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun')[datetime.fromisoformat(note.group(1)).weekday()]
        except ValueError:
            day = None
        if day is None or body.get('day') != day or approval.get('id') != f'{day}-note' or body.get('kind') != 'approve_note' \
                or body.get('note_date') != note.group(1) or not HEX64.fullmatch(str(body.get('note_sha256'))):
            raise ManifestError('the approval is his Approve this Note press for that day, picks/<day>-note')
        if note_bytes is None or views is None:
            raise ManifestError('a Note is sealed with its own record (0 Publish/daily-note.json) and the week\'s boards: give --note, and --view or the engine key')
        if body['note_sha256'] != sha256(note_bytes):
            raise ManifestError('his approval names another record of this Note: file the one he approved, or have him approve this one')
    elif body.get('day') not in ('mon', 'tue', 'wed', 'thu', 'fri', 'sat') or approval.get('id') != f"{body['day']}-publish" or body.get('kind') != 'approve_publish':
        raise ManifestError('the approval is his Approve for publish press, picks/<day>-publish')
    if body.get('approved') is not True:
        raise ManifestError('he has not approved it (or took his approval back)')
    if body.get('piece_id') != d['piece_id']:
        raise ManifestError(f'the approval is for {body.get("piece_id")}, not {d["piece_id"]}')
    if body.get('manifest_sha256') != sha256(draft_bytes):
        raise ManifestError('his approval is bound to another manifest: rebuild the board with this draft and have him approve it')
    stamp = datetime.fromisoformat(body['at'].replace('Z', '+00:00')) if checked_time(body.get('at')) else None
    if not stamp or not datetime.fromisoformat(d['qa']['checked_at'].replace('Z', '+00:00')) <= stamp <= datetime.now(timezone.utc):
        raise ManifestError('The press needs its recorded time after the draft check.')
    if d['qa']['state'] != 'passed':
        raise ManifestError(f'QA is {d["qa"]["state"]}: Growth holds every slot until QA has passed')
    if note:
        import daily_note
        try:
            record = json.loads(note_bytes.decode('utf-8'))
            if record.get('piece_id') != d['piece_id'] or record.get('manifest_sha256') != sha256(draft_bytes):
                raise ManifestError('the Note\'s record is for another draft')
            back = daily_note.seal_problems(record, body['at'], views)
        except daily_note.Refused as error:
            raise ManifestError('; '.join(error.reasons))
        except daily_note.NoNote as error:
            raise ManifestError(str(error))
        except (UnicodeDecodeError, ValueError, AttributeError):
            raise ManifestError('the Note\'s record is not one daily_note.py made')
        if back:
            raise ManifestError('; '.join(back))
    return {**{k: d[k] for k in ('schema', 'piece_id')}, 'approval_sha256': sha256(canonical(body)),
            **{k: d[k] for k in ('qa', 'assets', 'channels')}}


def dispatch_payload(manifest_bytes, url, run_id, slots, express=None):
    """The growth-go-live-manifest client_payload: every slot per_item_review true, and piece_manifest {url, sha256}."""
    try:
        m = json.loads(manifest_bytes.decode('utf-8'))
    except (UnicodeDecodeError, ValueError):
        raise ManifestError('the manifest is not JSON')
    bad = problems(m)
    if bad:
        raise ManifestError('the manifest is not Growth\'s shape (seal it first):\n  ' + '\n  '.join(bad))
    if m['qa']['state'] != 'passed':
        raise ManifestError('QA must pass before preparing a handoff')
    if len(manifest_bytes) > MAX_BYTES:
        raise ManifestError(f'the manifest is over {MAX_BYTES} bytes')
    if not isinstance(url, str) or not url.startswith('https://') or VIEWER.match(url):
        raise ManifestError('the url is a direct https download of the file itself, never a Drive viewer page')
    if not isinstance(run_id, str) or not RUN_ID.match(run_id) or not run_id.startswith('makeyourmindup:'):
        raise ManifestError('run_id is makeyourmindup:<run>')
    if not isinstance(slots, list) or not 1 <= len(slots) <= 60:
        raise ManifestError('give 1 to 60 slots')
    out, seen = [], set()
    for s in slots:
        if not isinstance(s, dict) or set(s) - set(SLOT_KEYS) - {'per_item_review'} or set(SLOT_KEYS) - {'per_item_review'} - set(s):
            raise ManifestError(f'a slot is exactly {", ".join(SLOT_KEYS)} ({s!r:.80})')
        if not SLOT_ID.match(str(s['slot'])) or s['slot'] in seen:
            raise ManifestError(f'slot {s["slot"]!r}: an id, each once')
        seen.add(s['slot'])
        if s['channel'] not in m['channels']:
            raise ManifestError(f'slot {s["slot"]}: {s["channel"]} has no post in the manifest, so Growth would hold it')
        if not BUFFER_ID.match(str(s['buffer_draft_id'])) or not HEX64.fullmatch(str(s['payload_sha256'])) or not FORMAT.match(str(s['format'])):
            raise ManifestError(f'slot {s["slot"]}: buffer_draft_id, payload_sha256 and format as Growth takes them')
        if s['due_at'] is not None and not DUE_AT.match(str(s['due_at'])):
            raise ManifestError(f'slot {s["slot"]}: due_at is a time with its zone, or null')
        if s['link_placement'] is not None and not PLACEMENT.match(str(s['link_placement'])):
            raise ManifestError(f'slot {s["slot"]}: link_placement')
        if s['publish_mode'] not in ('engine', 'krish_click') or (s['channel'] == 'linkedin' and s['publish_mode'] != 'krish_click'):
            raise ManifestError(f'slot {s["slot"]}: publish_mode is engine or krish_click, and LinkedIn is always krish_click')
        # One decision per post: every slot is its own go-live.
        out.append({k: (True if k == 'per_item_review' else s[k]) for k in SLOT_KEYS})
    payload = {'run_id': run_id, 'slots': out, 'piece_manifest': {'url': url, 'sha256': sha256(manifest_bytes)}}
    if express is not None:
        payload['express'] = bool(express)
    return payload


def deliver(payload, yes, call=None):
    """Send the repository_dispatch to Growth: an external send, only with Krish's words for it."""
    if not YES.match(str(yes or '').strip()):
        raise ManifestError('--deliver needs --yes "Krish, YYYY-MM-DD: <his words saying yes to this send>"')
    body = json.dumps({'event_type': GO_LIVE, 'client_payload': payload}).encode('utf-8')
    if call:
        return call(body)
    req = urllib.request.Request(f'https://api.github.com/repos/{GROWTH_REPO}/dispatches', data=body, method='POST',
                                 headers={'Accept': 'application/vnd.github+json', 'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.status


def write_manifest(path, data):
    """Readers see the old file or a complete replacement, even on a short write."""
    dest = Path(path)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        staged = Path(tmp) / 'manifest.json'
        staged.write_bytes(data)
        if staged.read_bytes() != data:
            raise ManifestError('The staged manifest is incomplete. The previous file is unchanged.')
        staged.replace(dest)


def _growth_options(ideas):
    """The options the growth repository offered, from the file it offered them with, each as the board keeps it
    (apps/control-plane/api/board/_offdayItems.ts growthItems)."""
    if ideas['schema'] == 'growth-offdays/2':
        return [o for o in ideas.get('options') or [] if isinstance(o, dict)]
    days = ideas['days'].values() if isinstance(ideas.get('days'), dict) else []
    out = []
    for g in (g for rows in days if isinstance(rows, list) for g in rows if isinstance(g, dict)):
        url, lane = g.get('source_url'), g.get('lane')
        out.append({**{k: g[k] for k in ('hook', 'pitch', 'cards', 'direction', 'slides', 'video') if g.get(k) is not None},
                    'id': g.get('concept_id'), 'format': ', '.join(map(str, g.get('formats') or [])) or lane or '', 'copy': g.get('draft') or '', 'lane': lane,
                    'source': {'label': 'Source', 'url': url} if isinstance(url, str) and url.startswith('https://') else f'Growth: {lane}'})
    return out


def _option(ideas, day, option_id):
    """(the option as the board reads it, the option as the plan holds it). He may have moved it, so its own day is
    looked at first and then the others."""
    import offday_pending
    import week_plan
    if ideas.get('schema') in ('growth-offdays/1', 'growth-offdays/2'):
        raw = next((o for o in _growth_options(ideas) if str(o.get('id')) == option_id), None)
        if raw is None:
            raise ManifestError(f'the growth repository\'s file holds no option {option_id}')
        try:
            # Read alone, on a day that may hold one option: the board takes each of these however few a day has.
            shown = {k: raw[k] for k in ('id', 'source', 'copy', 'hook', 'pitch', 'cards', 'direction') if raw.get(k)}
            rows = week_plan.read_offdays({'mon': [{**shown, 'format': raw.get('format') or 'Post'}]}, 'the growth repository\'s file')
            return rows['mon'][0], raw
        except week_plan.BoardError as error:
            raise ManifestError(f'the option cannot be read: {error}')
    try:
        shown = offday_pending.offdays_of(ideas)
    except week_plan.BoardError as error:
        raise ManifestError(f'the week\'s ideas cannot be read: {error}')
    for d in [day, *(d for d in shown if d != day)]:
        for row in shown.get(d) or []:
            if row['id'] == option_id:
                plan = ideas.get('offdays') if isinstance(ideas.get('offdays'), dict) else {}
                raw = next((o for o in plan.get(d) or [] if isinstance(o, dict) and str(o.get('id')) == option_id), {})
                return row, raw
    raise ManifestError(f'the ideas file holds no option {option_id}. Give --ideas the plan of the week it came from')


def offday_record_id(week, item, raw):
    """The engine record of an off-day post (apps/control-plane/api/board/_offdayPiece.ts offdayPieceId)."""
    if UUID.fullmatch(str(raw.get('piece_id') or '')):
        return raw['piece_id'].lower()
    h = sha256(f'offday-piece:{week}:{item}')
    return f'{h[:8]}-{h[8:12]}-4{h[13:16]}-{"89ab"[int(h[16], 16) & 3]}{h[17:20]}-{h[20:32]}'


def offday_approval(queue, week, item, option):
    """His standing Approve on the option as it reads now: the idea, and its visual direction when it has one."""
    rows = [d for d in (queue.get('documents') if isinstance(queue, dict) else None) or [] if isinstance(d, dict) and d.get('id') == item]
    body = rows[0].get('body') if len(rows) == 1 and rows[0].get('updated_by') == 'Krish' else None
    if not isinstance(body, dict) or body.get('use') != 'offday' or body.get('week') != week or str(body.get('option_id')) != option['id']:
        raise ManifestError(f'there is no answer from Krish on {item} in that queue')
    for side, what in (('idea', 'idea'), ('direction', 'visual direction')):
        # week_plan.py hashes an empty direction too; an option without one has nothing there for him to approve.
        now, press = option.get(f'{side}_sha256') if side == 'idea' or option.get('direction') else None, body.get(side)
        if side == 'direction' and not now and not press:
            continue
        if not isinstance(press, dict) or press.get('verdict') != 'approve':
            raise ManifestError(f'Krish has not approved the {what} of {item}')
        if press.get('sha256') != now:
            raise ManifestError(f'the {what} of {item} has changed since Krish approved it, so he has to be asked again')
    return body['idea']


def offday_caption_problems(receipt, spec, item):
    """Why channel_captions.py's receipt does not cover SPEC's words: every check, the claim, the subscribe line."""
    import channel_captions as cc
    cfg = cc.config()
    if not isinstance(receipt, dict) or receipt.get('schema') != cfg['schema']:
        return ['the words have no receipt: run channel_captions.py record first']
    out = []
    # FACTS names the post by its place on the board (off-tue-lamp) or by its item, which keeps its name when he moves it.
    named, option_id = str(receipt.get('item')), OFFDAY_ITEM.fullmatch(item)['option']
    if receipt.get('piece_id') != spec['piece_id'] or (named != item and not re.fullmatch(rf'(engine|growth):\d{{4}}-\d{{2}}-\d{{2}}:{re.escape(option_id)}', named)):
        out.append(f'the captions receipt is for another post: its FACTS need piece_id {spec["piece_id"]} and item {item}')
    missing = [c for c in cc.CHECKS if c not in (receipt.get('checks') or [])]
    if missing:
        out.append(f'the captions receipt does not say these checks passed: {", ".join(missing)}')
    claim = receipt.get('claim')
    if not readable(claim):
        out.append('the captions receipt names no claim: record the words again')
    written = receipt.get('channels') if isinstance(receipt.get('channels'), dict) else {}
    if set(written) != set(spec['channels']):
        out.append('the captions receipt covers other channels than SPEC')
    for ch, e in spec['channels'].items():
        got, words = written.get(ch), e.get('words') if isinstance(e, dict) else None
        if not isinstance(got, dict) or not isinstance(words, str):
            continue
        if got.get('words_sha256') != sha256(words) or got.get('title_sha256') != (sha256(e['title']) if isinstance(e.get('title'), str) else None):
            out.append(f'{ch}: the words are not the ones the captions step checked')
        if not isinstance(got.get('review'), dict) or got['review'].get('would_send') is not True:
            out.append(f'{ch}: the captions receipt holds no passing blind review')
        if readable(claim) and not cc.carries(claim, words):
            out.append(f'{ch}: the words do not carry the claim')
        try:
            if ch in cfg['channels'] and cc.final_words(ch, words, named, cfg) != words:
                out.append(f'{ch}: the words are missing their subscribe line')
        except (cc.Refused, ValueError) as error:
            out.append(f'{ch}: {error}')
    return out


def offday_file_problems(spec, folder):
    """Why an asset's file is not the one SPEC names: it is missing, outside the post folder, or its bytes moved. A video
    also needs the receipts send.py asks for before it files one."""
    scripts = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(scripts / 'covers'))
    import bill_cards
    held = bill_cards.refusal([(a.get('name'), folder / a['file']) for a in spec['assets'] if isinstance(a.get('file'), str)], root=folder)
    out = [held] if held else []
    for a in spec['assets']:
        name, given = a.get('name'), a.get('file')
        path = (folder / given).resolve() if isinstance(given, str) and given else None
        if path is None or not path.is_relative_to(folder) or not path.is_file():
            out.append(f'{name}: "file" is its place inside the post folder, and there is no file there')
        elif sha256(path.read_bytes()) != a.get('sha256'):
            out.append(f'{name}: the file has changed since SPEC was written, so its checks no longer cover it')
        elif asset_spec.asset_kind(str(name)) in VIDEO_ASSETS:
            out += [f'{name}: {why}' for why in _video_problems(path, f'3 Posts/{folder.name}/{path.relative_to(folder).as_posix()}')]
    return out


def _video_problems(path, target):
    scripts = Path(__file__).resolve().parents[1]
    sys.path[1:1] = [str(scripts), str(scripts / 'quick-edit')]
    import bed_shape
    import quality
    if not quality.is_delivery_video(target):
        return ['a finished video belongs in the post\'s 3 Video folder']
    return [] if bed_shape.filing_exception(path, target) else quality.delivery_problems(path, f'{path}.validation.json', target)


def offday_extras(option, raw, slides, subject, repurposes):
    """The subject of a voiceover or an explainer, or the past piece of a carousel, when the option itself says neither. They are kept in
    the receipt because an edit to the plan after his Approve would make the option another one."""
    cfg = json.loads((Path(__file__).resolve().parents[2] / 'config' / 'growth-week-package.json').read_text(encoding='utf-8'))
    make = raw.get('make') if isinstance(raw.get('make'), dict) else {}
    known = raw.get('subject') or cfg['subject_of_kind'].get(str(raw.get('kind'))) or cfg['subject_of_set'].get(str(raw.get('set') or make.get('set')))
    if subject is not None:
        if raw.get('kind') not in ('voiceover', 'explainer'):
            raise ManifestError('--subject is only for a voiceover or an explainer')
        if subject not in SUBJECTS:
            raise ManifestError(f'--subject is one of {", ".join(SUBJECTS)}')
        # Ruling (Krish, 2026-12-27): "Count explainers", when each one gives the reader one thing to do.
        if raw.get('kind') == 'explainer' and subject != 'practical_move':
            raise ManifestError('an explainer counts only as practical_move, when it gives the reader one thing to do')
        if (raw.get('set') or make.get('set')) in cfg['no_lane_sets']:
            raise ManifestError('a how-to and a quiz have no lane until Krish gives them one')
        if repurposes is not None:
            raise ManifestError('a carousel of a past piece takes no --subject')
        if known and known != subject:
            raise ManifestError(f'the option Krish approved is about {known}, not {subject}')
    if repurposes is not None:
        if not slides:
            raise ManifestError('--repurposes is only for a carousel')
        if known:
            raise ManifestError(f'the option Krish approved is about {known}, so it is not a carousel of a past piece')
        if not PAST_PIECE.fullmatch(repurposes):
            raise ManifestError('--repurposes is the past piece\'s own https address, with nothing after a ? or a #')
        if raw.get('repurposes') not in (None, repurposes):
            raise ManifestError('the option Krish approved names another past piece')
    return {**({'subject': subject} if subject else {}), **({'repurposes': repurposes} if repurposes else {})}


def offday(spec, receipt, queue, ideas, week, item, folder, base=Path('.'), subject=None, repurposes=None, now=None):
    """(the draft's bytes, the captions receipt's bytes) for one approved off-day post whose files are finished. Raises
    ManifestError and writes nothing when anything is missing, failing or changed."""
    import library
    m = OFFDAY_ITEM.fullmatch(str(item))
    try:
        monday = datetime.strptime(str(week), '%Y-%m-%d').date()
    except ValueError:
        monday = None
    if not m or monday is None or monday.isoformat() != week or monday.weekday() != 0:
        raise ManifestError('--week is the Monday, YYYY-MM-DD, and --item is off-<day>-<option> as the board names it')
    folder = Path(folder).resolve()
    on = (monday + timedelta(days=DAYS.index(m['day']))).isoformat()
    if not folder.is_dir() or not library.is_post_folder(folder.name) or not folder.name.startswith(on + ' '):
        raise ManifestError(f'--folder is the post\'s own folder, named for its day ({on}) as library.py names it')
    if (folder / '0 Publish' / 'manifest.json').exists():
        raise ManifestError('this post already has a sealed manifest.json, and a sealed record is never written over')
    if not isinstance(ideas, dict):
        raise ManifestError('the ideas file is not a plan')
    option, raw = _option(ideas, m['day'], m['option'])
    approval = offday_approval(queue, week, item, option)
    made = draft(spec, base)
    # An off-day post is filed only since this command exists, so its repeat gate receipt is asked for whatever date SPEC gives.
    stopped, _ = repeat_problems(spec, base, always=True)
    if stopped:
        raise ManifestError('the repeat gate holds it:\n  ' + '\n  '.join(stopped))
    if made['piece_id'] != offday_record_id(week, item, raw):
        raise ManifestError(f'SPEC is for another post: the record of {item} is {offday_record_id(week, item, raw)}')
    if made['qa']['state'] != 'passed':
        raise ManifestError(f'the final checks are {made["qa"]["state"]}, not passed')
    if not made['assets']:
        raise ManifestError('SPEC lists no finished file')
    held = offday_file_problems(spec, folder) + offday_caption_problems(receipt, spec, item)
    if held:
        raise ManifestError('the post is not ready:\n  ' + '\n  '.join(held))
    slides = [a for a in made['assets'] if asset_spec.asset_kind(a['name']) == CAROUSEL_SLIDE]
    extras = offday_extras(option, raw, slides, subject, repurposes)
    data = encode(made)
    if len(data) > MAX_BYTES:
        raise ManifestError('The draft is too large to review on the board.')
    stamp = (now or datetime.now(timezone.utc)).strftime('%Y-%m-%dT%H:%M:%SZ')
    try:
        before = json.loads((folder / '0 Publish' / 'captions.json').read_text(encoding='utf-8'))['offday']
        if before['item'] == item and before['week'] == week and before['idea_sha256'] == approval['sha256'] and checked_time(before['recorded_at']):
            stamp = before['recorded_at']  # the first time stays, so the post keeps its place in the week
    except (OSError, ValueError, KeyError, TypeError):
        pass
    carousel = spec.get('carousel_receipt') if slides else None
    bound = {'week': week, 'item': item, 'option_id': option['id'], 'idea_sha256': approval['sha256'], 'approved_at': approval.get('at'),
             'recorded_at': stamp, 'draft_sha256': sha256(data), 'files': {a['name']: a['sha256'] for a in made['assets']},
             **({'carousel_receipt_sha256': sha256((Path(base) / carousel).read_bytes() if isinstance(carousel, str) else canonical(carousel))} if carousel else {}),
             **extras}
    return data, encode({**{k: v for k, v in receipt.items() if k != 'offday'}, 'offday': bound})


def check_not_sealed(folder, call=None):
    """Refuse when the library already holds this post's sealed manifest.json, or could not be asked. A session's own copy
    of the folder may not hold it."""
    import making
    path = f'3 Posts/{folder.name}/0 Publish/manifest.json'
    try:
        status, text = (call or making._engine_call)('GET', '/api/library/file?path=' + urllib.parse.quote(path), None)
    except making.MakingError as error:
        raise ManifestError(f'the library could not be asked for a sealed manifest.json, so nothing was written: {error}')
    if status == 200:
        raise ManifestError('the library already holds a sealed manifest.json for this post, and a sealed record is never written over')
    try:
        code = json.loads(text)['error']['code']
    except (ValueError, KeyError, TypeError):
        code = None
    if status != 404 or code != 'library_file_not_found':
        raise ManifestError(f'the library could not be asked for a sealed manifest.json (HTTP {status}), so nothing was written')


def file_offday(piece_id, folder, engine_api=None, call=None, out=print):
    """Send the two records into the library through send.py, then bind the post's folder to its record, which is where
    the board looks for them. Called only with --file."""
    import making
    import send
    try:
        held = making.post_folder_of(piece_id, call)
        if held and held != folder.name:
            raise ManifestError(f'this post is bound to another folder, "{held}". Use that folder')
        with tempfile.TemporaryDirectory() as tmp:
            for name in OFFDAY_RECORDS:
                (Path(tmp) / name).write_bytes((folder / '0 Publish' / name).read_bytes())
            planned = send.plan(tmp, f'3 Posts/{folder.name}/0 Publish', 'The off-day post\'s finished files and words, for Krish\'s final yes')
            send.send(planned, engine_api or send.Engine(send.default_client()), out=out)
        bound = held or making.bind_post_folder(piece_id, folder.name, call)
    except (send.SendError, making.MakingError) as error:
        raise ManifestError(str(error))
    if bound != folder.name:
        raise ManifestError(f'the records were sent, but the post is bound to another folder, "{bound}"')


def self_test():
    problems_seen = []
    check = lambda name, ok: problems_seen.append(name) if not ok else None
    piece = '11111111-2222-4333-8444-555555555555'
    spec = {'piece_id': piece, 'qa': {'state': 'passed', 'checked_at': '2026-11-09T07:00:00Z'},
            'assets': [{'name': 'short_video', 'drive_id': 'a' * 25, 'sha256': '1' * 64},
                       {'name': 'vertical_cover', 'drive_id': 'b' * 25, 'sha256': '2' * 64}],
            'channels': {'tiktok': {'words': 'Synthetic caption.', 'alt_text': None, 'assets': ['short_video'],
                                    'cover': {'asset': 'vertical_cover', 'sha256': '2' * 64, 'cover_offset_ms': None}},
                         'instagram': {'words': 'Synthetic caption.', 'alt_text': None, 'assets': ['short_video'],
                                       'cover': {'asset': 'vertical_cover', 'sha256': '2' * 64, 'cover_offset_ms': 89500}},
                         'linkedin': {'words': 'Synthetic post.', 'alt_text': ['A synthetic cover.'], 'assets': ['vertical_cover']}}}
    d = draft(spec)
    db = encode(d)
    check('the draft is Growth\'s shape without approval_sha256', 'approval_sha256' not in d and problems(d, draft=True) == []
          and [a['order'] for a in d['assets']] == [1, 2])
    check('the same draft has the same bytes', encode(draft(spec)) == db)
    for bad, why in ((dict(spec, channels={'myspace': {'words': 'x', 'alt_text': None, 'assets': []}}), 'an unknown channel'),
                     (dict(spec, channels={'tiktok': {'words': 'x', 'alt_text': None, 'assets': ['nope']}}), 'an asset it does not hold'),
                     (dict(spec, channels={'tiktok': {'words': 'x', 'alt_text': ['a', 'b'], 'assets': ['short_video']}}), 'alt text not one per asset'),
                     (dict(spec, channels={'tiktok': {'words': 'x', 'alt_text': None, 'assets': ['short_video']}}), 'a posted video with no cover'),
                     (dict(spec, channels={'tiktok': {'words': 'x', 'alt_text': None, 'assets': ['short_video'],
                                                      'cover': {'asset': 'vertical_cover', 'sha256': '9' * 64, 'cover_offset_ms': None}}}), 'a cover that is not its asset'),
                     (dict(spec, assets=[{'name': '3 Video/x.mp4', 'drive_id': 'a' * 25, 'sha256': '1' * 64}]), 'a name with spaces'),
                     (dict(spec, assets=spec['assets'] + [{'name': 'teaser_gif', 'drive_id': 'c' * 25, 'sha256': '3' * 64}]), 'an asset the spec does not hold')):
        try:
            draft(bad)
            check(f'the draft refuses {why}', False)
        except ManifestError:
            pass
    titled = draft(dict(spec, channels=dict(spec['channels'], youtube={'words': 'Synthetic caption.', 'alt_text': None,
                                                                       'assets': ['short_video'], 'title': 'A synthetic title',
                                                                       'cover': {'asset': 'vertical_cover', 'sha256': '2' * 64, 'cover_offset_ms': 89500}})))
    check('a channel title makes the draft minor version 1.1, and none leaves it 1',
          titled['schema'] == SCHEMA_TITLED and d['schema'] == SCHEMA and problems(titled, draft=True) == [])
    check('a title under schema 1 is refused', problems(dict(titled, schema=SCHEMA), draft=True) != [])
    approval = {'id': 'mon-publish', 'updated_by': 'Krish',
                'body': {'kind': 'approve_publish', 'day': 'mon', 'piece_id': piece, 'approved': True, 'manifest_sha256': sha256(db), 'at': '2026-11-09T07:40:00Z'}}
    m = seal(db, approval)
    for day in ('mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun'):
        press = {**approval, 'id': day + '-publish', 'body': {**approval['body'], 'day': day}}
        try:
            seal(db, press)
            check(f'{day} is open to a publish press', day != 'sun')
        except ManifestError:
            check(f'{day} is a rest day', day == 'sun')
    check('the sealed manifest is Growth\'s closed shape with his approval digest', problems(m) == []
          and m['approval_sha256'] == sha256(canonical(approval['body'])) and list(m) == ['schema', 'piece_id', 'approval_sha256', 'qa', 'assets', 'channels'])
    try:
        import jsonschema
        jsonschema.validate(m, json.loads(SCHEMA_FILE.read_text(encoding='utf-8')))
        check('the sealed manifest passes Growth\'s JSON schema', True)
    except ImportError:
        pass
    except Exception as error:  # noqa: BLE001 - a schema failure is reported as a failed check
        check(f'the sealed manifest passes Growth\'s JSON schema ({error})', False)
    for via, actor in [('words', 'engine_operator'), ('board', 'Krish')]:
        bad = {'id': f'yes-mon-{via}', 'updated_by': actor, 'body': {'kind': 'yes', 'day': 'mon', 'via': via,
               'approved': True, 'words': 'Synthetic yes', 'said_at': '2026-11-02T21:25:00Z', 'session_ref': 'fixture'}}
        why = f'an unbound day approval via {via}'
        try:
            seal(db, bad)
            check(f'the seal refuses {why}', False)
        except ManifestError:
            pass
    for change, why in (({'updated_by': 'engine_operator'}, 'a document a session wrote'),
                        ({'body': dict(approval['body'], approved=False)}, 'an approval taken back'),
                        ({'body': dict(approval['body'], manifest_sha256='f' * 64)}, 'an approval of another manifest'),
                        ({'body': dict(approval['body'], piece_id='22222222-2222-4333-8444-555555555555')}, 'an approval of another piece'),
                        ({'id': 'wed-publish'}, 'a different day'),
                        ({'id': 'mon-scripts'}, 'another press')):
        try:
            seal(db, {**approval, **change})
            check(f'seal refuses {why}', False)
        except ManifestError:
            pass
    held = encode(draft(dict(spec, qa={'state': 'held', 'checked_at': '2026-11-09T07:00:00Z'})))
    try:
        seal(held, {**approval, 'body': dict(approval['body'], manifest_sha256=sha256(held))})
        check('seal refuses a manifest whose QA has not passed', False)
    except ManifestError:
        pass
    mb = encode(m)
    slot = lambda n, ch, mode='engine': {'slot': f's{n}', 'channel': ch, 'buffer_draft_id': f'{n:024x}', 'payload_sha256': f'{n:064x}',
                                         'per_item_review': False, 'format': 'short_video', 'due_at': '2026-11-10T14:00:00Z',
                                         'link_placement': None, 'publish_mode': mode}
    url = 'https://drive.usercontent.google.com/download?id=' + 'c' * 25 + '&export=download'
    p = dispatch_payload(mb, url, 'makeyourmindup:2026-11-09-mon', [slot(1, 'tiktok'), slot(2, 'instagram'), slot(3, 'linkedin', 'krish_click')])
    check('every slot is per_item_review true, one decision per post', [s['per_item_review'] for s in p['slots']] == [True, True, True])
    check('the dispatch names the manifest by its url and the sha256 of its bytes', p['piece_manifest'] == {'url': url, 'sha256': sha256(mb)})
    # Growth's closed shape for this event (engine/run/handoff.py validate_manifest at 38fada1).
    check('the payload is Growth\'s closed growth-go-live-manifest shape', set(p) <= {'run_id', 'slots', 'express', 'piece_manifest'}
          and all(set(s) == set(SLOT_KEYS) for s in p['slots']) and set(p['piece_manifest']) == {'url', 'sha256'})
    for args, why in (((encode(dict(m, qa=dict(m['qa'], state='held'))), url, 'makeyourmindup:r', [slot(1, 'tiktok')]), 'held QA'),
                      ((mb, 'https://drive.google.com/file/d/' + 'c' * 25 + '/view', 'makeyourmindup:r', [slot(1, 'tiktok')]), 'a Drive viewer page'),
                      ((mb, url, 'makeyourmindup:r', [slot(1, 'x')]), 'a slot on a channel the manifest has no post for'),
                      ((mb, url, 'makeyourmindup:r', [slot(1, 'linkedin')]), 'LinkedIn not as a click'),
                      ((mb, url, 'other:r', [slot(1, 'tiktok')]), 'a run id that is not makeyourmindup\'s'),
                      ((mb, url, 'makeyourmindup:r', [slot(1, 'tiktok'), slot(1, 'tiktok')]), 'a slot twice'),
                      ((db, url, 'makeyourmindup:r', [slot(1, 'tiktok')]), 'a draft that was never sealed')):
        try:
            dispatch_payload(*args)
            check(f'dispatch refuses {why}', False)
        except ManifestError:
            pass
    sent = []
    try:
        deliver(p, None, sent.append)
        check('deliver refuses without his words for the send', False)
    except ManifestError:
        pass
    deliver(p, 'Krish, 2026-11-09: yes, send Monday to Growth', sent.append)
    check('deliver sends one growth-go-live-manifest dispatch with the payload', len(sent) == 1
          and json.loads(sent[0]) == {'event_type': GO_LIVE, 'client_payload': p})
    import voice_gate
    real_run = voice_gate.run
    try:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'manifest.draft.json'
            voice_gate.run = lambda texts, out=None: 2
            rc = main(['draft', str(_write(Path(tmp) / 'spec.json', spec)), '--out', str(out)])
            check('a voice check that could not be asked holds the draft: exit 2, nothing written', rc == 2 and not out.exists())
            voice_gate.run = lambda texts, out=None: 0
            rc = main(['draft', str(_write(Path(tmp) / 'spec.json', spec)), '--out', str(out)])
            check('the draft command writes the draft and its sha256', rc == 0 and out.read_bytes() == db)
    finally:
        voice_gate.run = real_run
    return problems_seen


def _write(path, value):
    path.write_text(json.dumps(value), encoding='utf-8')
    return path


def _read(path, what):
    try:
        return Path(path).read_bytes()
    except OSError as error:
        raise ManifestError(f'{what}: cannot read {path}: {error.strerror}')


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    sub = ap.add_subparsers(dest='cmd')
    d = sub.add_parser('draft', help='the draft manifest, before he approves; its sha256 rides on Approve for publish')
    d.add_argument('spec')
    d.add_argument('--out', required=True)
    s = sub.add_parser('seal', help='the manifest Growth reads, once his Approve for publish binds the draft')
    s.add_argument('--draft', required=True)
    s.add_argument('--approval', required=True, help='his picks/<day>-publish document, as GET /api/board/<Monday>/picks returns it')
    s.add_argument('--note', help='a daily Note only: its record as filed, 0 Publish/daily-note.json')
    s.add_argument('--view', action='append', help='a daily Note only: a saved board view; left out, the boards are read from the engine')
    s.add_argument('--out', required=True)
    g = sub.add_parser('dispatch', help='the growth-go-live-manifest client_payload; printed unless --deliver with his yes')
    g.add_argument('--manifest', required=True)
    g.add_argument('--url', required=True, help='a direct https download of the manifest file itself')
    g.add_argument('--run-id', required=True)
    g.add_argument('--slots', required=True, help='the slots Growth\'s drafts are, in its closed slot shape')
    g.add_argument('--express', action='store_true')
    g.add_argument('--deliver', action='store_true')
    g.add_argument('--yes', help='"Krish, YYYY-MM-DD: <his words>" saying yes to this send')
    o = sub.add_parser('offday', help='the draft and captions receipt of an approved off-day post, beside its finished files')
    o.add_argument('spec')
    o.add_argument('--week', required=True, help='the Monday')
    o.add_argument('--item', required=True, help='off-<day>-<option>, as the board names it')
    o.add_argument('--queue', required=True, help='what `board_web.py read <Monday> queue` prints')
    o.add_argument('--folder', required=True, help='the post\'s own folder, with its finished files')
    o.add_argument('--ideas', help='default: docs/plans/<Monday>-week/ideas.json; for an option the growth repository offered, its growth-offdays file')
    o.add_argument('--captions', help='channel_captions.py\'s receipt; default: captions.json beside SPEC')
    o.add_argument('--subject', choices=SUBJECTS, help='a voiceover, or an explainer with one thing to do, whose option says no subject')
    o.add_argument('--repurposes', help='a carousel of a past piece: that piece\'s address')
    o.add_argument('--file', action='store_true', help='also send the two records to the library, through send.py')
    sub.add_parser('self-test')
    a = ap.parse_args(argv)
    try:
        if a.cmd == 'self-test':
            bad = self_test()
            print('piece_manifest self-test ' + ('FAILED:\n  ' + '\n  '.join(bad) if bad else 'passed'))
            return 1 if bad else 0
        if a.cmd in ('draft', 'offday'):
            spec = json.loads(_read(a.spec, 'SPEC').decode('utf-8'))
            # Every channel's words pass the one voice check first (scripts/post-pack/voice_gate.py;
            # Ruling, Krish, 2026-11-09). A hard fail writes nothing; not checked is said, loudly.
            import voice_gate
            voiced = voice_gate.run(voice_gate.spec_texts(spec), out=lambda line: print(line, file=sys.stderr))
            if voiced == 1:
                print('piece_manifest: the channel copy breaks the voice rules above; nothing was written', file=sys.stderr)
                return 1
            if voiced == 2:
                print('piece_manifest: the voice check could not be asked, so nothing was written; say so on the day\'s tab', file=sys.stderr)
                return 2
            base = Path(a.spec).parent if a.spec != '-' else Path('.')
            if a.cmd == 'offday':
                load = lambda path, what: json.loads(_read(path, what).decode('utf-8'))
                root, folder = Path(__file__).resolve().parents[2], Path(a.folder).resolve()
                made = offday(spec, load(a.captions or base / 'captions.json', '--captions'), load(a.queue, '--queue'),
                              load(a.ideas or root / 'docs' / 'plans' / f'{a.week}-week' / 'ideas.json', '--ideas'),
                              a.week, a.item, folder, base, a.subject, a.repurposes)
                if a.file:
                    check_not_sealed(folder)
                (folder / '0 Publish').mkdir(exist_ok=True)
                # The receipt first: until the draft beside it is the one it names, nothing reads the pair as this post's.
                for name, data in zip(OFFDAY_RECORDS, reversed(made)):
                    write_manifest(folder / '0 Publish' / name, data)
                print(f'wrote {" and ".join(OFFDAY_RECORDS)} in {folder / "0 Publish"}, draft sha256 {sha256(made[0])}')
                for flag in repeat_problems(spec, base)[1]:
                    print(f'repeat gate flag (show it on the hand-off card): {flag}')
                if a.file:
                    file_offday(spec['piece_id'], folder)
                    print('sent both to the library and bound the post\'s folder to its record')
                else:
                    print('Nothing was sent. --file sends the two records to the library.')
                return 0
            data = encode(draft(spec, base))
            Path(a.out).parent.mkdir(parents=True, exist_ok=True)
            write_manifest(a.out, data)
            print(f'wrote {a.out}, sha256 {sha256(data)}; build the board with --publish-manifest DAY={a.out}')
            for flag in repeat_problems(spec, base)[1]:
                print(f'repeat gate flag (show it on the hand-off card): {flag}')
            return 0
        if a.cmd == 'seal':
            note, views = _read(a.note, '--note') if a.note else None, None
            if note is not None:
                import daily_note
                try:
                    views = daily_note.read_views(a.view, datetime.fromisoformat(str(json.loads(note.decode('utf-8')).get('date'))).date())
                except daily_note.Refused as error:
                    raise ManifestError('; '.join(error.reasons))
            data = encode(seal(_read(a.draft, '--draft'), json.loads(_read(a.approval, '--approval').decode('utf-8')), note, views))
            write_manifest(a.out, data)
            print(f'wrote {a.out}, sha256 {sha256(data)}')
            return 0
        if a.cmd == 'dispatch':
            payload = dispatch_payload(_read(a.manifest, '--manifest'), a.url, a.run_id,
                                       json.loads(_read(a.slots, '--slots').decode('utf-8')), True if a.express else None)
            if a.deliver:
                print(f'sent {GO_LIVE} to {GROWTH_REPO}: HTTP {deliver(payload, a.yes)}')
            else:
                print(json.dumps({'event_type': GO_LIVE, 'client_payload': payload}, indent=1))
            return 0
    except (ManifestError, ValueError) as error:
        print(f'piece_manifest: {error}', file=sys.stderr)
        return 1
    ap.print_help()
    return 2


if __name__ == '__main__':
    raise SystemExit(main())
