#!/usr/bin/env python3
"""Which look an asset takes: the one resolver for covers, carousels, cards and ve.

The looks and the default live in config/look.json. The default is the News Bill since 28 December 2026 (Ruling, Krish,
2026-12-28: "put everything live"). A piece made or signed before that day stays v5. One piece is drawn in one look, so
the choice belongs to the piece: its cover-facts.json holds it as `"look"`, and every maker reads it there.

The order, first that answers:
  1. the look asked for by name (`--look news-bill`, `--look v5`, or its alias `legacy`);
  2. the look the piece itself states: `look` in its cover-facts.json, or its creative-direction.json beside it
     (`style.look`; a spec that names none was written before looks existed, or is drawn by quick-edit, so it is v5);
  3. the look a receipt in the output folder records (covers.json, carousel-receipt.json); one that names no look is v5;
  4. the piece's own date: a piece dated before the switch (config/look.json `before`) is v5;
  5. the default in config/look.json.

    python3 scripts/look.py                                     the default look
    python3 scripts/look.py --look news-bill                    check a name, print it
    python3 scripts/look.py covers.json spec.json               the look those records give
    python3 scripts/look.py --piece docs/plans/<day>            the look this piece is drawn in
    python3 scripts/look.py --piece docs/plans/<day> --look v5  draw the whole piece in v5: written in its cover-facts.json
A name nobody registered, two records that disagree, or a record that cannot be read is refused (exit 2): a guess
here would draw one piece in two looks. A maker asked for another look than the piece states is refused too, with the
command above, which moves the whole piece.
"""
import argparse
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / 'config/look.json'
FACTS, SPEC = 'cover-facts.json', 'creative-direction.json'
DAY = r'\d{4}-\d\d-\d\d'
# What a maker's refusal says when only v5 can draw what is asked. A command that prints it adds the exact command (way_to).
NEEDS_V5 = 'Draw the whole piece in v5.'


class LookError(ValueError):
    """The look cannot be decided. The message says which record or name to fix."""


def config(path=None):
    data = json.loads(Path(path or CONFIG).read_text(encoding='utf-8'))
    looks = data.get('looks')
    if not isinstance(looks, dict) or data.get('default') not in looks:
        raise LookError('config/look.json must name a default that is one of its looks.')
    before = data.get('before')
    if before is not None and (not isinstance(before, dict) or before.get('look') not in looks or not re.fullmatch(DAY, str(before.get('day')))):
        raise LookError('config/look.json: before names a day (2026-12-28) and one of its looks.')
    return data


def names(path=None):
    return tuple(config(path)['looks'])


def canonical(name, path=None):
    """The registered look a name or alias means."""
    if not isinstance(name, str) or not name.strip():
        raise LookError('A look must be named.')
    wanted = name.strip().lower()
    for look, row in config(path)['looks'].items():
        if wanted == look or wanted in row.get('aliases', []):
            return look
    raise LookError(f'Unknown look {name!r}. The looks are: {", ".join(names(path))}.')


def recorded(record):
    """The look one receipt or spec carries: its name, or None when it carries none."""
    if not isinstance(record, dict):
        raise LookError('A receipt or spec must be a JSON object.')
    style = record.get('style')
    for value in (record.get('look'), style.get('look') if isinstance(style, dict) else None):
        if value is not None:
            return value
    return None


def _read(file, what):
    try:
        data = json.loads(file.read_text(encoding='utf-8-sig'))
    except (OSError, ValueError, RecursionError) as exc:
        raise LookError(f'{what} cannot be read, so its look is unknown. {"Render it again" if what.endswith("receipt.json") or what == "covers.json" else "Mend it"} or name the look.') from exc
    if not isinstance(data, dict):
        raise LookError(f'{what} must hold one JSON object.')
    return data


def facts_file(piece):
    """A piece's cover-facts.json: `piece` is its folder or the file itself. None when it is not written yet."""
    file = Path(piece)
    file = file / FACTS if file.is_dir() else file
    return file if file.is_file() else None


def way_to(piece, look='v5'):
    """The one command that moves a whole piece to a look."""
    return f'python3 scripts/look.py --piece {piece} --look {look}'


def way_out(message, piece):
    """What a refused command prints after its reason when only v5 can draw what was asked: the exact command, or ''."""
    return (f'Draw the whole piece in v5: {way_to(piece)}\nThen run this command again, and draw again anything of this piece '
            'already drawn in the News Bill.\n') if NEEDS_V5 in str(message) else ''


def stated(piece, path=None):
    """(the look the piece's own files state, the file that states it), or (None, None). Facts and spec that disagree are refused."""
    file = facts_file(piece) if piece else None
    folder = file.parent if file else Path(piece) if piece else None
    out = []
    if file and (named := _read(file, file.name).get('look')) is not None:
        out.append((canonical(named, path), file.name))
    if folder and (folder / SPEC).is_file():
        # A spec with no look is v5: written before looks existed, or drawn by quick-edit, which draws only v5.
        named = recorded(_read(folder / SPEC, SPEC))
        out.append((canonical(named, path) if named is not None else 'v5', SPEC))
    if len({look for look, _ in out}) > 1:
        raise LookError(f'This piece is recorded in two looks ({", ".join(f"{name} says {look}" for look, name in out)}). One piece is '
                        f'drawn in one look: give {FACTS} "look" and {SPEC} "style.look" the same name.')
    return out[0] if out else (None, None)


