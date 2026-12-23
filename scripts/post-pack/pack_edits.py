"""Link edited figures to their exact positions in a private comparison, without scripting."""
from collections import defaultdict
from dataclasses import dataclass
from difflib import SequenceMatcher
from html import escape
import re

# Keep the complete price, date, unit or signed change. Use the same pattern in the short excerpt.
FIGURE = re.compile(r'(?:[+−-]?[£$€¥₹]?[+−-]?\d+(?:[.,:/\u202f\xa0-]\d+)*(?:%|[kKmMbB]\b)?)')
TOKEN = re.compile(r'(?P<id>\b[A-Za-z]{1,12}-\d+\b)|(?P<number>' + FIGURE.pattern + r')|\w+|\S')
DATE = re.compile(r'\d{1,4}[-/]\d{1,2}[-/]\d{1,4}')


@dataclass(frozen=True)
class Place:
    number: int
    line: int
    start: int
    stop: int
    value: str

    @property
    def featured(self):
        return bool(DATE.fullmatch(self.value) or re.search('[£$€¥₹%]', self.value))


def differences(left, right, budget):
    """Trim the common ends first. Decline the entire index above the comparison budget."""
    start = 0
    while start < min(len(left), len(right)) and left[start] == right[start]:
        start += 1
    a, b = len(left), len(right)
    while min(a, b) > start and left[a - 1] == right[b - 1]:
        a -= 1
        b -= 1
    cost = (a - start) * (b - start)
    if cost > budget:
        return None
    changes = ([], [])
    for op, i, j, k, m in SequenceMatcher(None, left[start:a], right[start:b], autojunk=False).get_opcodes():
        if op != 'equal':
            changes[0].extend(range(start + i, start + j))
            changes[1].extend(range(start + k, start + m))
    return changes, budget - cost


def index(groups):
    """Index each side independently. An added number need not replace a number in the old version."""
    lengths = [len(text or '') for row in groups for text in row[1::2]]
    if len(groups) < 5 and max(lengths, default=0) < 800:
        return {}, ''
    large = 'This edit is too large for a figure index. Use Find in each full article and compare the lines below.'
    if sum(lengths) > 120_000:
        return {}, large
    places = defaultdict(list)
    budget, serial = 2_000_000, 0
    for group, row in enumerate(groups):
        texts = [text or '' for text in row[1::2]]
        matches = [list(TOKEN.finditer(text)) for text in texts]
        left, right = ([m[0] for m in side] for side in matches)
        diff = differences(left, right, budget)
        if diff is None:
            return {}, large
        changed, budget = diff
        for side in (0, 1):
            text, cursor, line = texts[side], 0, row[2 * side]
            for i in changed[side]:
                token = matches[side][i]
                if not token.lastgroup:
                    continue
                serial += 1
                if serial > 120 or len(token[0]) > 80:
                    return {}, large
                line += text.count('\n', cursor, token.start())
                cursor = token.start()
                places[group, side].append(Place(serial, line, cursor, token.end(), token[0]))
    return places, ''


def links(places, labels, featured):
    parts, count = [], 0
    for side, name in enumerate(labels):
        label = escape(name)
        items = []
        for (_, which), entries in places.items():
            if side != which:
                continue
            for p in entries:
                if p.featured == featured:
                    count += 1
                    items.append(f'<a id="jump-{p.number}" href="#figure-{p.number}" '
                                 f'aria-label="{label}, {escape(p.value)}, line {p.line}">'
                                 f'<bdi>{escape(p.value)}</bdi> <span>line {p.line}</span></a>')
        if items:
            parts.append(f'<div><p class="label">{label}</p><div class="targets">{"".join(items)}</div></div>')
    return ('<div class="values">' + ''.join(parts) + '</div>' if parts else ''), count


def navigation(places, labels, note):
    if note:
        return f'<p class="note">{note}</p>'
    if not places:
        return ''
    important, _ = links(places, labels, True)
    other, count = links(places, labels, False)
    if important and other:
        other = f'<details><summary>Other figures and IDs · {count}</summary>{other}</details>'
    return f'''<nav class="figures" aria-labelledby="jump-title">
<h3 id="jump-title">Jump to a changed figure</h3>
<p class="note">Choose a value to see its sentence. Select it again to come back. Each version has its own list.
Check the wording too. A number can stay the same while its meaning changes.</p>
{important}{other}</nav>'''


def annotated(text, entries, label):
    """Retain every character of the passage. Only position numbers enter fragment identifiers."""
    label = escape(label)
    parts = []
    end = 0
    for p in entries:
        parts.append(escape(text[end:p.start]))
        parts.append(f'<a class="figure" id="figure-{p.number}" href="#jump-{p.number}" tabindex="-1" '
                     f'aria-label="{escape(p.value)}, {label}, line {p.line}. Return to the figure list">'
                     f'{escape(p.value)}</a>')
        end = p.stop
    parts.append(escape(text[end:]))
    return ''.join(parts)
