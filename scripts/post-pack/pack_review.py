"""Read a private pack, compare an edit or the last saved version, explain the next step.

The report contains excerpts of the article. It has no script, external requests,
approval control or write-back. Only --report writes a file, outside the pack.
"""
import base64
from difflib import SequenceMatcher
import json
import os
import re
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from html import escape
from pathlib import Path

import library
import pack_edits
from pack_cover import CARD_STYLE, cover_details
from pack_edits import FIGURE
from pack_evidence import SourceNote, read_evidence
from pack_phrases import Mention, earlier_quantities, mention_details
from pack_integrity import (ARCHIVED, DRAFT, MANIFEST, PRIVATE_MARKER, PackError, article_text, build_time, checked_article, checked_draft,
                            cover_notes, current_pack, is_link, lock_path, matches_pack, output_directory, pack_path, read_manifest, sha256_of)


@dataclass
class Version:
    folder: Path
    data: dict
    digest: str
    name: str = ''
    article: str = field(default='', repr=False)
    excerpt: str = ''
    changes: str = ''


def version_info(out, version):
    """Read a history marker safely before spending time hashing a potentially unrelated video."""
    out = output_directory(out)
    match = re.fullmatch(r'\.previous-([0-9a-f]{64})-[a-z0-9_]+', version)
    if not match:
        raise PackError('Choose an intact previous version under this output directory.')
    saved = out / version / 'pack'
    # A process killed between the two renames leaves the original marker in the archive.
    marker = saved / ARCHIVED if (saved / ARCHIVED).exists() else saved / MANIFEST
    if marker.resolve() != marker or not marker.is_file() or sha256_of(marker) != match[1]:
        raise PackError('Choose an intact previous version under this output directory.')
    return saved, marker, read_manifest(marker), match[1]


def verified_version(out, version):
    if re.fullmatch(r'[0-9a-fA-F]{12,64}', version):
        version = version.lower()
        # Repeated restores can leave multiple safe copies of the same bytes.
        # Never choose implicitly between two different manifest hashes.
        names = sorted(path.name for path in Path(out).glob(f'.previous-{version}*')
                       if re.fullmatch(r'\.previous-[0-9a-f]{64}-[a-z0-9_]+', path.name))
        if len({name.split('-')[1] for name in names}) != 1:
            raise PackError('That code does not identify one version. Use the full archive name shown by --inspect.')
        for name in names:
            try:
                return verified_version(out, name)
            except (PackError, OSError, RuntimeError):
                continue
        raise PackError('No intact copy of that version remains. The current pack is untouched.')
    saved, marker, data, digest = version_info(out, version)
    if not matches_pack(saved, data, marker.name) or sha256_of(marker) != digest:
        raise PackError('The previous pack changed or is incomplete. The current pack is untouched.')
    return saved, marker, data, digest


def history(folder, piece_id, active=None):
    """Newest displacement first. A repeat of the same verified bytes is one recovery choice."""
    retained, refused, seen = [], 0, {active.digest if active else None}
    if not library.is_post_folder(folder.name):
        return retained, refused
    candidates = []
    for path in folder.parent.glob('.previous-*'):
        try:
            candidates.append((path.lstat().st_mtime_ns, path.name))
        except OSError:
            refused += 1
    for _, name in sorted(candidates, reverse=True):
        try:
            saved, marker, data, digest = version_info(folder.parent, name)
            if data['post_folder'] != folder.name or (piece_id and data.get('piece_id') != piece_id):
                continue
            if digest in seen:
                continue
            if not matches_pack(saved, data, marker.name) or sha256_of(marker) != digest:
                refused += 1
                continue
            version = Version(saved, data, digest, name)
            describe_version(version, active)
            retained.append(version)
            seen.add(digest)
        except (OSError, RuntimeError, ValueError):
            refused += 1
    return retained, refused


def files_by_path(version):
    return {item['path']: item for item in version.data['files']} if version else {}


def file_changes(before, after):
    """Account for additions, removals and edits. Hash identity alone does not establish editorial readiness."""
    prior, current = files_by_path(before), files_by_path(after)
    rows = []
    for name in sorted(set(prior) | set(current)):
        old, new = prior.get(name), current.get(name)
        state = 'Verified' if not before else 'New' if not old else 'Removed' if not new else (
            'Changed' if new['sha256'] != old['sha256'] else 'Same bytes')
        rows.append((name, state, (new or old)['sha256']))
    return rows


