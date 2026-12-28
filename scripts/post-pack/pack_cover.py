"""Scriptless previews of a checked cover set. No image processing or external resources at review time."""
import base64
import hashlib
from html import escape
import json
from pathlib import Path
import struct
import sys

import library
from pack_integrity import CHANNEL_NAMES, preview_bytes


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'covers'))
import bill_cards  # noqa: E402
import cover_outputs  # noqa: E402

CARD_STYLE = bill_cards.STYLE


def _sources(current, data):
    """A News Bill set's cards, each beside the picture that prints it, with who answered. Nothing for any other look."""
    if data.get('look') != bill_cards.LOOK:
        return ''
    try:
        rows = json.loads(preview_bytes(current, f'{library.COVERS}/{bill_cards.ANSWERS}', 1024 * 1024)).get('answers')
    except (OSError, AttributeError, KeyError, StopIteration, TypeError, ValueError, RuntimeError):
        rows = []
    cards = {bill_cards.identity(one): {**one, 'id': bill_cards.identity(one)} for one in data.get('cards') or []}
    out = []
    for fmt, label in (('substack', 'Substack cover'), ('vertical', 'Vertical cover')):
        digest = next((row['sha256'] for row in data['files'] if row['format'] == fmt), None)
        mine = [one for one in cards.values() if any(row['sha256'] == digest for row in one['files'])]
        if mine:
            out.append(f'<div class="frame">{_image(current, data, fmt, label)}</div>{bill_cards.as_html(mine, rows)}')
            cards = {key: one for key, one in cards.items() if one not in mine}
    out.append(bill_cards.as_html(list(cards.values()), rows))
    return f'<details class="compared" open><summary>Compare with the sources</summary>{"".join(out)}</details>'


def _image(current, data, fmt, label):
    row, = (f for f in data['files'] if f['format'] == fmt)
    digest = row['sha256']
    name = next(f['path'] for f in current.data['files'] if f['sha256'] == digest)
    raw = preview_bytes(current, name, 8 * 1024 * 1024)
    width, height = cover_outputs.outputs(data.get('look'))['substack'][1] if fmt == 'substack' else (1080, 1920)
    kind = 'jpeg' if fmt == 'tall' else 'png'
    signature = b'\xff\xd8\xff' if kind == 'jpeg' else b'\x89PNG\r\n\x1a\n' + struct.pack('>I4sII', 13, b'IHDR', width, height)
    if not raw or not raw.startswith(signature):
        raise ValueError('Unreadable preview')
    key = 'cover' if fmt == 'substack' else 'thumbnails'
    title = row.get('headline', {}).get('words') or data.get('inputs', {}).get(key, '')
    title = ' '.join(title) if isinstance(title, list) else str(title)
    encoded = base64.b64encode(raw).decode('ascii')
    return f'<img width="{width}" height="{height}" alt="{label}. {escape(title)}" src="data:image/{kind};base64,{encoded}">'


def _tall(current, data):
    summary = current.data['cover_checks']
    if 'channel_hits' not in summary:
        return ''
    raw = (library.ROOT / 'config/channel-safe-zones.json').read_bytes()
    if hashlib.sha256(raw).hexdigest() != summary['zones_sha256']:
        return '<p>Channel guides have changed. Run the channel checks again with the current guide.</p>'
    table = json.loads(raw)
    width, height = table['canvas']
    tall = _image(current, data, 'tall', 'Tall thumbnail')
    vertical = _image(current, data, 'vertical', 'Vertical cover')
    buttons, masks = [], []
    for key, label in [('full', 'Full image'), *CHANNEL_NAMES.items()]:
        checked = ' checked' if key == 'instagram_grid' else ''
        buttons.append(f'<label><input type="radio" name="platform" value="{key}"{checked}>{label}</label>')
        if key in ('full', 'instagram_grid'):
            continue
        for zone in table['channels'][key]['zones']:
            x, y, w, h = zone['box']
            style = f'left:{100*x/width}%;top:{100*y/height}%;width:{100*w/width}%;height:{100*h/height}%'
            masks.append(f'<span class="zone {key}" style="{style}"></span>')
    def caption(name, key):
        count = summary['channel_hits'][key]
        result = 'Text scan unavailable' if count is None else (
            'No text overlaps detected' if count == 0 else f'{count} possible text overlap{"s" if count != 1 else ""}')
        return f'<p class="note {key}">{name} · {result}</p>'

    return f'''<details class="channels"><summary>Check the tall images</summary>
<p>Grid shows the middle 3:4. Profile shows the account row when a viewer opens a Reel from a profile.
Shading marks where controls or captions can hide the picture. Check graphics by eye, even with zero
text overlaps. A panel edge can cross a guide while the words remain clear. Positions vary by device.</p>
<fieldset><legend class="label">Channel view</legend>
<div class="views">{''.join(buttons)}</div>
<label><input type="checkbox" name="vertical">Show vertical cover</label>
{caption('Tall thumbnail', 'tall')}{caption('Vertical cover', 'vertical')}
<div class="phone">{tall}{vertical}{''.join(masks)}</div></fieldset></details>'''


def cover_details(result):
    notes = result.cover_notes()
    if not result.current or 'cover_checks' not in result.current.data:
        return ''
    info = ''
    if notes:
        lines = ''.join(f'<li>{escape(note)}</li>' for note in notes)
        info = f'<section class="next"><h2 class="label">Check the covers</h2><ul>{lines}</ul></section>'
    try:
        saved = preview_bytes(result.current, f'{library.COVERS}/covers.json', 1024 * 1024)
        data = json.loads(saved)
        image = _image(result.current, data, 'substack', 'Substack cover')
        tall = _tall(result.current, data)
        sources = _sources(result.current, data)
    except (OSError, AttributeError, KeyError, StopIteration, TypeError, ValueError, RuntimeError):
        return info + '<p class="note">Preview unavailable. Inspect the original images and check the pack again.</p>'
    return info + f'''<details class="crop"><summary>Compare the Substack crop</summary>
<p>The original is 1,200 × 630 pixels. A centred 3:2 crop keeps the middle 945 pixels.
Check the headline, figures and source credit. The live feed may position them differently.</p>
<fieldset><legend class="label">Cover view</legend><div class="views">
<label><input type="radio" name="view" value="full">Full image</label>
<label><input type="radio" name="view" value="edges" checked>Edges</label>
<label><input type="radio" name="view" value="trim">3:2 crop</label>
</div><div class="frame">{image}</div></fieldset>
<p class="note">In the Edges view, shading marks the 127.5 pixels lost on each side. Use the arrow keys to change views.</p></details>{tall}{sources}'''
