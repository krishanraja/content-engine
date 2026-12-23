"""Point an editor to earlier quantities in rewritten copy. Never change a file or a decision."""
import json
import re
from dataclasses import dataclass
from html import escape
from pathlib import Path

import library
from pack_edits import TOKEN
from pack_integrity import DRAFT, PackError, preview_bytes

# Keep at most two words with the number. One soft wrap is common in subtitles.
_WORDS = re.compile(r'(?:(?:[ \t]{0,32}\n[ \t]{0,32}|[ \t]{1,32})[^\W\d_]{1,48}\b){1,2}')
_LIMIT = 256 * 1024
_MANUAL = 'Some text could not be compared. Check the original captions and channel copy by hand.'


@dataclass(frozen=True)
class Mention:
    wording: str
    article: str
    where: str
    line: int


def _quantities(text):
    """Full tokens only. Keep 42 rows separate from 42 distinct entries."""
    line, cursor = 1, 0
    for token in TOKEN.finditer(text):
        if token.lastgroup != 'number' or len(token[0]) > 48:
            continue
        words = _WORDS.match(text, token.end())
        if not words:
            continue
        line += text.count('\n', cursor, token.start())
        cursor = token.start()
        yield token[0], tuple(words[0].split()), line


def _changed(before, after):
    """Restrict reminders to wording where the number changed and the old count disappeared."""
    active = {}
    for number, words, _ in _quantities(after):
        key = tuple(w.casefold() for w in words)
        for n in range(1, len(key) + 1):
            active.setdefault(key[:n], {})[number] = ' '.join((number, *words[:n]))
    changed = {}
    for number, words, _ in _quantities(before):
        key = tuple(w.casefold() for w in words)
        if len(active.get(key, ())) == 1 and number not in active[key[:1]]:
            changed[number, key] = next(iter(active[key].values()))
    return changed


def _texts(name, raw):
    text = raw.decode('utf-8-sig').replace('\r\n', '\n').replace('\r', '\n')
    if name == DRAFT:
        # The complete draft was validated with the pack. Exclude asset IDs, links and QA metadata.
        for channel, entry in json.loads(text)['channels'].items():
            yield f'Channel text · {channel}', entry['words']
            if entry.get('title'):
                yield f'Channel title · {channel}', entry['title']
            for i, alt in enumerate(entry['alt_text'] or [], 1):
                yield f'Alt text {i} · {channel}', alt
    else:
        yield name, text


def earlier_quantities(current, before):
    """Check the latest different article against a bounded set of text in the current pack."""
    if max(len(before), len(current.article)) > _LIMIT:
        return [], _MANUAL
    changed = _changed(before, current.article)
    if not changed:
        return [], ''
    seen, found = set(), []
    budget, files, note = 4 * _LIMIT, 0, ''
    for row in current.data['files']:
        name = row['path']
        if name != DRAFT and not (name.startswith((library.VIDEO + '/', library.SOCIAL + '/'))
                                  and Path(name).suffix.lower() in ('.srt', '.vtt', '.txt', '.md')):
            continue
        if row['bytes'] > min(_LIMIT, budget):
            note = _MANUAL
            continue
        files += 1
        if files > 128:
            return found, _MANUAL
        budget -= row['bytes']
        try:
            raw = preview_bytes(current, name, _LIMIT)
            if raw is None:
                raise PackError('The text changed during review. Inspect the pack again.')
            for label, text in _texts(name, raw):
                for number, words, line in _quantities(text):
                    key = tuple(w.casefold() for w in words)
                    size = next((n for n in range(len(key), 0, -1) if (number, key[:n]) in changed), None)
                    if size is None:
                        continue
                    hit = Mention(' '.join((number, *words[:size])), changed[number, key[:size]], label, line)
                    if hit not in seen:
                        if len(found) >= 48:
                            return found, _MANUAL
                        found.append(hit)
                        seen.add(hit)
        except UnicodeError:
            note = _MANUAL
        except (OSError, RuntimeError) as error:
            raise PackError('A text file could not be read. Inspect the pack again.') from error
    return found, note


def mention_details(result):
    if not result.mentions and not result.mention_note:
        return ''
    groups = {}
    for hit in result.mentions:
        groups.setdefault((hit.wording, hit.article), []).append(hit)
    parts = []
    if groups:
        parts.append(f'<p>These files repeat wording from pack {escape(result.mention_version)}. '
                     'A quote or a comparison can be intentional. Read each line in context.</p>')
    for (earlier, current), hits in groups.items():
        rows = ''.join(f'<li><bdi>{escape(hit.where)}</bdi> · line {hit.line}</li>' for hit in hits)
        parts.append(f'<div class="wording"><p class="saved"><mark><bdi>{escape(earlier)}</bdi></mark></p>'
                     f'<p>The current article says “<bdi>{escape(current)}</bdi>”.</p>'
                     f'<ul class="note">{rows}</ul></div>')
    if result.mention_note:
        parts.append(f'<p class="note">{escape(result.mention_note)}</p>')
    label = 'Earlier wording' if groups else 'Manual check'
    return f'<section class="next"><h2 class="label">{label}</h2><div>{"".join(parts)}</div></section>'