def describe_version(version, current):
    """Keep an identifying excerpt and the effect of restore next to its command."""
    saved = checked_article(version.folder, version.data)
    active = current.article if current else ''
    if saved and active and saved != active:
        version.excerpt = ''.join(difference(active, saved)[1]).strip() or 'Passage absent in this version.'
    elif saved and active:
        version.excerpt = 'Same article as the current pack.'
    elif saved:
        version.excerpt = saved[:170] + ('…' if len(saved) > 170 else '')
    else:
        version.excerpt = version.data.get('headline') or 'No checked text in this version.'
    if not current:
        version.changes = 'Current files unavailable for comparison.'
        return
    changes = [name for name, state, _ in file_changes(current, version) if state != 'Same bytes']
    if changes:
        sample = ', '.join(changes[:3])
        extra = f' and {len(changes) - 3} more' if len(changes) > 3 else ''
        version.changes = f'Restoring affects {sample}{extra}.'
    elif current.data.get('checked_parent_sha256') != version.data.get('checked_parent_sha256'):
        version.changes = 'Same files, different evidence check.'
    else:
        version.changes = 'Same files, different manifest.'


def interrupted_work(folder):
    """Report a writer or staged pack without guessing whether a process is alive.

    Never offer unfinished files as recovery points. A staging directory with
    no manifest may belong to a different job in the same output directory.
    """
    if not library.is_post_folder(folder.name) or folder.parent.resolve() != folder.parent:
        return []
    lock = lock_path(folder.parent, folder.name)
    notes = []
    if lock.exists() or lock.is_symlink():
        notes.append(f'Writer lock present at {lock.name}.')
    for prefix in ('.building-', '.restoring-'):
        for path in sorted(folder.parent.glob(prefix + '*')):
            staged = path / 'pack'
            try:
                if staged.resolve() != staged:
                    continue
                data = read_manifest(staged / MANIFEST)
                if data['post_folder'] != folder.name:
                    continue
                state = 'Files match the staged manifest' if matches_pack(staged, data) else 'Incomplete or changed files'
                notes.append(f'{state} in {path.name}. Keep this unfinished copy out of delivery.')
            except (OSError, RuntimeError, ValueError):
                if (notes or not folder.exists()) and (staged.exists() or path.is_symlink()):
                    notes.append(f'Unidentified work in {path.name}. It may belong to a different job.')
    return notes


def reused_work(previous, current):
    """Flag exact reuse across a changed article or evidence revision. Reuse is a review prompt,
    not proof of an error. The draft can change only its date while keeping all the channel copy."""
    if not previous or not current.data.get('checked_text_sha256'):
        return []
    if all(previous.data.get(key) == current.data.get(key) for key in ('checked_text_sha256', 'checked_parent_sha256')):
        return []
    old = {f['sha256'] for f in previous.data['files']}
    ignored = {library.POST_README, current.data['checked_text_path'], DRAFT}
    reused = [name for name, item in files_by_path(current).items() if name not in ignored and item['sha256'] in old]
    if DRAFT in files_by_path(previous) and DRAFT in files_by_path(current):
        first = checked_draft(previous.folder, previous.data)
        last = checked_draft(current.folder, current.data)
        old_assets = {asset['sha256'] for asset in first['assets']}
        reused.extend('Draft asset · ' + asset['name'] for asset in last['assets'] if asset['sha256'] in old_assets)
        old_words = {word for e in first['channels'].values()
                     for word in (e['words'], e.get('title'), *(e['alt_text'] or [])) if word}
        for name, entry in last['channels'].items():
            if entry['words'] in old_words:
                reused.append('Channel text · ' + name)
            if entry.get('title') in old_words:
                reused.append('Channel title · ' + name)
            for asset, alt in zip(entry['assets'], entry['alt_text'] or []):
                if alt in old_words:
                    reused.append(f'Alt text · {name} · {asset}')
    return reused


