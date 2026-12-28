"""Save an offline copy of the actual layout inspection, including a held run. No maker receipt."""
import base64
import hashlib
from html import escape
from pathlib import Path
import re
import sys

import carousel_format
import carousel_layout

sys.path.insert(0, str(Path(__file__).resolve().parent / 'post-pack'))
from pack_review import PRIVATE_MARKER, private_path, stylesheet, write_private_html  # noqa: E402

IMAGE_LIMIT = 8 * 1024 * 1024


def check_sources(paths, deck):
    """Bound a standalone review before reading images into memory or running the detector."""
    if carousel_format.drawn_problems(paths, deck=deck):
        raise ValueError('Give every slide once in deck order.')
    for i, path in enumerate(map(Path, paths), 1):
        if not path.is_file() or not 0 < path.stat().st_size <= IMAGE_LIMIT:
            raise ValueError(f'Card {i} needs a PNG of at most 8 MiB.')


def destination(target, exclude):
    try:
        return private_path(target, exclude)
    except ValueError as exc:
        raise ValueError(f'{exc} Keep the layout report outside the slide folder.') from exc


def picture(path, digest, card, number, margin):
    # Bind the pixels shown to the same candidate measured before any installation.
    with path.open('rb') as source:
        raw = source.read(IMAGE_LIMIT + 1)
    if (len(raw) > IMAGE_LIMIT or not raw.startswith(b'\x89PNG\r\n\x1a\n')
            or hashlib.sha256(raw).hexdigest() != digest):
        raise ValueError(f'Card {number} changed or is not a PNG of at most 8 MiB. Check the set again.')
    width, height = card['size']
    guides = ''
    if number > 1:
        guides = f'<span class="margin" style="inset:{100 * margin / height}% {100 * margin / width}%"></span>'
        guides += '<span class="axis"></span>'
    return f'''<div class="proof"><img alt="Card {number} as drawn" width="{width}" height="{height}"
      src="data:image/png;base64,{base64.b64encode(raw).decode('ascii')}">{guides}</div>'''


def section(number, slide, image, card, issues, digest, sources=''):
    lines = [escape(str(v['words'])) for v in slide['text'].values() if isinstance(v, dict) and v.get('words')]
    findings = ''.join(f'<li>{escape(issue)}</li>' for issue in issues)
    summary = f'<ul>{findings}</ul>' if findings else '<p>No layout findings for this card.</p>'
    stats = f'Largest detected headline · {card["headline_px"]} px' if card['headline_px'] else 'No headline detected'
    if number > 1:
        stats += f'<br>Picture · {card["picture_pct"]}%<br>Empty rows · {card["empty_rows_pct"]}%'
        if card['smallest_body_ink_px'] is not None:
            stats += f'<br>Smallest body type · {card["smallest_body_ink_px"]} px of ink'
    return f'''<section class="card" id="card-{number}" tabindex="-1" aria-labelledby="name-{number}">
<h2 id="name-{number}">Card {number} <span class="label">{escape(slide["template"])}</span></h2>
<div class="spread"><div class="canvas">{image}</div>
<div><h3 class="label">Deck text</h3><p class="copy">{'<br>'.join(lines)}</p>
{sources}<h3 class="label">Layout check</h3>{summary}
<details><summary>Measurements and file</summary><p>{stats}</p>
<p class="note">Image SHA-256<code>{digest}</code></p></details>
<a class="return" href="#overview">Back to overview</a></div></div></section>'''


def save(target, paths, deck, result, cards, issues, *, exclude=()):
    paths = [Path(p) for p in paths]
    path = destination(target, [*exclude, *(p.parent for p in paths)])
    if (carousel_format.drawn_problems(paths, deck=deck) or len(cards) != len(paths)
            or len(result['slides']) != len(paths) or any(c['size'] != [1080, 1350] for c in cards)):
        raise ValueError('A report needs the whole deck and its 1080 × 1350 PNGs in slide order.')
    margin = carousel_layout.safe_box()[0]
    groups = {i: [] for i in range(1, len(paths) + 1)}
    general = []
    for issue in issues:
        match = re.fullmatch(r'card (\d+): (.+)', issue, re.S)
        if match and int(match[1]) in groups:
            groups[int(match[1])].append(match[2])
        else:
            general.append(f'<p>{escape(issue)}</p>')
    look = carousel_format.look_of(carousel_format.rules(), deck['set'])[1]
    held, answers, own = [], [], Path(__file__).with_name('carousel_review.css').read_text(encoding='utf-8')
    if look == 'news-bill':
        # Each figure, quote and picture beside its source, as a named reader has to compare it (scripts/covers/bill_cards.py).
        sys.path.insert(0, str(Path(__file__).resolve().parent / 'covers'))
        import bill_cards
        homes = [Path(p) for p in exclude] or [paths[0].parent, paths[0].parent.parent]
        held = result.get('cards') or [one for home in homes for one in bill_cards.cards_of(home)]
        answers = [row for home in homes for row in bill_cards.answers_of(home)]
        own += bill_cards.STYLE
    sections, links, shown = [], [], set()
    for i, (source, slide, file, card) in enumerate(zip(paths, deck['slides'], result['slides'], cards), 1):
        digest = file['sha256']
        image = picture(source, digest, card, i, margin)
        mine = [one for one in held if one['id'] not in shown and any(row['sha256'] == digest for row in one['files'])]
        shown |= {one['id'] for one in mine}   # each card once, beside the first slide it is on: it lists the others
        sections.append(section(i, slide, image, card, groups[i], digest, bill_cards.as_html(mine, answers) if mine else ''))
        count = len(groups[i])
        suffix = f' · {count} finding{"s" if count != 1 else ""}' if count else ''
        links.append(f'<a href="#card-{i}">Card {i}{suffix}</a>')
    heading = (f'{len(issues)} layout finding{"s" if len(issues) != 1 else ""}' if issues
               else f'Review all {len(cards)} cards')
    action = ('Compare the affected lines with the deck. If a fixed template causes the issue, give this report to the Library maintainer.'
              if issues else 'Read each card at phone size. Check the source, the order and every word against the deck.')
    # A carousel made in the News Bill is reviewed in it: its set names the look (config/carousel-format.json looks).
    css = stylesheet(look or 'v5', own)
    document = f'''<!doctype html><html lang="en"><head><meta charset="utf-8">{PRIVATE_MARKER}
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; font-src data:; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>{heading} · Carousel review</title><style>{css}</style></head>
<body class="{'hold' if issues else 'review'}"><main>
<header id="overview" tabindex="-1"><p>Content Engine · Carousel</p>
<p class="status">{'On hold' if issues else 'Review only'}</p></header>
<p class="scope">Private layout review. Library locks, repeat checks, approval and publication are outside this report.</p>
<p class="label">{escape(deck['set'])} · {len(cards)} cards</p>
<h1>{heading}</h1><p>{action}</p>{''.join(general)}
<nav aria-label="Jump to card">{''.join(links)}</nav>
<div class="controls"><label><input type="checkbox" id="guides">Show margins and centre line</label>
<label><input type="checkbox" id="larger">Enlarge cards</label></div>
<p class="note">The guides show the {margin} px inset after the cover. The detector can read a logo or a table as type.
The words beside each card come from the deck. Check what the image actually shows.</p>
{''.join(sections)}
<footer><p>Deck SHA-256<code>{escape(result['deck_sha256'])}</code></p></footer></main></body></html>'''
    return write_private_html(path, document)
