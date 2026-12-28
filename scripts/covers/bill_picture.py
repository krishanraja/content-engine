#!/usr/bin/env python3
"""One rule for every picture in the News Bill look: what a picture is of is never cut (docs/ve/cards/library/NEWS-BILL.md,
"Photographs").

Whoever records a picture writes its subject box, `subject`: [x, y, w, h] in shares of the picture, the part that must be seen for
the thing to be recognised. Every cover and slide then keeps the whole box in view, in this order (bill-fit.js, [data-subject]):

1. cropped round the subject;
2. the subject whole, on a ground that runs on from the picture's own backdrop, where that backdrop is plain;
3. an object cut out of its photograph, whole, on cream;
4. refused, in words that say what shape of picture is needed.

No picture is ever enlarged past its own pixels. A cut-out needs no box: it is all subject. It says what it was cut out of
(`backdrop`, the old ground's colour), and one that still carries that ground at its edge is refused.

    python3 scripts/covers/bill_picture.py PICTURE --subject 0.12 0.05 0.76 0.9 --out look.png   the box drawn on the picture
    python3 scripts/covers/bill_picture.py PICTURE --backdrop                                    the ground's colour, to record
"""
import argparse
from functools import lru_cache
import json
from pathlib import Path
import re
from statistics import median
import sys

from PIL import Image, ImageDraw, ImageFilter

LEAST = .05          # the smallest side a subject box may have: less is a detail, and nobody is shown a detail by accident
EDGE = .03           # the strip of a picture along each side that is read for a plain backdrop
STILL, STRAY = 7, 26   # out of 255: how far a plain backdrop's pixels stand from its own slow shading, on average and at worst
FRINGE = .003        # the most of a cut-out's edge that may still be its old ground
HOW = "set it to [x, y, w, h], shares of the picture from its left and top, round the part that must be seen, and look at it with python3 scripts/covers/bill_picture.py"


@lru_cache(maxsize=64)
def _ink(path, stamp):
    """(left, top, right, bottom) of an object cut out of its photograph, in the file's px, or None."""
    with Image.open(path) as image:
        if "A" not in image.getbands():
            return None
        alpha = image.getchannel("A").point(lambda v: 255 if v >= 128 else 0)
        corners = [alpha.getpixel(at) for at in ((0, 0), (image.width - 1, 0), (0, image.height - 1), (image.width - 1, image.height - 1))]
        if any(corners) or alpha.histogram()[0] < .05 * image.width * image.height:
            return None
        box = alpha.getbbox()
    if not box:
        raise ValueError(f"The picture {Path(path).name} has nothing in it to draw.")
    return box


def cut_out(path):
    """The box of an object cut out of its photograph, in the file's px, or None for a photograph with its own ground. A
    cut-out's corners are clear, and so is a twentieth of the file or more."""
    return _ink(str(path), Path(path).stat().st_mtime_ns)


def subject(path, record=None):
    """The picture's subject box, [x, y, w, h] in shares of the picture. A cut-out is all subject; any other picture is refused
    without one."""
    name, given = Path(path).name, (record or {}).get("subject")
    box = cut_out(path)
    if box:
        if given is not None:
            raise ValueError(f"The picture {name} is an object cut out of its photograph, so all of it is its subject: take `subject` off its record.")
        with Image.open(path) as image:
            w, h = image.size
        return [box[0] / w, box[1] / h, (box[2] - box[0]) / w, (box[3] - box[1]) / h]
    if given is None:
        raise ValueError(f"The picture {name} does not say what must be seen in it. Give its record `subject`: {HOW}.")
    if (not isinstance(given, list) or len(given) != 4 or any(isinstance(v, bool) or not isinstance(v, (int, float)) for v in given)
            or min(given) < 0 or given[0] + given[2] > 1.0001 or given[1] + given[3] > 1.0001):
        raise ValueError(f"The subject of the picture {name} is {given!r}, which is no box inside the picture: {HOW}.")
    if min(given[2:]) < LEAST:
        raise ValueError(f"The subject of the picture {name} is {given[2]:.0%} of its width and {given[3]:.0%} of its height, a detail and no subject: {HOW}.")
    return [float(v) for v in given]


