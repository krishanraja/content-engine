#!/usr/bin/env python3
"""Which look an asset takes: the one resolver for covers, carousels and ve.

The looks and the default live in config/look.json. The default is v5, and no date flips it: Krish approved the
News Bill from pictures (Ruling, Krish, 2026-12-25: "The rest you can upgrade"), but those pictures fail this
repository's own gates as drawn, so the look is recomposed and he sees the recomposed renders before any default
changes. Until then the News Bill is opt-in.

The order, first that answers:
  1. the look asked for by name (`--look news-bill`, `--look v5`, or its alias `legacy`);
  2. the look a receipt or spec of this piece already records (covers.json, carousel-receipt.json, a ve spec's
     style.look), so a piece never changes look between its cover and its carousel;
  3. a receipt or spec that exists and names no look: it was made before looks existed, so it is v5;
  4. the default in config/look.json.

    python3 scripts/look.py                         the default look
    python3 scripts/look.py --look news-bill        check a name, print it
    python3 scripts/look.py covers.json spec.json   the look those records give
A name nobody registered, two records that disagree, or a record that cannot be read is refused (exit 2): a guess
here would draw one piece in two looks.
"""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / 'config/look.json'


class LookError(ValueError):
    """The look cannot be decided. The message says which record or name to fix."""


def config(path=None):
    data = json.loads(Path(path or CONFIG).read_text(encoding='utf-8'))
    looks = data.get('looks')
    if not isinstance(looks, dict) or data.get('default') not in looks:
        raise LookError('config/look.json must name a default that is one of its looks.')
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


def look_for(explicit=None, records=(), path=None):
    """Resolve the look. `records` are the piece's existing receipts or specs, as paths or parsed objects.

    A path that does not exist is skipped (the piece has not made that asset yet); one that exists and cannot be
    read is refused."""
    if explicit:
        return canonical(explicit, path)
    found = {}
    for item in records:
        label = 'a record'
        if isinstance(item, (str, Path)):
            file = Path(item)
            label = file.name
            if not file.is_file():
                continue
            try:
                item = json.loads(file.read_text(encoding='utf-8-sig'))
            except (OSError, ValueError, RecursionError) as exc:
                raise LookError(f'{label} cannot be read, so its look is unknown. Render it again or name the look.') from exc
        value = recorded(item)
        # A record from before looks existed is v5: that was the only look.
        found[label] = canonical(value, path) if value is not None else 'v5'
    if len(set(found.values())) > 1:
        told = ', '.join(f'{name} says {look}' for name, look in found.items())
        raise LookError(f'This piece is recorded in two looks ({told}). Name the look to redraw it in one.')
    if found:
        return next(iter(found.values()))
    return config(path)['default']


def add_argument(parser):
    """The one --look flag every maker shares, with --legacy as the old way to say v5."""
    parser.add_argument('--look', help=f'the look to draw in ({", ".join(names())}); default: what the piece already '
                                       'records, else config/look.json')
    parser.add_argument('--legacy', action='store_const', const='v5', dest='look',
                        help='the same as --look v5, for an archived piece')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n', 1)[0])
    parser.add_argument('records', nargs='*', type=Path, help='receipts or specs of one piece')
    add_argument(parser)
    args = parser.parse_args(argv)
    try:
        print(look_for(args.look, args.records))
    except LookError as exc:
        print(f'look: {exc}', file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