def difference(before, after):
    """Bound the excerpt around the first edit, even in a long, repetitive article.

    Only one continuous change is marked. Multiple edits are identified as such
    by describing this as the first difference, not a complete word-level diff.
    """
    left, right = 0, 0
    common = min(len(before), len(after))
    while left < common and before[left] == after[left]:
        left += 1
    # Later paragraphs may have changed too. Keep the first changed line legible
    # instead of marking everything between two unrelated edits as one figure.
    if left < common and before[left] != '\n' and after[left] != '\n':
        before = before[:left] + before[left:].partition('\n')[0]
        after = after[:left] + after[left:].partition('\n')[0]
        common = min(len(before), len(after))
    while right < common - left and before[-right - 1] == after[-right - 1]:
        right += 1
    # Keep a number or word whole, for example 42 -> 24 or 2 -> 24.
    if left and any(left < len(t) and t[left].isalnum() for t in (before, after)):
        while left > 0 and before[left - 1].isalnum():
            left -= 1
    while right and before[-right].isalnum():
        right -= 1

    def excerpt(text):
        begin, end = left, len(text) - right
        for token in FIGURE.finditer(text):
            if token.start() > end:
                break
            if token.start() < begin < token.end():
                begin = token.start()
            if token.start() < end < token.end():
                end = token.end()
        start = max(begin - 85, text.rfind('\n', 0, begin) + 1)
        stop = min(len(text), end + 75)
        newline = text.find('\n', end, stop)
        if newline >= 0:
            stop = newline
        prefix = ('…' if start and text[start - 1] != '\n' else '') + text[start:begin]
        change = text[begin:end]
        if len(change) > 150:
            change = change[:147].rstrip() + '…'
        suffix = text[end:stop] + ('…' if stop < len(text) and text[stop] != '\n' else '')
        return prefix, change, suffix
    return excerpt(before), excerpt(after)


def changed_passages(before, after):
    """Group consecutive changed lines. Bound the work on repetitive input."""
    if before == after:
        return []
    prior, proposed = before.split('\n'), after.split('\n')
    if len(prior) * len(proposed) > 2_000_000:
        return [(1, before, 1, after)]
    changes = []
    for tag, i, j, a, b in SequenceMatcher(None, prior, proposed, autojunk=False).get_opcodes():
        if tag == 'equal':
            continue
        changes.append((i + 1, '\n'.join(prior[i:j]) if j > i else None,
                        a + 1, '\n'.join(proposed[a:b]) if b > a else None))
    return changes


def passage_details(result, old, new):
    """Native disclosures let a reader walk later changes even without script."""
    groups = changed_passages(result.before, result.after)
    if len(groups) == 1 and max(len(groups[0][1] or ''), len(groups[0][3] or '')) <= 120:
        return ''

    places, note = pack_edits.index(groups)
    navigation = pack_edits.navigation(places, (old, new), note)

    def passage(label, line, text, key):
        if text is None:
            return ''
        if places:
            content = pack_edits.annotated(text, places.get(key, []), label)
            return (f'<p class="label">{label} · line {line}</p>'
                    f'<p class="passage" dir="auto">{content or "Blank line"}</p>')
        if text.strip():
            line += text[:len(text) - len(text.lstrip())].count('\n')
        words = text.strip() or 'Blank line'
        return (f'<p class="label">{label} · line {line}</p>'
                f'<p class="passage" dir="auto">{escape(words)}</p>')

    rows, links = [], []
    for number, (a, original, b, edited) in enumerate(groups, 1):
        action = 'Added' if original is None else 'Removed' if edited is None else 'Changed'
        first = ' '.join((edited or original or 'Blank line').split())
        short = first[:65].rstrip() + ('…' if len(first) > 65 else '')
        if original is not None and edited is not None and original.strip() == edited.strip():
            short = 'Spacing or blank lines changed'
        title = f'{number}. {action}'
        description = f'{title} · {escape(short or "Blank line")}'
        body = passage(old, a, original, (number - 1, 0)) + passage(new, b, edited, (number - 1, 1))
        target = ''
        if 5 <= len(groups) <= 120:
            links.append(f'<a id="list-{number}" href="#passage-{number}">{description}</a>')
            target = f' id="passage-{number}"'
            body += f'<a class="back" href="#list-{number}">Back to passage {number} in the list</a>'
        if places:
            # Keep every target visible once Compare is open. No script or nested disclosure to unblock a link.
            rows.append(f'<div class="edit-block"><h3{target} tabindex="-1">{title}</h3>{body}</div>')
        else:
            rows.append(f'<details class="passages"><summary{target}>{description}</summary>'
                        f'{body}</details>')
    if links:
        navigation += (f'<details class="passage-list"><summary>Jump to a passage · {len(links)}</summary>'
                       f'<nav aria-label="Changed passages">{"".join(links)}</nav></details>')
    return '<h2 class="changes">Read the changed passages</h2>' + navigation + ''.join(rows)