def _slow(strip, along):
    """The strip's own slow shading along the picture's side: averaged across, then smoothed."""
    w, h = strip.size
    line = strip.resize((1, h) if along == "y" else (w, 1), Image.Resampling.BOX)
    few = line.resize((1, max(2, h // 24)) if along == "y" else (max(2, w // 24), 1), Image.Resampling.BOX)
    return few.resize((w, h), Image.Resampling.BICUBIC)


def plain_sides(path, box):
    """{"left", "top", "right", "bottom"}: whether each side of the picture is backdrop that can run on past the file. It can where the
    strip along it holds nothing but slow shading, and the subject does not reach it."""
    x, y, w, h = box
    with Image.open(path) as image:
        small = image.convert("RGB")
        small.thumbnail((900, 900), Image.Resampling.LANCZOS)
    W, H = small.size
    deep = {"left": round(W * EDGE), "right": round(W * EDGE), "top": round(H * EDGE), "bottom": round(H * EDGE)}
    deep = {side: max(6, v) for side, v in deep.items()}
    strips = {"left": ((0, 0, deep["left"], H), "y", x), "right": ((W - deep["right"], 0, W, H), "y", 1 - x - w),
              "top": ((0, 0, W, deep["top"]), "x", y), "bottom": ((0, H - deep["bottom"], W, H), "x", 1 - y - h)}
    out = {}
    for side, (at, along, room) in strips.items():
        strip = small.crop(at)
        off = [max(abs(a - b) for a, b in zip(one, two)) for one, two in zip(_pixels(strip), _pixels(_slow(strip, along)))]
        off.sort()
        out[side] = room >= EDGE and sum(off) / len(off) <= STILL and off[int(.995 * (len(off) - 1))] <= STRAY
    return out


def _pixels(image):
    return image.get_flattened_data() if hasattr(image, "get_flattened_data") else image.getdata()


def ground_of(path):
    """The colour of the ground round the sides of a photograph, as "#rrggbb": what a cut-out made from it records as `backdrop`."""
    with Image.open(path) as image:
        small = image.convert("RGB").resize((200, 200), Image.Resampling.BOX)
    sides = [small.getpixel((x, y)) for x in range(200) for y in range(200) if min(x, y) < 8 or max(x, y) > 191]
    return "#" + "".join(f"{round(median(p[i] for p in sides)):02x}" for i in range(3))


def _loose(solid):
    """How many scraps stand apart from the object: pieces under a hundredth of it, touching nothing."""
    small = solid.copy()
    small.thumbnail((420, 420), Image.Resampling.BOX)
    w, h = small.size
    left = {i for i, v in enumerate(_pixels(small)) if v >= 128}
    sizes = []
    while left:
        queue, size = [left.pop()], 0
        while queue:
            at = queue.pop()
            size += 1
            for dx in (-1, 0, 1):
                for dy in (-w, 0, w):
                    near = at + dx + dy
                    if near in left and abs(near % w - at % w) <= 1:
                        left.discard(near)
                        queue.append(near)
        sizes.append(size)
    return sum(size < .01 * max(sizes) for size in sizes)


def _one_ink(path, box):
    """Whether all that is solid of it is one colour: an engraving set in one ink carries nothing of the page it was cut from."""
    with Image.open(path) as image:
        object_ = image.convert("RGBA").crop(box)
    solid = object_.getchannel("A").point(lambda v: 255 if v >= 200 else 0).tobytes()
    tones = [sorted(v for v, on in zip(object_.getchannel(band).tobytes(), solid) if on) for band in "RGB"]
    return all(tone and tone[-1] - tone[0] <= 24 for tone in tones)


def check_cut(path, record=None):
    """Refuse a cut-out that was not cut clean: one that still carries its old ground along its edge, or loose scraps of it. The
    record says what that ground was, unless the object was drawn on nothing for the piece."""
    name, record = Path(path).name, record or {}
    box = cut_out(path)
    if not box:
        if record.get("backdrop"):
            raise ValueError(f"The picture {name} records a `backdrop` it was cut from, and it has a ground of its own: take `backdrop` off its record, or use the cut-out.")
        return
    said = record.get("backdrop")
    if _one_ink(path, box):
        return   # separate strokes of one ink are the drawing, and nothing in them is the page's colour
    if said is None and not record.get("made_for"):
        raise ValueError(f"The picture {name} is an object cut out of its photograph and does not say what ground it was cut from. Give its record `backdrop`, the colour "
                         "python3 scripts/covers/bill_picture.py ORIGINAL --backdrop prints for the photograph it came from, so its edge can be checked.")
    if said is not None and not re.fullmatch(r"#[0-9a-fA-F]{6}", str(said)):
        raise ValueError(f'The `backdrop` of the picture {name} is "{said}": write the colour as six digits after a #, as python3 scripts/covers/bill_picture.py ORIGINAL --backdrop prints it.')
    with Image.open(path) as image:
        object_ = image.convert("RGBA").crop(box)
    object_.thumbnail((900, 900), Image.Resampling.LANCZOS)
    page = Image.new("RGBA", (object_.width + 40, object_.height + 40))
    page.paste(object_, (20, 20))
    solid = page.getchannel("A").point(lambda v: 255 if v >= 200 else 0)
    scraps = _loose(solid)
    if scraps:
        raise ValueError(f"The picture {name} was not cut clean: {scraps} loose scrap{'s' * (scraps > 1)} of it stand{'s' * (scraps == 1)} apart from the object. Cut it again from the original at full size.")
    if said is None:
        return
    # Each px on the edge beside the object's own colour a little way in: one that differs from it and has the old ground's hue
    # and light is that ground.
    ground = [int(said[i:i + 2], 16) for i in (1, 3, 5)]
    inner, deep = solid.filter(ImageFilter.MinFilter(5)), solid.filter(ImageFilter.MinFilter(15))
    body = Image.composite(page.convert("RGB"), Image.new("RGB", page.size), deep).filter(ImageFilter.BoxBlur(12))
    weight = deep.filter(ImageFilter.BoxBlur(12))
    edge = left = 0
    for px, on, in_, near, w in zip(*map(_pixels, (page, solid, inner, body, weight))):
        if not on or in_ or w <= 5:
            continue
        edge += 1
        left += (abs((px[0] - px[2]) - (ground[0] - ground[2])) < 8 and abs((px[0] - px[1]) - (ground[0] - ground[1])) < 8
                 and abs(sum(px[:3]) - sum(ground)) / 3 < 45 and max(abs(a - b * 255 / w) for a, b in zip(px, near)) >= 25)
    if edge and left / edge > FRINGE:
        raise ValueError(f"The picture {name} was not cut clean: {left / edge:.1%} of its edge is still the ground it was cut from ({said}), and it shows as a fringe on ink and on "
                         f"colour (the most is {FRINGE:.1%}). Cut it again from the original at full size.")


def check(path, record=None):
    """Everything about one picture that is refused before a page is drawn. Returns its subject box."""
    check_cut(path, record)
    return subject(path, record)


def words(box):
    """The subject box as a person reads it, for the picture's card."""
    x, y, w, h = box
    return f"what must be seen in it: from {x:.0%} to {x + w:.0%} across and {y:.0%} to {y + h:.0%} down"


def attributes(path, record=None, position=None):
    """The data-* a page's <img> carries for bill-fit.js: the subject, the sides that may run on, and a point the piece asked for."""
    box = subject(path, record)
    sides = plain_sides(path, box)
    said = f'data-subject="{",".join(f"{v:.5f}" for v in box)}" data-plain="{" ".join(side for side in sides if sides[side])}"'
    return said + (f' data-at="{position[0]},{position[1]}"' if position else "")


def drawn(path, box, out):
    """The picture with its subject box on it, for the person who recorded it to look at."""
    with Image.open(path) as image:
        page = image.convert("RGBA")
    page.thumbnail((1200, 1200), Image.Resampling.LANCZOS)
    ground = Image.new("RGBA", page.size, "#F4EFE4")
    ground.alpha_composite(page)
    x, y, w, h = box
    at = [x * page.width, y * page.height, (x + w) * page.width - 1, (y + h) * page.height - 1]
    shade = Image.new("RGBA", page.size, (12, 21, 18, 140))
    ImageDraw.Draw(shade).rectangle(at, fill=(0, 0, 0, 0))
    ground.alpha_composite(shade)
    ImageDraw.Draw(ground).rectangle(at, outline="#FF6B4E", width=6)
    ground.convert("RGB").save(out)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("picture", type=Path)
    parser.add_argument("--subject", type=float, nargs=4, metavar=("X", "Y", "W", "H"))
    parser.add_argument("--backdrop", action="store_true", help="print the colour of the ground round this photograph's sides")
    parser.add_argument("--out", type=Path, help="where to save the picture with its subject box drawn on it")
    args = parser.parse_args()
    try:
        if args.backdrop:
            print(f'"backdrop": "{ground_of(args.picture)}"')
            return
        box = subject(args.picture, {"subject": args.subject} if args.subject else None)
        if args.out:
            drawn(args.picture, box, args.out)
            print(f"look at {args.out}: everything that must be seen is inside the box")
        sides = [side for side, plain in plain_sides(args.picture, box).items() if plain]
        print(f"its backdrop can run on past the {', '.join(sides)}" if sides else "its backdrop is not plain on any side, so it is only ever cropped")
        if args.subject:
            print(f'"subject": {json.dumps([round(v, 3) for v in box])}')
    except (ValueError, OSError) as error:
        sys.exit(str(error))


if __name__ == "__main__":
    main()
