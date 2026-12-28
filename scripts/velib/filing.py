"""ve file: put a piece's READY cuts in the archive and in the post's `3 Video` folder, bound to its piece_id.

It uses the routes the quick-edit and post-pack tools already use, never a copy of their rules:
  - the archive: scripts/quick-edit/archive.py (archive_root, archive_videos: MINDMAKE_ARCHIVE_ROOT, the
    `Video Engine > Archive` folder on Drive, docs/DRIVE.md);
  - the library: scripts/post-pack/library.py (post_folder, refusal) and plan_files.library_roots
    (MINDMAKE_LIBRARY_ROOT, the `makeyourmindup` library on Drive, whose `3 Posts/<post>/3 Video` Library Sync reads).
  The post's `3 Posts` folder is the one home for everything ready to post (Ruling, Krish, 2026-11-03: "everything
  ready for post goes in the posts folder, not the growth folder"); a cut is done only when its copy there reads back.
Both are local folders that Google Drive for desktop syncs on a home computer, so filing never calls a Drive API,
never shares and never publishes. A cut is filed as soon as the machine checks pass: QC bound to its hash and a Critic
verdict. Filing to his own post folder needs no approval from Krish (Ruling, Krish, 2026-11-19): it is not publishing,
so he reviews files already in Drive, and his one Approve for publish press on the board, bound to the file shas
(post-pack/piece_manifest.py seal), gates publishing only. Nothing is overwritten.
"""
from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

from .common import ROOT, sha256_file, write_json

sys.path.insert(0, str(ROOT / 'scripts' / 'quick-edit'))
sys.path.insert(0, str(ROOT / 'scripts' / 'covers'))
sys.path.insert(0, str(ROOT / 'scripts' / 'post-pack'))
import archive  # noqa: E402
import bill_cards  # noqa: E402
import library  # noqa: E402

SHAPE = {'9:16': 'tall', '16:9': 'wide'}
def delivered(record: dict | None, root: Path | None, cut: str) -> tuple[bool, str]:
    """(is the cut in its 3 Posts folder, where): read back from disk, never assumed from the receipt."""
    if not record:
        return False, 'not filed: run ve file'
    item = next((f for f in record.get('files', []) if f['cut'] == cut), None)
    if not item:
        return False, 'not filed: run ve file'
    if root is None:
        return False, f"cannot see the library here to read back {item['library']}"
    target = Path(root) / item['library']
    if not target.is_file():
        return False, f"missing from Drive: {item['library']}"
    if sha256_file(target) != item['sha256']:
        return False, f"{item['library']} is not the file that was filed"
    return True, item.get('library_url') or item['library']


def readiness(spec: dict, cut: str, directory: Path) -> tuple[list[str], str | None, str | None]:
    """(reasons it may not be filed, the QC-bound video, its sha256): the machine checks `ve status` prints. Krish's
    final approval (state['final']) is left out on purpose: it gates publishing, never filing (Ruling, Krish,
    2026-11-19)."""
    from . import clone_gate, packet  # noqa: PLC0415
    state = packet.readiness(spec, cut, directory)
    # A clone voice krish-clone's gate report marks fail is never filed (off with no clone-gate.json; velib/clone_gate.py).
    gate = clone_gate.cut_problems(spec, cut, directory)
    return (state['mechanical'] + state['design'] + state.get('codex', []) + state.get('floor', []) + state.get('repeat', [])
            + gate, state['video'], state['digest'])


def library_root(given=None) -> Path:
    if given:
        return Path(given)
    import plan_files  # noqa: PLC0415
    roots = plan_files.library_roots()
    if not roots:
        raise ValueError('no library folder: give --library, or set MINDMAKE_LIBRARY_ROOT to the makeyourmindup library')
    return roots[0].parent


def plan(spec: dict, cuts: list[str], *, subject: str | None, when: str | None = None, bound: str | None = None) -> dict:
    """What would be written where, checked before anything is: shapes, names, the post folder and its path rule.
    `bound` is the post folder the piece is bound to (making.py bind_post_folder): it wins over the one the subject
    names, so one piece is never spread across two folders, and with it the subject may be left out."""
    when = when or spec.get('publish_day')
    if not when:
        raise ValueError('filing needs the publish date: --date, or publish_day in the spec')
    shapes = {}
    for cut in cuts:
        shape = SHAPE[spec['cuts'][cut]['aspect']]
        if shape in shapes:
            raise ValueError(f'cuts {shapes[shape]} and {cut} are both {shape}: one video per shape')
        shapes[shape] = cut
    if bound:
        if not library.is_post_folder(bound) or bound[:10] != when:
            raise ValueError(f'this piece is bound to the post folder "{bound}", which is not a post folder for {when}: tell Krish, never make a second folder')
        post = bound
        subject = subject or bound.split(' - ', 1)[1]
    else:
        if not subject:
            raise ValueError('a subject is needed to name the post folder (or the piece must be bound to one)')
        post = library.post_folder(when, subject, spec['brand']['series'])
    planned = archive.plan(subject, list(shapes), when)
    files = []
    for item in planned['videos']:
        relative = f'{library.POSTS}/{post}/{library.VIDEO}/{item["file"]}'
        refused = library.refusal(relative)
        if refused:
            raise ValueError(f'the library refuses {relative}: {library.explain(refused)}')
        files.append({'cut': shapes[item['shape']], 'shape': item['shape'], 'name': item['file'], 'library': relative})
    return {'date': when, 'subject': subject, 'post_folder': post, 'archive_folder': planned['folder'], 'files': files}