@dataclass
class Review:
    folder: Path
    current: Version | None = None
    previous: list = field(default_factory=list)
    refused: int = 0
    reused: list[str] = field(default_factory=list)
    interrupted: list[str] = field(default_factory=list)
    evidence: list[SourceNote] | None = None
    evidence_issue: str = ''
    rehearsal: bool = False
    new_check: bool = False
    issue: str = ''
    invalid_location: bool = False
    warning: str = ''
    compared: bool = False
    before: str = ''
    after: str = ''
    mentions: list[Mention] = field(default_factory=list)
    mention_note: str = ''
    mention_version: str = ''

    @property
    def changed(self):
        return bool(self.before and self.after and self.before != self.after)

    @property
    def status(self):
        if self.issue or self.evidence_issue:
            return 1
        if self.warning or self.reused or self.mentions or self.interrupted or (self.compared and self.changed):
            return 2
        return 0

    def file_summary(self):
        if not self.current or not self.previous:
            return ''
        changes = file_changes(self.previous[0], self.current)
        updated = [name for name, state, _ in changes if state != 'Same bytes']
        if not updated:
            return 'The files are identical to the previous version.'
        if len(updated) == 1:
            return f'Only {updated[0]} differs from the previous version.'
        return f'{len(updated)} of {len(changes)} files differ from the previous version.'

    def affected(self):
        if not self.current:
            return ''
        paths = files_by_path(self.current)
        labels = []
        for name in paths:
            if name in (library.POST_README, self.current.data.get('checked_text_path')):
                continue
            lower = name.lower()
            if lower.endswith(('.srt', '.vtt')):
                labels.append('captions')
            elif 'carousel' in lower:
                labels.append('carousel')
            elif name == DRAFT:
                labels.append('channel copy')
            elif name.startswith(library.VIDEO + '/'):
                labels.append('video files')
            elif name.startswith(library.COVERS + '/'):
                labels.append('images')
            elif name.startswith(library.SOCIAL + '/'):
                labels.append('social posts')
            else:
                labels.append('related files')
        labels = list(dict.fromkeys(labels))
        return ' and '.join([', '.join(labels[:-1]), labels[-1]]) if len(labels) > 1 else ''.join(labels)

    def message(self):
        if self.invalid_location:
            return ('Check the folder.', self.issue,
                    'Open the original directory directly. Leave both the folder and its history in place.')
        if self.interrupted:
            reason = self.issue or 'A build, restore or transfer may still be running.'
            return ('Check for unfinished work.', reason,
                    'Wait for the writer to finish. If it stopped, confirm no writer remains before moving its empty lock aside. Inspect again before restoring.')
        if self.issue:
            action = ('Restore a verified version below or rebuild from the sources.' if self.previous
                      else 'Keep the folder aside and rebuild from the original sources.')
            if not self.current and self.folder.exists():
                action = 'Move the damaged folder aside without deleting it. ' + action
            return ('Check the edit.' if self.current else 'Keep this pack on hold.', self.issue,
                    'Choose a readable article file and compare again.' if self.current else action)
        if self.evidence_issue:
            return ('Check the source record.', self.evidence_issue,
                    'Use the saved fact check for this piece and version. If the source changed, check the facts and rebuild.')
        previous = ''
        number = False
        if self.changed:
            old, new = (part[1] for part in difference(self.before, self.after))
            number = all(FIGURE.fullmatch(word) for word in (old, new))
            if number:
                previous = f'The earlier article says {old}. '
            elif old.strip() and len(old) <= 55 and '\n' not in old:
                previous = f'The earlier text reads “{old}”. '
        if self.changed and self.compared:
            return ('Check the new number.' if number else 'The article changed.',
                    previous + 'The original pack is intact. The edit needs a fresh check.',
                    'Compare the edit with its source. Rerun the fact check before rebuilding the files.')
        if self.reused:
            reason = 'The source check changed.' if self.new_check and not self.changed else 'The article changed.'
            return ('Check the reused files.', previous + reason + ' Some work is identical to the earlier version.',
                    'Check each item below against the current source. Correct any old claim and repeat QA before approval.')
        if self.mentions:
            wording = self.mentions[0].wording
            count = len(self.mentions)
            where = 'One line still says' if count == 1 else f'{count} lines still say'
            if self.mention_note:
                where = 'At least one line still says' if count == 1 else 'At least ' + where
            reason = (f'{where} “{wording}”.' if all(m.wording == wording for m in self.mentions) else
                      'The current files repeat several quantities that changed in the article.')
            return ('Check the earlier wording.', reason,
                    'Compare the lines below with the source. Check the recording and artwork before approval.')
        if self.warning:
            return ('Check the date.', self.warning, 'Compare the pack with the latest article and evidence before using it.')
        if self.changed:
            return ('Review the new version.', previous + 'Both local versions passed their file checks.',
                    'Review the changed files together. Check the current evidence and approvals in Control Center.')
        if self.new_check:
            return ('The source check changed.', 'The article text matches. Its evidence or fact check was renewed.',
                    'Check the current source and publish decision before using these files.')
        if self.compared:
            return ('The article matches.', 'The edit matches the packed text. Source or decision records may still have changed.',
                    'Check the evidence and current decisions in Control Center.')
        if self.previous:
            return ('Review the new version.', 'The current files match their manifest.',
                    'Compare the files and checksums below. Check the current decisions in Control Center.')
        return ('The files match.', 'Every file listed in the local manifest is present and unchanged.',
                'Check the article, sources and current decisions in Control Center before use.')

    def cover_notes(self):
        if self.current and 'cover_checks' in self.current.data:
            return cover_notes(self.current.data['cover_checks'])
        return []

    def lines(self):
        title, reason, action = self.message()
        lines = [title]
        if self.changed:
            old, new = difference(self.before, self.after)
            lines += ['Before    ' + ''.join(old), ('Edit      ' if self.compared else 'Current   ') + ''.join(new)]
            groups = changed_passages(self.before, self.after)
            if len(groups) > 1:
                lines.append(f'Changes   {len(groups)} groups of lines. Open the private report to read each one.')
        lines.extend([reason, 'Next      ' + action])
        lines.extend('Writer    ' + note for note in self.interrupted)
        lines.extend('Cover     ' + note for note in self.cover_notes())
        if self.evidence is not None:
            lines.append('Saved sources for the packed article only. Check the current evidence before use.')
            for note in self.evidence:
                if self.current and (location := note.location(self.current.article)):
                    lines.append('Find      ' + location)
                lines.extend(['Claim     ' + note.sentence, note.label + '    ' + note.passage, 'Source    ' + note.source])
            if not self.evidence:
                lines.append('No source excerpts. Read the full fact record in Control Center.')
        if self.changed and self.affected():
            lines.append('Recheck   ' + self.affected())
        if self.current and self.previous:
            lines.append(self.file_summary())
        lines.extend('Reused    ' + name for name in self.reused)
        if self.mentions:
            lines.append('Earlier wording from pack ' + self.mention_version + ' in the current files. Check the context.')
            lines.extend(f'Wording   {m.where} · line {m.line} · {m.wording} (article: {m.article})' for m in self.mentions)
        if self.mention_note:
            lines.append(self.mention_note)
        if self.warning and self.warning != reason:
            lines.append(self.warning)
        if self.current:
            data = self.current.data
            lines += [f"Verified {len(data['files'])} local files. Packed {data['packed_on']} UTC.",
                      f'Manifest  {self.current.digest}', f"Article   {data.get('checked_text_sha256') or 'no checked text'}"]
            if data.get('checked_parent_sha256'):
                lines.append('Check     ' + data['checked_parent_sha256'])
        if self.refused:
            lines.append(f'Unverified history in this output directory. Leave {self.refused} record(s) aside.')
        for version in self.previous:
            lines.append(f"Restore {version.digest[:12]}  {version.data['packed_on']}  {version.name}")
            lines.extend(['Saved     ' + version.excerpt, 'Effect    ' + version.changes])
        lines.append('Approval and publication were not checked. Nothing sent.')
        return [re.sub(r'[\x00-\x1f\x7f-\x9f]', ' ', line) for line in lines]


