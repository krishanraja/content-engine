#!/usr/bin/env python3
"""saturday_note: the Saturday Note that points at the weekly edition, made in content-engine's Notes production.

Ruling (Krish, 2026-11-26): content-engine makes every asset, Substack Notes words and images included; Growth only
schedules it in Buffer. Until now this Note had no maker. One Note each Saturday, signed by Krish like every Note (his
own Substack account, never his name in the text), words plus an optional image, and two tagged links per the edition
contract (the shared edition-contract.md; growth PR 144 engine/route.py), because Growth's subscribe gate refuses a
Note whose only link is the edition's:

    Read the week: <subscribe_links.edition_url(<Saturday>, 'note')>     credited to the newsletter, place note
    Subscribe: <subscribe_links.subscribe_url('substack-notes', <slot>)> the channel's own link

    python3 scripts/post-pack/saturday_note.py brief --saturday YYYY-MM-DD [--edition edition.draft.json] --out DIR
    python3 scripts/post-pack/saturday_note.py make --saturday YYYY-MM-DD --words WORDS.txt [--edition FILE]
                                              [--edition-url https://home.makeyourmindup.ai/p/...] [--image FILE] --out DIR

`make` checks the words (length, copy lint, the captions step's own rules, Control Center's voice check), adds the two
links and writes DIR/saturday-note.json, filed beside the edition's draft (config/saturday-note.json `filed`). Exit 0
made, 1 refused, 2 not checked (the voice check could not be asked: it holds, never a pass). Nothing here posts.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import asset_routes  # noqa: E402
import channel_captions  # noqa: E402
import copy_lint  # noqa: E402
import subscribe_links  # noqa: E402
import voice_gate  # noqa: E402

CONFIG = ROOT / 'config' / 'saturday-note.json'
WORD = re.compile(r"[A-Za-z0-9À-ɏ]+(?:['’.,-][A-Za-z0-9À-ɏ]+)*")


class Refused(Exception):
    def __init__(self, reasons, code=1):
        super().__init__('; '.join(reasons))
        self.reasons, self.code = list(reasons), code


def config():
    return json.loads(CONFIG.read_text(encoding='utf-8'))


def saturday_of(text):
    day = dt.date.fromisoformat(str(text))
    if day.weekday() != 5:
        raise Refused([f'{text} is a {day.strftime("%A")}: the Note goes out on the edition\'s Saturday'])
    return day


def edition_facts(edition):
    """What the writer is shown of the edition: its subject, opener and piece titles (content-engine-edition/2)."""
    if not isinstance(edition, dict):
        return []
    out = []
    if edition.get('subject'):
        out.append('The edition\'s subject: ' + str(edition['subject']))
    for s in edition.get('sections') or []:
        if isinstance(s, dict) and s.get('kind') == 'opener' and s.get('text'):
            out.append('Its opener: ' + str(s['text']))
        if isinstance(s, dict) and s.get('kind') == 'piece' and s.get('title'):
            out.append(f'{s.get("label") or "A piece"}: {s["title"]}')
    return out


def brief(saturday, edition=None, cfg=None):
    cfg = cfg or config()
    w = cfg['writer']
    lines = [w['head'], 'Its reader: ' + channel_captions.reader_line() + '.', 'The edition goes out on ' + saturday.isoformat() + '.', '']
    lines += [r.format(**cfg['words']) for r in w['rules']]
    facts = edition_facts(edition)
    lines += [''] + (facts or ['(No edition draft was given: ask for it before writing.)'])
    return '\n'.join(lines) + '\n'


def word_count(text):
    return len(WORD.findall(text))


def words_findings(words, cfg):
    out = []
    n = word_count(words)
    if not cfg['words']['min'] <= n <= cfg['words']['max']:
        out.append(f'the Note is {n} words; it is {cfg["words"]["min"]} to {cfg["words"]["max"]}')
    out += [f'copy lint {h["id"]} ("{h["match"]}")' for h in copy_lint.copy_lint(words, 'channel_copy')]
    out += channel_captions.own_findings(words, channel_captions.config())
    return out


def links(saturday, slot, edition_url=None):
    """{'read_the_week', 'subscribe'}: the edition link at place note and the channel's own subscribe link."""
    return {'read_the_week': subscribe_links.edition_url(saturday, 'note', edition_url),
            'subscribe': subscribe_links.subscribe_url('substack-notes', subscribe_links.content_of(slot))}


