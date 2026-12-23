"""Private excerpts from a saved GET fact-check response. No fetch, decisions or writes."""
import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

from pack_edits import TOKEN
from pack_integrity import PackError


def _positions(article, sentence):
    """A line containing 124 rows cannot locate a claim beginning with 24 rows."""
    start = article.find(sentence)
    if start == -1 or not sentence:
        return
    # Both boundaries move forward. Repeated partial matches on one line must not rescan the line.
    offset = article.rfind('\n', 0, start) + 1
    starts = (t.start() for t in TOKEN.finditer(article, offset))
    ends = (t.end() for t in TOKEN.finditer(article, offset))
    left, right = -1, -1
    while start != -1:
        end = start + len(sentence)
        while left < start:
            left = next(starts, len(article))
        while right < end:
            right = next(ends, len(article))
        if left == start and right == end:
            yield start
        start = article.find(sentence, max(start + 1, left))


@dataclass(frozen=True)
class SourceNote:
    sentence: str
    label: str
    passage: str
    source: str
    claims: tuple[int, ...] = ()
    receipt: int | None = None

    def location(self, article):
        """One-based positions in the bound snapshot. Never guess which duplicate the writer meant."""
        if not self.claims:
            return ''  # The local exercise can also show calculations without an evidence ledger.
        label = 'Claim' if len(self.claims) == 1 else 'Claims'
        parts = [label + ' ' + ', '.join(map(str, self.claims))]
        if self.receipt is not None:
            parts.append(f'Receipt {self.receipt}')
        positions = _positions(article, self.sentence)
        start = next(positions, None)
        if start is None:
            parts.append('Check the wording in the packed article')
        elif next(positions, None) is not None:
            parts.append('This wording appears more than once')
        else:
            parts.append('Packed line ' + str(article.count('\n', 0, start) + 1))
        return ' · '.join(parts)


def _text(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError('missing words')
    return value.strip()


def _source(url, title=None):
    # Query strings and signed links do not belong in a portable report.
    # A source without a title can inherit its (sometimes truncated) URL.
    if title and re.search(r'(?i)https?:|//|[?&][^\s=]+=', _text(title)):
        if not url and re.match(r'(?i)^https?://', title.strip()):
            url = title.strip()
        title = None
    site = ''
    if url:
        parsed = urlsplit(_text(url))
        if (parsed.scheme not in ('http', 'https') or parsed.username is not None or not parsed.hostname
                or any(ch.isspace() for ch in parsed.netloc)):
            raise ValueError('invalid source')
        site = parsed.hostname
    return _text(' · '.join(part for part in (title, site) if part))


def _notes(record):
    """Only verbatim passages may be shown as quotes. Keep a web summary distinct."""
    claims = record['fact_check']['claims']
    proof = record['receipts']
    if not isinstance(claims, list) or not isinstance(proof, list):
        raise ValueError('missing claims or receipts')
    for position, item in enumerate(proof, 1):
        sentence, passage = _text(item['sentence']), _text(item['quote'])
        matches = tuple(n for n, c in enumerate(claims, 1)
                        if c['sentence'].strip() == sentence and c['verdict'] in ('verified', 'verified_on_file')
                        and c['on_file']['verdict'] == 'supported'
                        and passage in (p.strip() for p in _text(c['on_file']['quote']).split(' | ')))
        if not matches:
            raise ValueError('the receipt has no matching claim')
        source = item['source']
        yield SourceNote(sentence, 'Passage on file', passage, _source(source.get('url'), source.get('title')),
                         claims=matches, receipt=position)
    for n, claim in enumerate(claims, 1):
        if claim['verdict'] == 'verified_web':
            check = claim['independent']
            if check['verdict'] != 'supported':
                raise ValueError('missing independent evidence')
            yield SourceNote(_text(claim['sentence']), 'Web check summary', _text(check['evidence']), _source(check['url']),
                             claims=(n,))


def parent_sha256(pins, check, receipts):
    """Same UTF-8 JSON as articleEvidence in _checkedArticle.ts. Object order is immaterial."""
    citations = [[r['sentence'], r['quote'], r['source']['title'], r['source']['url']] for r in receipts]
    parts = [pins['text_sha256'], pins['sources_sha256'], check, citations]
    encoded = json.dumps(parts, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False)
    return hashlib.sha256(encoded.encode('utf-8')).hexdigest()


def read_evidence(path, pack):
    """A snapshot must identify this piece, this text and this particular run."""
    try:
        record = json.loads(Path(path).read_text(encoding='utf-8-sig'))
        pins = record['checked_article']
        if (record['ok'] is not True or record['gate']['ok'] is not True
                or not pack.get('piece_id') or record['piece_id'] != pack['piece_id']
                or not pack.get('checked_parent_sha256') or pins['parent_sha256'] != pack['checked_parent_sha256']
                or parent_sha256(pins, record['fact_check'], record['receipts']) != pack['checked_parent_sha256']
                or pins['text_sha256'] != pack['checked_text_sha256']):
            raise ValueError('different revision')
        notes = list(_notes(record))
        for note in notes:
            for text in (note.sentence, note.passage, note.source):
                text.encode('utf-8')
        return notes
    except (OSError, AttributeError, KeyError, TypeError, ValueError, RecursionError):
        raise PackError('The saved evidence does not identify this checked article, or its source records are incomplete.') from None