def review(folder, max_days=None, today=None, compare=None, evidence=None):
    try:
        folder = pack_path(folder)
        if is_link(folder):
            raise PackError('Choose the original pack folder. A link cannot stand in for a pack.')
    except (ValueError, RuntimeError, OSError) as error:
        # Never read or offer a restore from another directory through a redirect.
        return Review(Path(folder), issue=str(error), invalid_location=True)
    result = Review(folder, compared=compare is not None)
    piece = None
    try:
        data, digest = current_pack(folder)
        piece = data.get('piece_id')
        age = ((today or datetime.now(timezone.utc).date()) - date.fromisoformat(data['packed_on'])).days
        if age < 0:
            raise PackError('This pack is dated in the future. Check the clock and rebuild.')
        result.current = Version(folder, data, digest, article=checked_article(folder, data) or '')
        if max_days is not None and age > max_days:
            unit = 'day' if max_days == 1 else 'days'
            result.warning = f'Check freshness. Age in days: {age}. Your limit is {max_days} {unit}.'
    except (ValueError, RuntimeError, OSError) as error:
        result.issue = str(error)
    result.interrupted = interrupted_work(folder)
    result.previous, result.refused = history(folder, piece, result.current)
    if not result.current:
        return result
    if evidence is not None:
        try:
            result.evidence = read_evidence(evidence, data)
        except PackError as error:
            result.evidence_issue = str(error)
    try:
        # A bad caption can return after several clean builds. Check all
        # verified parents for exact reuse and show each reminder once.
        earlier = [v for v in result.previous if any(v.data.get(key) != data.get(key)
                   for key in ('checked_text_sha256', 'checked_parent_sha256'))]
        if earlier:
            result.reused = list(dict.fromkeys(item for version in earlier for item in reused_work(version, result.current)))
            prior = earlier[0]
            result.new_check = (bool(data.get('checked_parent_sha256'))
                                and data.get('checked_parent_sha256') != prior.data.get('checked_parent_sha256')
                                and data.get('checked_text_sha256') == prior.data.get('checked_text_sha256'))
        if compare is not None:
            candidate = Path(compare)
            if not data.get('checked_text_path'):
                raise PackError('This pack contains no checked article. Rebuild it with one before comparing text.')
            if not candidate.is_file():
                raise PackError('The revised article could not be found.')
            result.before = result.current.article
            result.after = article_text(candidate)
            if not result.after:
                raise PackError('The revised article is empty.')
        elif result.previous and data.get('checked_text_path'):
            previous = result.previous[0]
            result.before = checked_article(previous.folder, previous.data) or ''
            result.after = result.current.article
        # A new build can change just the caption. Skip same-text rebuilds to keep the correction visible.
        prior_text = next((v for v in earlier if v.data.get('checked_text_sha256')
                           and v.data['checked_text_sha256'] != data.get('checked_text_sha256')), None)
        if prior_text and result.current.article:
            before = (result.before if compare is None and prior_text is result.previous[0] else
                      checked_article(prior_text.folder, prior_text.data))
            result.mentions, result.mention_note = earlier_quantities(result.current, before)
            result.mention_version = prior_text.digest[:12]
    except (OSError, UnicodeError):
        result.issue = 'The revised article must be a readable UTF-8 text file.'
    except PackError as error:
        result.issue = str(error)
    return result


