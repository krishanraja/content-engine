#!/usr/bin/env python3
"""Cut the worked example's trophy from the museum's photograph and set it whole in the three shapes the covers need.

    python docs/ve/cards/library/news-bill/example/trophy.py <the photograph from clevelandart.org/art/1968.30.a> <piece>/cover-assets

It writes trophy-cut.png (the cup alone on a clear ground, for the wide covers, which set it as large as it stands whole),
trophy-wide.png (2560 x 600, for the carousel's first slide) and trophy-tall.png (2160 x 1416, for the foot of a tall cover).
A cup photographed upright is cropped to its middle by a strip four times as wide as it is high, so the cup stands
on the look's cream at 86% of each height. The cup itself is not altered. Pictures are never committed: run this first."""
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

CREAM = (244, 239, 228)
SHAPES = {"trophy-wide.png": (2560, 600), "trophy-tall.png": (2160, 1416)}


def cut(photograph):
    """The cup on a clear ground. Gold is warm where the museum's backdrop is grey, so how much more red than blue a point is,
    beside the backdrop's own balance fitted from the frame the cup does not reach, says which is which."""
    image = Image.open(photograph).convert("RGB")
    image = image.resize((1498, 1700), Image.LANCZOS)
    rgb = np.asarray(image).astype(float)
    high, wide, _ = rgb.shape
    y, x = np.mgrid[0:high, 0:wide]
    x, y = x / wide - .5, y / high - .5
    ground = np.ones((high, wide), bool)
    ground[int(.13 * high):int(.92 * high), int(.10 * wide):int(.90 * wide)] = False
    terms = np.stack([np.ones_like(x), x, y, x * x, y * y, x * y, x ** 3, y ** 3, x * x * y, x * y * y], -1)
    balance = rgb[..., 0] - rgb[..., 2]
    warm = balance - terms @ np.linalg.lstsq(terms[ground], balance[ground], rcond=None)[0]
    soft = Image.fromarray((np.clip((warm - 12) / 14, 0, 1) * 255).astype("uint8"))
    # Everything the backdrop does not reach is cup, its dark ornament included: from a corner, and through each handle.
    shape = soft.point(lambda v: 255 if v > 90 else 0).filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.MinFilter(9))
    for seed in ((5, 5), (300, 500), (1190, 500)):
        if shape.getpixel(seed):
            raise SystemExit("This is not the photograph the cut was made for: the backdrop is not where it should be.")
        ImageDraw.floodfill(shape, seed, 128)
    cup = shape.point(lambda v: 0 if v == 128 else 255)
    solid = cup.filter(ImageFilter.MinFilter(5)).filter(ImageFilter.GaussianBlur(1))
    alpha = np.maximum(np.asarray(soft) * (np.asarray(cup) > 0), np.asarray(solid)).astype("uint8")
    # A soft edge keeps the gold and gives back the grey it was photographed on.
    share = (alpha / 255.)[..., None]
    backdrop = np.median(rgb[:60].reshape(-1, 3), 0)
    clean = np.where(share > .05, (rgb - (1 - share) * backdrop) / np.maximum(share, .05), rgb).clip(0, 255)
    out = Image.fromarray(clean.astype("uint8"))
    out.putalpha(Image.fromarray(alpha))
    return out.crop(out.getchannel("A").getbbox())


def main(photograph, folder):
    cup, folder = cut(photograph), Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    clear = Image.new("RGBA", (cup.width + 120, cup.height + 120), (0, 0, 0, 0))
    clear.paste(cup, (60, 60))
    clear.save(folder / "trophy-cut.png")
    print(folder / "trophy-cut.png")
    for name, (wide, high) in SHAPES.items():
        page, tall = Image.new("RGB", (wide, high), CREAM), round(high * .86)
        stands = cup.resize((round(cup.width * tall / cup.height), tall), Image.LANCZOS)
        page.paste(stands, ((wide - stands.width) // 2, round((high - tall) / 2)), stands)
        page.save(folder / name)
        print(folder / name)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
