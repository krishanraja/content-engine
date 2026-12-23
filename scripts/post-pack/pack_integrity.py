"""One local pack check for the builder, recovery, making reports and library transfer.

A file list with purposes alone (the Saturday edition) is a different format.
Only build.py writes versioned post packs. No network access or approval here.
"""
import contextlib
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

import library

MANIFEST = '.pack.json'
PIECE_ID = re.compile(r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$', re.I)
ARCHIVED = '.previous.json'
DRAFT = f'{library.PUBLISH}/manifest.draft.json'
ARTICLE = f'{library.ARTICLE}/text-that-passed-the-fact-check.md'
PRIVATE_MARKER = '<meta name="content-engine" content="private-review">'


class PackError(ValueError):
    """A reason to stop, in words a person can act on."""


def sha256_of(path):
    with open(path, 'rb') as handle:
        return hashlib.file_digest(handle, 'sha256').hexdigest()


def preview_bytes(current, relative, limit):
    """Use only the checked bytes, even if a file changed after the inspection."""
    row = next((f for f in current.data['files'] if f['path'] == relative), None)
    path = current.folder / relative
    if (not row or type(row.get('bytes')) is not int or not 0 < row['bytes'] <= limit
            or not path.is_relative_to(current.folder) or path.resolve() != path or not path.is_file()):
        return None
    with path.open('rb') as source:
        raw = source.read(row['bytes'] + 1)
    if len(raw) == row['bytes'] and hashlib.sha256(raw).hexdigest() == row['sha256']:
        return raw


def private_review(path):
    """Both report writers put this marker before the embedded fonts. A rename must not hide it."""
    with path.open('rb') as stream:
        return PRIVATE_MARKER.encode() in stream.read(512)


def cover_reference(checks):
    """Bind the check summary to the saved instructions independently of later wording changes."""
    raw = json.dumps(checks, sort_keys=True, separators=(',', ':')).encode('utf-8')
    return 'Cover review reference ' + hashlib.sha256(raw).hexdigest()[:16]


CHANNEL_NAMES = {'instagram_grid': 'Grid', 'instagram_profile': 'Profile', 'instagram_reels': 'Reels',
                 'tiktok': 'TikTok', 'youtube_shorts': 'Shorts'}
REGIONS = {'text': 'text area', 'mark': 'wordmark', 'proof': 'evidence panel', 'subject': 'picture or its focal point'}


def cover_notes(checks):
    """Only fixed, public-safe guidance travels with the files. Keep critic notes and errors private."""
    if not isinstance(checks, dict):
        raise PackError('Unreadable cover checks. Rebuild this pack from the original covers.')
    repeat, flags, digest = (checks.get(key) for key in ('repeat', 'flags', 'repeat_sha256'))
    if (repeat not in ('live', 'fallback', 'earlier', 'unread') or type(flags) is not int or flags < 0
            or 'crop' not in checks or type(checks['crop']) not in (bool, type(None)) or type(checks.get('other_day')) is not bool
            or (repeat == 'unread' and flags != 1)
            or ((digest is not None or repeat != 'earlier') and
                (not isinstance(digest, str) or not re.fullmatch(r'[0-9a-f]{64}', digest)))):
        raise PackError('Incomplete cover checks. Inspect both receipts and rebuild this pack.')
    notes = []
    if repeat == 'unread':
        notes.append('The corrections list was unavailable. No repeated corrections were checked. Recheck these covers when the list returns.')
    elif flags:
        notes.append(f'The cover check flagged {flags} item{"s" if flags != 1 else ""}. Review the repeat receipt with the thumbnail critic.')
    if repeat == 'fallback':
        notes.append('The cover check used the saved corrections list. Check for newer corrections.')
    if checks['crop'] is None:
        notes.append('This render has no Substack crop measurement. Check the 3:2 view at phone size.')
    elif checks['crop']:
        notes.append('The centred 3:2 Substack crop cuts into the text or mark area. Inspect both edges at phone size.')
    if checks['other_day']:
        notes.append('The cover date differs from the post date. Check the visible date and the previous published design.')
    if any(key in checks for key in ('channel_hits', 'zones_sha256', 'placement')):
        hits = checks.get('channel_hits')
        if (not isinstance(hits, dict) or set(hits) != {'tall', 'vertical'}
                or not re.fullmatch('[0-9a-f]{64}', str(checks.get('zones_sha256')))
                or any(n is not None and (type(n) is not int or n < 0) for n in hits.values())):
            raise PackError('Incomplete channel checks. Inspect the tall images and rebuild this pack.')
        for key, name in [('tall', 'tall thumbnail'), ('vertical', 'vertical cover')]:
            n = hits[key]
            if n is None:
                notes.append(f'The text scan did not run on the {name}. Inspect its edges and run channel_safe.py with --shape cover_tall.')
            elif n:
                notes.append(f'The {name} has {n} possible text overlap{"s" if n != 1 else ""}. Check the grid crop and channel controls.')
        placement = checks.get('placement')
        if placement is None:
            notes.append('No placement measurements for the tall images. Check the text and graphics against each channel guide.')
        elif not isinstance(placement, dict) or not placement.keys() <= REGIONS.keys():
            raise PackError('Unreadable artwork placement. Rebuild the pack from the original covers.')
        else:
            for role, label in REGIONS.items():
                if role not in placement:
                    continue
                channels = placement[role]
                if (not isinstance(channels, list) or not channels
                        or any(not isinstance(k, str) or k not in CHANNEL_NAMES for k in channels)
                        or len(set(channels)) != len(channels)):
                    raise PackError('Unknown placement guide. Rebuild the pack from the original covers.')
                names = ', '.join(name for key, name in CHANNEL_NAMES.items() if key in channels)
                notes.append(f'Check the {label} on the tall images. It touches a crop or control area ({names}).')
    return notes


def is_link(path):
    """A Windows directory junction can redirect a pack just like a symlink."""
    return path.is_symlink() or (hasattr(path, 'is_junction') and path.is_junction())


def output_directory(out):
    """Use the same directory for a build, an inspection and a restore.

    Windows TEMP can use an 8.3 spelling for an ordinary directory. Expanding
    that spelling is safe. Resolving a symlink or junction would silently
    select a different location, including for the writer lock and history.
    """
    out = Path(out).absolute()
    resolved = out.resolve()
    if resolved != out and any(is_link(p) for p in (out, *out.parents)):
        raise PackError('Choose the original output directory. A link or junction cannot stand in for it.')
    return resolved


def pack_path(folder):
    """Keep the pack name itself for the exact folder and manifest checks."""
    folder = Path(folder).absolute()
    return output_directory(folder.parent) / folder.name


def read_manifest(path):
    try:
        if not path.is_symlink() and path.is_file():
            data = json.loads(path.read_text(encoding='utf-8'))
            # JSON escape sequences can decode into isolated surrogates that
            # cannot be printed, hashed or shown safely in a UTF-8 review.
            json.dumps(data, ensure_ascii=False, allow_nan=False).encode('utf-8')
            if (isinstance(data, dict) and type(data.get('schema_version')) is int and data['schema_version'] == 1
                    and isinstance(data.get('post_folder'), str) and isinstance(data.get('files'), list)
                    and (data.get('headline') is None or isinstance(data['headline'], str))
                    and (data.get('piece_id') is None or (isinstance(data['piece_id'], str) and PIECE_ID.fullmatch(data['piece_id'])))):
                return data
    except (ValueError, OSError, RecursionError):
        pass
    raise PackError(f'{path} is not a readable pack manifest. Keep it for inspection.')


def build_time(data):
    """Older manifests give only the UTC day. Never give an old pack today's timestamp."""
    try:
        day = data['packed_on']
        value = data.get('packed_at', day + 'T00:00:00Z')
        stamp = datetime.fromisoformat(value.replace('Z', '+00:00'))
        if (stamp.tzinfo is not None and stamp.astimezone(timezone.utc).date().isoformat() == day
                and re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?Z', value)):
            if stamp > datetime.now(timezone.utc):
                raise PackError('This pack is dated in the future. Check the clock and rebuild.')
            return value
    except PackError:
        raise
    except (KeyError, TypeError, AttributeError, ValueError):
        pass
    raise PackError('The pack date is missing or invalid. Check the source record.')


def article_text(path):
    return path.read_text(encoding='utf-8-sig').strip()


def checked_article(folder, data):
    """Read only a listed article inside the verified folder. Match the server's LF text pin."""
    if 'checked_text_sha256' not in data and 'checked_text_path' not in data:
        return None
    name = data.get('checked_text_path')
    if not isinstance(name, str) or name not in {item['path'] for item in data['files']}:
        raise PackError('The checked article is missing from this pack.')
    text = article_text(folder / name)
    if not text or hashlib.sha256(text.encode('utf-8')).hexdigest() != data.get('checked_text_sha256'):
        raise PackError('The article changed. Check the current text and rebuild the pack.')
    return text


def has_article(data):
    # Packs written before article pins were introduced can still be inspected
    # and restored locally. They need a checked rebuild before filing.
    return ('checked_text_path' in data or 'checked_text_sha256' in data or 'checked_parent_sha256' in data
            or any(item['path'].casefold() == ARTICLE.casefold() for item in data['files']))


def checked_draft(folder, data):
    if not any(item['path'] == DRAFT for item in data['files']):
        return None
    import piece_manifest
    draft = folder / DRAFT
    if draft.stat().st_size > piece_manifest.MAX_BYTES:
        raise PackError('The publish draft is too large for the board.')
    try:
        value = json.loads(draft.read_bytes().decode('utf-8'))
    except ValueError as error:
        raise PackError('The publish draft is not readable UTF-8 JSON. Rebuild it.') from error
    errors = piece_manifest.problems(value, draft=True)
    if errors:
        raise PackError(f'The publish draft is incomplete. {errors[0]}')
    if data.get('piece_id') and value['piece_id'] != data['piece_id']:
        raise PackError('The publish draft belongs to another piece. Check the binding.')
    return value


def verify_files(folder, data, marker=MANIFEST):
    """Refuse a partial, mixed, redirected or edited pack. A version includes its exact set of files."""
    folder = pack_path(folder)
    if folder.resolve() != folder or not folder.is_dir():
        raise PackError('Choose the original pack folder. A link cannot stand in for a pack.')
    name = data['post_folder']
    if not library.is_post_folder(name) or data.get('library_prefix') != f'{library.POSTS}/{name}':
        raise PackError('The library path does not match the post folder. Rebuild the pack.')
    build_time(data)
    paths = {marker}
    for item in data['files']:
        if not isinstance(item, dict) or not isinstance(item.get('path'), str):
            raise PackError('The list of files is incomplete. Rebuild the pack.')
        relative = item['path']
        path = folder / relative
        if (relative in paths or not path.is_relative_to(folder) or path.resolve() != path
                or path.relative_to(folder).as_posix() != relative or any(part.startswith('.') for part in relative.split('/'))
                or not isinstance(item.get('purpose'), str) or not item['purpose'].strip()):
            raise PackError('A path or purpose is invalid or duplicated. Rebuild the pack.')
        if not path.is_file():
            raise PackError(f'Missing file: {relative}. Rebuild or restore a verified version.')
        if (type(item.get('bytes')) is not int or item['bytes'] < 1 or path.stat().st_size != item['bytes']
                or sha256_of(path) != item.get('sha256')):
            raise PackError(f'Changed file: {relative}. Rebuild or restore a verified version.')
        if private_review(path):
            raise PackError('Keep private review reports outside the files for delivery.')
        paths.add(relative)
    if library.POST_README not in paths or len(paths) < 3:
        raise PackError('The pack needs a READ ME and its files. Rebuild the pack.')
    found = set()
    for path in folder.rglob('*'):
        if is_link(path):
            raise PackError('This pack contains a link. Rebuild it with the original files.')
        if not path.is_dir():
            found.add(path.relative_to(folder).as_posix())
    if found != paths:
        raise PackError('The list of files differs from the manifest. Leave extra files outside the pack.')
    if 'cover_checks' in data or f'{library.COVERS}/covers.json' in paths:
        expected = []
        if 'cover_checks' in data:
            cover_notes(data['cover_checks'])
            expected.append(cover_reference(data['cover_checks']))
        instructions = (folder / library.POST_README).read_text(encoding='utf-8')
        if re.findall(r'^Cover review reference [0-9a-f]{16}$', instructions, re.M) != expected:
            raise PackError('The cover notes disagree with the pack. Restore a verified version or rebuild it.')
    checked_article(folder, data)
    if 'checked_parent_sha256' in data and (not data.get('checked_text_sha256') or not re.fullmatch(
            '[0-9a-f]{64}', str(data['checked_parent_sha256']))):
        raise PackError('The article reference is incomplete. Rebuild from the checked source.')
    if data.get('checked_text_sha256'):
        checked_draft(folder, data)


def matches_pack(folder, data, marker=MANIFEST):
    try:
        verify_files(folder, data, marker)
        return True
    except (ValueError, OSError, RuntimeError):
        return False


def current_pack(folder):
    """Verify bytes and identity before reporting or planning a transfer."""
    folder = pack_path(folder)
    marker = folder / MANIFEST
    if marker.resolve() != marker or not marker.is_file():
        raise PackError('No current manifest here. Check the output folder and any interrupted replacement.')
    digest = sha256_of(marker)
    data = read_manifest(marker)
    if data['post_folder'] != folder.name:
        raise PackError('This pack was moved or renamed. Check the binding before rebuilding.')
    verify_files(folder, data)
    if sha256_of(marker) != digest:
        raise PackError('The pack changed during inspection. Wait for the build and retry.')
    return data, digest


def lock_path(out, folder):
    if (out / folder).parent != out or not library.is_post_folder(folder):
        raise PackError('The pack needs one valid post folder directly under the output directory.')
    return out / ('.packing-' + hashlib.sha256(folder.casefold().encode()).hexdigest()[:16])


@contextlib.contextmanager
def pack_lock(out, folder):
    lock = lock_path(out, folder)
    try:
        lock.mkdir()
    except FileExistsError:
        raise PackError(f'Another build or transfer holds {lock}. Wait for it to finish. If the process died, confirm '
                        'no writer remains before moving the empty lock aside. Use --restore with a .previous- version if needed.')
    try:
        yield
    finally:
        lock.rmdir()