def look_of(folder):
    """The look a pack's covers were drawn in (covers.json look), read only to dress this private page. v5 when unsaid."""
    for home in (Path(folder), Path(folder) / library.COVERS):
        try:
            return json.loads((home / 'covers.json').read_text(encoding='utf-8')).get('look') or 'v5'
        except (OSError, ValueError, AttributeError):
            continue
    return 'v5'


def stylesheet(look='v5', own=''):
    """A self-contained private file. Keep the open licenses with the three original typefaces.

    A thing made in the News Bill is reviewed in the News Bill (docs/ve/cards/library/NEWS-BILL.md): the same page and
    controls in that look's two faces, laid over by pack_review_news_bill.css. `own` is a page's own sheet, under the look."""
    fonts = library.ROOT / 'assets/fonts/makeyourmindup'
    rules, extra = [], ''
    faces = [('Fraunces', 'Fraunces-Upright-Variable', 'Fraunces', '100 900'), ('Outfit', 'Outfit-Variable', 'Outfit', '100 900'),
             ('DMMono', 'DMMono-Regular', 'DM-Mono', '400')]
    if look == 'news-bill':
        faces = [('Anton', 'Anton-Regular', 'Anton', '400'), ('"Epunda Slab"', 'EpundaSlab-Variable', 'Epunda-Slab', '300 900')]
        extra = Path(__file__).with_name('pack_review_news_bill.css').read_text(encoding='utf-8')
    for family, file, licence, weight in faces:
        data = base64.b64encode((fonts / (file + '.ttf')).read_bytes()).decode('ascii')
        notice = (fonts / f'OFL-{licence}.txt').read_text(encoding='utf-8')
        rules += [f'/* {notice} */', f'@font-face{{font-family:{family};font-weight:{weight};font-display:swap;'
                  f'src:url(data:font/ttf;base64,{data}) format("truetype")}}']
    return '\n'.join(rules) + Path(__file__).with_suffix('.css').read_text(encoding='utf-8') + own + extra


