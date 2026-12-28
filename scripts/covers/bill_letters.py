"""The letters the News Bill's two faces hold, read from the font files themselves (their cmap table).

A browser borrows a letter its font lacks from another face without a word: a Greek mu in capitals is drawn as an M nobody
chose. So every maker of this look refuses such a letter before it draws: covers, slides, article figures, a cut's landing
and captions, and the weekly email. Standard library only, because figure_check and the email use nothing else.
"""
from functools import lru_cache
from pathlib import Path
import struct
import unicodedata

FONTS = Path(__file__).resolve().parents[2] / "assets/fonts/makeyourmindup"
FILES = {"Anton": "Anton-Regular.ttf", "Epunda Slab": "EpundaSlab-Variable.ttf"}
# The email carries smaller copies of the two faces (assets/fonts/makeyourmindup/*-latin.woff2): these are the letters both hold.
EMAIL = frozenset({*range(0x20, 0x7F), *range(0xA0, 0x180), 0x2013, 0x2014, 0x2018, 0x2019, 0x201A, 0x201C, 0x201D, 0x201E, 0x2026, 0x20AC, 0x2122, 0x2192}
                  - {0xAD, 0x114, 0x115, 0x12C, 0x12D, 0x138, 0x13F, 0x140, 0x149, 0x14E, 0x14F, 0x17F})
# Spaces and joiners draw nothing, so no face needs them.
UNSEEN = set(" \t\n\r\u00a0\u202f\u2009\u200b\u200c\u200d\u2060\ufeff\u00ad")


@lru_cache(maxsize=None)
def held(face):
    """Every code point a face draws, from its Unicode cmap (formats 4 and 12)."""
    data = (FONTS / FILES[face]).read_bytes()
    tables = {data[12 + 16 * i:16 + 16 * i]: struct.unpack(">II", data[20 + 16 * i:28 + 16 * i]) for i in range(struct.unpack(">H", data[4:6])[0])}
    at = tables[b"cmap"][0]
    out = set()
    for i in range(struct.unpack(">H", data[at + 2:at + 4])[0]):
        platform, _, offset = struct.unpack(">HHI", data[at + 4 + 8 * i:at + 12 + 8 * i])
        sub = at + offset
        kind = struct.unpack(">H", data[sub:sub + 2])[0]
        if platform not in (0, 3):
            continue
        if kind == 12:
            for g in range(struct.unpack(">I", data[sub + 12:sub + 16])[0]):
                first, last, glyph = struct.unpack(">III", data[sub + 16 + 12 * g:sub + 28 + 12 * g])
                out.update(code for code in range(first, last + 1) if glyph + code - first)
        elif kind == 4:
            count = struct.unpack(">H", data[sub + 6:sub + 8])[0] // 2
            row = lambda n: struct.unpack(f">{count}H", data[sub + n:sub + n + 2 * count])
            ends, starts, deltas, ranges = row(14), row(16 + 2 * count), row(16 + 4 * count), row(16 + 6 * count)
            for s in range(count):
                for code in range(starts[s], ends[s] + 1):
                    if code == 0xFFFF:
                        continue
                    glyph = code + deltas[s] & 0xFFFF
                    if ranges[s]:
                        spot = sub + 16 + 6 * count + 2 * s + ranges[s] + 2 * (code - starts[s])
                        glyph = struct.unpack(">H", data[spot:spot + 2])[0]
                    if glyph:
                        out.add(code)
    return frozenset(out)


def missing(text, *faces, email=False):
    """The first letter one of these faces lacks, as (letter, face), or None. A bill is set in capitals, so Anton is asked
    for the capital of each letter as well."""
    text = unicodedata.normalize("NFC", str(text))
    for face in faces or tuple(FILES):
        for letter in text.upper() if face == "Anton" else text:
            if letter not in UNSEEN and ord(letter) not in (held(face) & EMAIL if email else held(face)):
                return letter, face
    return None


def refusal(text, field, *faces, email=False):
    """Why these words cannot be set, or None."""
    lacks = missing(text, *faces, email=email)
    if not lacks:
        return None
    return (f'{field}: {lacks[1]} has no "{lacks[0]}" ("{" ".join(str(text).split())[:40]}"), so it would be borrowed from another face. '
            "Write it in letters the face has")