def image_refusal(cfg):
    """None when the Library makes a Notes image, else why an image is refused (the Note goes as words only)."""
    routes = asset_routes.load()
    try:
        row = asset_routes.kind_row(routes, cfg['image']['asset_kind'])
    except asset_routes.Refused as r:
        return str(r)
    if row['status'] != 'route':
        return cfg['image']['rule'] + ' ' + row.get('gap', '')
    return asset_routes.library_present(routes, row['command'])


def not_the_library_card(image, cfg, saturday=None):
    """None when the image is the card scripts/library/make_piece.py made from the Notes template for a piece of this
    edition's week, else why not. make_piece.py writes card/<template>.png beside library-pack.json and
    library-receipt.json. The receipt names the pack by its bytes and the card by its bytes, so the picture is taken
    only when all of these hold: it has the card's name and folder; the pack fills the Notes template; the receipt is
    for that very pack and for these very bytes; the picture opens at the template's own size; and the pack's piece is
    dated inside the week the edition covers, Monday to Saturday. A card made for another week, a picture swapped in
    after the run and a hand-made picture under the card's name are each refused.

    This shows the picture is the one a make_piece.py run recorded. It cannot show that a receipt was not written by
    hand to match a picture; the review of the Note before it is scheduled is what catches that."""
    template = cfg['image']['library_template']
    image = Path(image)
    folder = image.parent.parent
    how = f'python scripts/library/make_piece.py <piece> --card {template} --look v5 --out <folder> (the Note is a piece of its own: give it its own folder and cover-facts.json)'

    def refused(why):
        return f'{cfg["image"]["rule"]} {image.name} is not that card: {why} Give card/{template}.png from {how}.'

    def read(name):
        try:
            data = (folder / name).read_bytes()
            return data, json.loads(data.decode('utf-8'))
        except (OSError, ValueError):
            return None, None

    pack_bytes, pack = read('library-pack.json')
    piece = pack.get('piece') if isinstance(pack, dict) else None
    if (image.name != f'{template}.png' or image.parent.name != 'card' or not isinstance(piece, dict)
            or piece.get('set') != f'card:{template}'):
        return refused(f'it is not card/{template}.png beside a library-pack.json that fills {template}.')
    _, receipt = read('library-receipt.json')
    if not isinstance(receipt, dict) or receipt.get('set') != f'card:{template}':
        return refused('no library-receipt.json beside its pack records it, so nothing shows a make_piece.py run wrote it.')
    if (receipt.get('pack') or {}).get('sha256') != hashlib.sha256(pack_bytes).hexdigest():
        return refused('its library-receipt.json is for another pack than the library-pack.json beside it.')
    try:
        data = image.read_bytes()
    except OSError as error:
        return refused(f'it could not be read ({error}).')
    rows = [row for row in receipt.get('files') or [] if isinstance(row, dict) and row.get('file') == f'card/{template}.png']
    if len(rows) != 1 or rows[0].get('sha256') != hashlib.sha256(data).hexdigest():
        return refused('its bytes are not the ones library-receipt.json recorded, so the picture was changed or replaced after the run.')
    size = card_size(template)
    try:
        from PIL import Image
        import io
        with Image.open(io.BytesIO(data)) as picture:
            drawn = (picture.format, picture.size)
    except Exception:  # not a picture at all
        drawn = (None, None)
    if drawn[0] != 'PNG' or (size and drawn[1] != size):
        return refused(f'it is not a PNG picture of the template\'s own size ({size[0]} x {size[1]}).' if size
                       else 'it is not a PNG picture.')
    if saturday is not None:
        try:
            day = dt.date.fromisoformat(str(piece.get('date')))
        except ValueError:
            day = None
        monday = saturday - dt.timedelta(days=5)
        if day is None or not monday <= day <= saturday:
            return refused(f'its pack is for a piece dated {piece.get("date") or "no day at all"}, and this Note is for the week of '
                           f'{monday.isoformat()} to {saturday.isoformat()}.')
    return None


def card_size(template):
    """(width, height) of a Library template from the registry, or None where the Library is not on the checkout."""
    try:
        registry = json.loads((ROOT / asset_routes.load()['library']['registry']).read_text(encoding='utf-8'))
    except (OSError, ValueError, KeyError):
        return None
    for item in registry.get('items') or []:
        if item.get('id') == template:
            return (item['width'], item['height'])
    return None