def quote(parts):
    prefix, change, suffix = (escape(s) for s in parts)
    middle = f'<mark>{change}</mark>' if change else ''
    return f'<blockquote dir="auto">{prefix}{middle}{suffix}</blockquote>'


def file_details(result):
    current = result.current
    if not current:
        return ''
    previous = result.previous[0] if result.previous else None
    changes = file_changes(previous, current)
    rows = ''.join(f'<li><div class="row"><p>{escape(name)}</p><p class="state">{state}</p></div>'
                   f'<code>{digest}</code></li>' for name, state, digest in changes)
    pins = [('Packed UTC', build_time(current.data)), ('Manifest', current.digest)]
    if current.data.get('checked_text_sha256'):
        pins.append(('Article', current.data['checked_text_sha256']))
    if current.data.get('checked_parent_sha256'):
        pins.append(('Source check', current.data['checked_parent_sha256']))
    if current.data.get('piece_id'):
        pins.append(('Piece', str(current.data['piece_id'])))
    if DRAFT in files_by_path(current):
        pins.append(('Review draft', files_by_path(current)[DRAFT]['sha256']))
    meta = ''.join(f'<div class="pin"><dt class="label">{label}</dt><dd><code>{escape(v)}</code></dd></div>' for label, v in pins)
    return (f'<details><summary>Files and checksums</summary><dl>{meta}</dl>'
            f'<p class="note">SHA-256 identifies the exact bytes in each file. A match says nothing about editorial approval.</p>'
            f'<ul>{rows}</ul></details>')


def version_details(result):
    if not result.previous and not result.refused:
        return ''
    rows = ''.join(f'<li><div class="version"><time>{escape(build_time(v.data))}</time>'
                   f'<span class="label">{len(v.data["files"])} files · {v.digest[:12]}</span></div>'
                   f'<p class="saved" dir="auto">{escape(v.excerpt)}</p><p class="note">{escape(v.changes)}</p>'
                   f'<code>python3 scripts/post-pack/build.py --out "DIR" --restore {v.digest[:12]}</code>'
                   f'<code>{escape(v.name)}</code></li>'
                   for v in result.previous)
    note = ('<p>Some saved versions could not be verified. Keep those folders aside.</p>' if result.refused else '')
    how = ('<p>Check the saved text and affected files. Run the command from the repository root, replacing DIR with the output directory.</p>'
           '<p class="note">This replaces the local pack and keeps the displaced files separately. It leaves decisions unchanged.</p>'
           if rows else '<p>No verified restore point was found.</p>')
    return f'<details><summary>Recovery history ({len(result.previous)})</summary>{note}{how}<ul>{rows}</ul></details>'


def source_details(result):
    if result.evidence is None:
        return ''

    def position(note):
        location = note.location(result.current.article) if result.current else ''
        return f'<p class="note">{escape(location)}</p>' if location else ''

    rows = ''.join(f'<li>{position(note)}<p class="saved" dir="auto">{escape(note.sentence)}</p>'
                   f'<p class="label">{escape(note.label)}</p><p class="passage" dir="auto">{escape(note.passage)}</p>'
                   f'<p class="note" dir="auto">{escape(note.source)}</p></li>' for note in result.evidence)
    scope = ('Saved sources apply to the packed article only. Check the complete, current record in Control Center.'
             if rows else 'No source excerpts. Read the full fact record in Control Center.')
    if any(note.claims for note in result.evidence):
        scope += ' Count from 1 in the saved claims and receipts. Some claims can lack excerpts.'
    return (f'<details><summary>Sources for the packed text ({len(result.evidence)})</summary>'
            f'<p class="note">{scope}</p><ul>{rows}</ul></details>')