def _dated(piece, path=None):
    """The look a piece's own date gives it: v5 for a piece dated before the switch, else None."""
    file, before = facts_file(piece) if piece else None, config(path).get('before')
    day = str(_read(file, file.name).get('date') or '') if file and before else ''
    return before['look'] if re.fullmatch(DAY, day) and day < before['day'] else None


def names_itself(look, piece, path=None):
    """Whether a receipt writes its look down. Every one does, but for v5 drawn for a piece dated before the switch: those
    receipts named none, and stay what they were."""
    return look != 'v5' or _dated(piece, path) != 'v5'


def look_for(explicit=None, records=(), path=None, piece=None):
    """Resolve the look. `records` are the piece's existing receipts or specs, as paths or parsed objects; `piece` is its
    folder or cover-facts.json.

    A path that does not exist is skipped (the piece has not made that asset yet); one that exists and cannot be
    read is refused."""
    if explicit:
        return canonical(explicit, path)
    said, _ = stated(piece, path)
    if said:
        return said
    found = {}
    for item in records:
        label = 'a record'
        if isinstance(item, (str, Path)):
            file = Path(item)
            label = file.name
            if not file.is_file():
                continue
            item = _read(file, label)
        value = recorded(item)
        # A record from before looks existed is v5: that was the only look.
        found[label] = canonical(value, path) if value is not None else 'v5'
    if len(set(found.values())) > 1:
        told = ', '.join(f'{name} says {look}' for name, look in found.items())
        raise LookError(f'This piece is recorded in two looks ({told}). Name the look to redraw it in one.')
    if found:
        return next(iter(found.values()))
    return _dated(piece, path) or config(path)['default']


def write(piece, look, path=None):
    """Write the look in the piece's cover-facts.json, where every maker reads it. The rest of the file is kept as it is."""
    file, look = facts_file(piece), canonical(look, path)
    if not file:
        raise LookError(f'{piece} has no {FACTS} yet. Write the piece\'s facts first, then choose its look.')
    text = file.read_text(encoding='utf-8-sig')
    data = _read(file, file.name)
    if data.get('look') == look:
        return look
    if 'look' in data or not data:
        text = json.dumps({**data, 'look': look}, indent=2, ensure_ascii=False) + '\n'
    else:
        at = text.index('{') + 1
        rest = text[at:]
        text = f'{text[:at]}{rest[:len(rest) - len(rest.lstrip())]}"look": "{look}",{rest if rest[:1].isspace() else " " + rest}'
    file.write_text(text, encoding='utf-8')
    return look


def settle(piece, explicit=None, records=(), path=None):
    """(the look one command draws this piece in, a function that takes the choice back). The first asset of a new piece
    settles the look of all of it: the choice is written in its cover-facts.json. A name that is not the look the piece
    states is refused, so one piece is never drawn in two looks. A run that failed on the default takes its choice back,
    so the piece can still be drawn in v5 by name; a look asked for by name stays."""
    nothing = lambda: None  # noqa: E731
    want = canonical(explicit, path) if explicit else None
    said, where = stated(piece, path)
    old = _dated(piece, path)
    if want and want != (said or old or want):
        why = f'{where} says so' if said else f'it is dated before {config(path)["before"]["day"]}, when the default changed'
        raise LookError(f'This piece is drawn in {said or old} ({why}), and one piece is drawn in one look. To move all of it to {want}: '
                        f'{way_to(piece, want)}. Then draw every asset of the piece again.')
    look = want or look_for(None, records, path, piece)
    file = facts_file(piece) if piece else None
    if said or not file or look == old:
        return look, nothing
    before = file.read_bytes()
    write(piece, look, path)
    after = file.read_bytes()
    return look, nothing if want else lambda: file.write_bytes(before) if file.read_bytes() == after else None


def choose(piece, look, path=None):
    """Move a whole piece to a look: the one choice, kept in its cover-facts.json."""
    look, folder = canonical(look, path), Path(piece) if Path(piece).is_dir() else Path(piece).parent
    if (folder / SPEC).is_file():
        spec = recorded(_read(folder / SPEC, SPEC))
        now = canonical(spec, path) if spec is not None else 'v5'
        if now != look:
            raise LookError(f'{folder / SPEC} draws this piece\'s cut in {now}. Set its "style.look" to "{look}" first, and have it signed '
                            'again if it was signed: a cut and its covers are drawn in one look.')
    return write(piece, look, path)


def add_argument(parser):
    """The one --look flag every maker shares, with --legacy as the old way to say v5."""
    parser.add_argument('--look', help=f'the look to draw in ({", ".join(names())}); default: what the piece states, '
                                       'else config/look.json. The choice is kept for the whole piece in its cover-facts.json')
    parser.add_argument('--legacy', action='store_const', const='v5', dest='look',
                        help='the same as --look v5')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n', 1)[0])
    parser.add_argument('records', nargs='*', type=Path, help='receipts or specs of one piece')
    parser.add_argument('--piece', type=Path, help='a piece folder or its cover-facts.json: print its look, or with --look keep one for all of it')
    add_argument(parser)
    args = parser.parse_args(argv)
    try:
        if args.piece and args.look:
            look = choose(args.piece, args.look)
            print(f'{args.piece}: {look}. Every cover, carousel and card of this piece is drawn in {look} from now on. Draw again '
                  'anything of it already drawn in another look.')
        else:
            print(look_for(args.look, args.records, piece=args.piece))
    except LookError as exc:
        print(f'look: {exc}', file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