def file(spec: dict, directory: Path, cuts: list[str], *, subject: str | None, when: str | None = None,
         archive_at=None, library_at=None, dry_run: bool = False, today: str | None = None, bound: str | None = None) -> dict:
    directory = Path(directory)
    planned = plan(spec, cuts, subject=subject, when=when, bound=bound)
    subject = planned['subject']
    videos, blocked = {}, []
    for item in planned['files']:
        reasons, video, digest = readiness(spec, item['cut'], directory)
        if reasons:
            blocked.append(f'{item["cut"]}: NOT READY (' + '; '.join(reasons) + ')')
            continue
        videos[item['cut']] = (Path(video), digest)
    # The bed-shape receipt for these exact bytes (config/music-bed.json): ve qc writes it when the bed passed the one
    # shape; without it nothing reaches 3 Posts.
    for item in planned['files']:
        if item['cut'] in videos:
            blocked += library.video_refusal(videos[item['cut']][0], item['library'])
    if blocked:
        raise ValueError('filing refused: ' + ' | '.join(blocked))
    # A cut in the News Bill look goes nowhere until a named reader has answered the cards of what it prints.
    refused = bill_cards.refusal([(cut, video) for cut, (video, _) in videos.items()])
    if refused:
        raise ValueError(f'filing refused: {refused}')
    if dry_run:
        return {**planned, 'dry_run': True}
    archive_dir = archive.archive_root(archive_at)
    root = library_root(library_at)
    if not Path(root).is_dir():
        raise ValueError(f'the library folder {root} does not exist: check the path, and that Google Drive is running')
    # Re-hash right before copying: what is filed is exactly the file QC and the Critic passed.
    for cut, (video, digest) in videos.items():
        if sha256_file(video) != digest:
            raise ValueError(f'{cut}: {video} changed after its checks')
    sidecar = Path(root) / library.POSTS / planned['post_folder'] / library.VIDEO / f've-{spec["piece_id"]}.json'
    for target in [sidecar] + [Path(root) / item['library'] for item in planned['files']]:
        if target.exists():
            raise ValueError(f'{target} already exists: nothing is overwritten')
    by_shape = {item['shape']: videos[item['cut']][0] for item in planned['files']}
    archived = archive.archive_videos(archive_dir, subject, tall=by_shape.get('tall'), wide=by_shape.get('wide'),
                                      day=planned['date'], find_shares=False)
    record = {'schema': 've-filed/1', 'piece_id': spec['piece_id'], 'filed_on': today or date.today().isoformat(),
              'subject': subject, 'date': planned['date'], 'archive': archived['path'], 'files': []}
    for item in planned['files']:
        video, digest = videos[item['cut']]
        target = Path(root) / item['library']
        archive.copy_new(video, target)
        if sha256_file(target) != digest:
            raise ValueError(f'{target}: the copy does not match the checked file')
        record['files'].append({'cut': item['cut'], 'shape': item['shape'], 'sha256': digest,
                                'library': item['library'],
                                'archive': str(Path(archived['path']) / next(f['file'] for f in archived['files']
                                                                            if f['shape'] == item['shape']))})
    write_json(sidecar, record)
    write_json(directory / 'filed.json', record)
    try:
        record_history(spec, record, history_path(directory))
    except (OSError, ValueError, KeyError, TypeError) as error:   # the cuts are filed; the history row is a convenience
        record['history_error'] = str(error)[:200]
    return record


def history_path(directory: Path) -> Path:
    """config/ve/history.json for a piece in this repository; beside the piece for one filed from anywhere else (a
    test's temporary folder), so nothing but a real piece ever writes the repository's history."""
    from .common import CONFIG, ROOT  # noqa: PLC0415
    return CONFIG / 'history.json' if Path(directory).resolve().is_relative_to(ROOT.resolve()) else Path(directory) / 'history.json'


def record_history(spec: dict, record: dict, path: Path | None = None) -> Path:
    """One row per filed piece in config/ve/history.json: what it used, so the next piece's expectations sheet can say
    when it repeats the last ones (velib.lint.novelty_note). Written only by a real filing, never by a dry run."""
    from .common import CONFIG, load_json  # noqa: PLC0415
    path = Path(path or CONFIG / 'history.json')
    doc = load_json(path) if path.exists() else {'about': 'One row per piece ve filed (velib.filing.record_history).',
                                                  'pieces': []}
    motion = (spec.get('style') or {}).get('motion') or {}
    idea = (spec.get('style') or {}).get('idea') or {}
    beats = [b for cut in spec['cuts'].values() for b in cut.get('beats') or []]
    row = {'piece_id': spec['piece_id'], 'date': record['date'], 'filed_on': record['filed_on'], 'route': 've',
           'series': (spec.get('brand') or {}).get('series'), 'format': spec.get('format'),
           'hero': (spec.get('signature') or {}).get('hero', {}).get('device'),
           'idea': idea.get('object') if isinstance(idea, dict) else None,
           'motion': motion.get('module') if isinstance(motion, dict) else None,
           'devices': sorted({o.get('device') for o in spec.get('objects') or [] if o.get('device')}),
           'transitions': sorted({b['transition_out'] for b in beats if isinstance(b.get('transition_out'), str)}),
           'captions': (spec.get('brand') or {}).get('captions'),
           'files': [{'cut': f['cut'], 'sha256': f['sha256']} for f in record['files']]}
    doc['pieces'] = [p for p in doc['pieces'] if p.get('piece_id') != row['piece_id']] + [row]
    return write_json(path, doc)