def render(result):
    title, reason, action = result.message()
    current = result.current
    heading = 'On hold' if result.status == 1 else 'Edit on hold' if result.changed and result.compared else 'Check needed' if result.status == 2 else 'Checksums match'
    subject = current.data.get('headline') if current else None
    subject = subject if isinstance(subject, str) and subject.strip() else result.folder.name
    focus, comparison = '', ''
    if result.changed:
        before, after = difference(result.before, result.after)
        old, new = ('Packed article', 'Proposed edit') if result.compared else ('Previous pack', 'Current pack')
        focus = f'<div class="focus"><p class="label">{new}</p>{quote(after)}</div>'
        comparison = f'''<details><summary>Compare the two versions</summary>
        <div class="compare"><div class="before"><p class="label">{old}</p>{quote(before)}</div>
        <div><p class="label">{new}</p>{quote(after)}</div></div>
        <p class="note">The excerpts show the first change. Check the full articles before use.</p>
        {passage_details(result, old, new)}</details>'''
    count = len(current.data['files']) if current else 0
    when = date.fromisoformat(current.data['packed_on']).strftime('%d %b %Y').lstrip('0') if current else ''
    local = (f'{count} files verified. Packed {when} UTC.' if current
             else 'No current pack verified. Leave these files out of delivery.')
    if current and result.changed:
        affected = result.affected()
        if affected:
            local += f' Recheck the {affected}.'
    if current and result.previous:
        local += ' ' + result.file_summary()
    reused = ''
    if result.reused:
        items = ''.join(f'<li>{escape(name)}</li>' for name in result.reused)
        reused = f'<section class="next"><h2 class="label">Reused work</h2><ul>{items}</ul></section>'
    warning = f'<p>{escape(result.warning)}</p>' if result.warning and result.warning != reason else ''
    unfinished = ''
    if result.interrupted:
        notes = ''.join(f'<li>{escape(note)}</li>' for note in result.interrupted)
        unfinished = f'<section class="next"><h2 class="label">Unfinished work</h2><ul>{notes}</ul></section>'
    covers = cover_details(result)
    css = stylesheet(look_of(result.folder))
    images = ''
    if 'class="sources"' in covers:
        css += CARD_STYLE
    if 'data:image/png;base64,' in covers:
        css += Path(__file__).with_name('pack_cover.css').read_text(encoding='utf-8')
        images = ' img-src data:;'
    return f'''<!doctype html>
<html lang="en"><head>
<meta charset="utf-8">{PRIVATE_MARKER}<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none';{images} font-src data:; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>{escape(title)} · Content Engine</title><style>{css}</style></head>
<body class="{'hold' if result.status else 'verified'}"><main>
<header><p>Content Engine</p><p class="status">{heading}</p></header>
<p class="scope">{'Synthetic rehearsal.' if result.rehearsal else 'Local review only.'} Approval and publication unchecked.</p>
<p class="label"><bdi>{escape(subject)}</bdi></p><h1>{escape(title)}</h1>
{focus}<p>{escape(reason)}</p>{warning}
<section class="next"><h2 class="label">Next step</h2><p>{escape(action)}</p></section>{covers}
{unfinished}{reused}{mention_details(result)}
<section class="next"><h2 class="label">Local pack</h2><p>{escape(local)}</p></section>
{comparison}{source_details(result)}{file_details(result)}{version_details(result)}
<details><summary>Which decisions still apply?</summary>
<p>Keep the idea choice and the original decision record. Revisit the narrative if the story changed.
A revised script needs its own review. Check each caption, image and slide against the article.</p>
<p>Only the editor’s publish press can approve the exact files and channel copy. A post link from Growth or a manual live record is separate evidence.</p></details>
<footer><p>Local review</p><p>Nothing sent</p></footer>
</main></body></html>
'''


def private_path(target, exclude):
    """Keep local diagnostics outside the deliverables and any earlier versions."""
    path = Path(target).absolute()
    parent = path.parent.resolve()
    if path.suffix.lower() != '.html' or not parent.is_dir():
        raise PackError('Choose a new .html file in an existing private folder.')
    if any(parent.is_relative_to(root.resolve()) for root in exclude) or any(
            (p / MANIFEST).exists() or (p / ARCHIVED).exists()
            or p.name.startswith(('.previous-', '.building-', '.restoring-')) for p in (parent, *parent.parents)):
        raise PackError('Save the private review outside every pack and its history.')
    if path.exists() or is_link(path):
        raise PackError('This report path is already in use. Choose a new .html name.')
    return path


def write_report(result, target):
    """Never overwrite an existing file, or put private excerpts in a deliverable pack."""
    path = private_path(target, [result.folder])
    return write_private_html(path, render(result))


def write_private_html(path, document):
    html = document.encode('utf-8')
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        raise PackError('This report path is already in use. Choose a new .html name.')
    try:
        with os.fdopen(fd, 'wb') as handle:
            handle.write(html)
    except BaseException:
        path.unlink(missing_ok=True)
        raise
    return path