def make(saturday, words, edition=None, edition_url=None, image=None, voice_call=None, voice_key=None, cfg=None):
    """The Note's record, or Refused."""
    cfg = cfg or config()
    words = (words or '').strip()
    bad = words_findings(words, cfg)
    if image is not None:
        why = image_refusal(cfg) or not_the_library_card(image, cfg, saturday)
        if why:
            bad.append('the image: ' + why.strip())
        # A picture in the News Bill look goes with the Note only when a named reader has answered its cards.
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'covers'))
        import bill_cards
        held = bill_cards.refusal([(Path(image).name, Path(image))])
        if held:
            bad.append(held)
    if bad:
        raise Refused(bad)
    checked, found = voice_gate.check(words, voice_gate.MANIFEST_CHANNEL[cfg['channel']], voice_call, voice_key)
    if found:
        raise Refused([f'voice {m}' for m in found])
    if not checked:
        raise Refused(['the voice check could not be asked (Control Center); the Note holds'], code=2)
    slot = cfg['slot'].format(saturday=saturday.isoformat())
    lk = links(saturday, slot, edition_url)
    lines = subscribe_links.config()['lines']
    text = words + '\n\n' + lines['read_the_week'].format(url=lk['read_the_week']) + '\n' + lines['subscribe'].format(url=lk['subscribe'])
    image_row = None
    if image is not None:
        data = Path(image).read_bytes()
        pack_bytes = (Path(image).parent.parent / 'library-pack.json').read_bytes()
        image_row = {'file': Path(image).name, 'sha256': hashlib.sha256(data).hexdigest(), 'template': cfg['image']['library_template'],
                     # Which make_piece.py run the card came from: its pack, by its bytes, and the day of its piece.
                     'pack_sha256': hashlib.sha256(pack_bytes).hexdigest(),
                     'piece_date': json.loads(pack_bytes.decode('utf-8'))['piece'].get('date')}
    week_of = saturday - dt.timedelta(days=5)
    record = {'schema': cfg['schema'], 'saturday': saturday.isoformat(), 'week_of': week_of.isoformat(),
              'channel': cfg['channel'], 'place': cfg['place'], 'account': cfg['account'], 'signed': cfg['signed'],
              'slot': slot, 'words': words, 'links': lk, 'text': text, 'image': image_row,
              'edition_sha256': hashlib.sha256(json.dumps(edition, sort_keys=True).encode('utf-8')).hexdigest() if edition else None,
              'checks': ['length', 'copy_lint', 'own_rules', 'voice', 'two_links'],
              'made_by': 'content-engine', 'posted_by': 'growth-makeyourmindup, which schedules it in Buffer',
              'manifest_channel': {cfg['channel']: {'words': text, 'alt_text': None, 'assets': [image_row['file']] if image_row else []}}}
    return record


def main(argv=None, voice_call=None, voice_key=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    sub = ap.add_subparsers(dest='cmd', required=True)
    b = sub.add_parser('brief')
    b.add_argument('--saturday', required=True)
    b.add_argument('--edition', type=Path)
    b.add_argument('--out', required=True, type=Path)
    m = sub.add_parser('make')
    m.add_argument('--saturday', required=True)
    m.add_argument('--words', required=True, type=Path)
    m.add_argument('--edition', type=Path)
    m.add_argument('--edition-url')
    m.add_argument('--image', type=Path)
    m.add_argument('--out', required=True, type=Path)
    a = ap.parse_args(argv)
    try:
        saturday = saturday_of(a.saturday)
        edition = json.loads(a.edition.read_text(encoding='utf-8')) if a.edition else None
        a.out.mkdir(parents=True, exist_ok=True)
        if a.cmd == 'brief':
            (a.out / 'note-brief.md').write_text(brief(saturday, edition), encoding='utf-8')
            print(a.out / 'note-brief.md')
            return 0
        record = make(saturday, a.words.read_text(encoding='utf-8'), edition, a.edition_url, a.image, voice_call, voice_key)
    except (Refused, ValueError) as e:
        reasons, code = (e.reasons, e.code) if isinstance(e, Refused) else ([str(e)], 1)
        for r in reasons:
            print(('NOT CHECKED  ' if code == 2 else 'REFUSED  ') + r)
        return code
    path = a.out / 'saturday-note.json'
    data = (json.dumps(record, indent=1, ensure_ascii=False) + '\n').encode('utf-8')
    path.write_bytes(data)
    print(f'{path}  sha256 {hashlib.sha256(data).hexdigest()}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
