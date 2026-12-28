#!/usr/bin/env python3
"""Cut the worked example's trophy from the museum's photograph at full size, on a clear ground.

    python docs/ve/cards/library/news-bill/example/trophy.py <1968.30.a_full.tif from clevelandart.org/art/1968.30.a> <piece>/cover-assets/trophy.png

One cut-out serves every cover, wide and tall, and the carousel's first slide. The cup itself is not altered. It needs numpy
and scipy, which nothing else here does. Its record gives `"backdrop": "#9c9991"`, the grey it was photographed on, and
scripts/covers/bill_picture.py refuses the file if any of that grey is left along its edge. Pictures are never committed: run
this first."""
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

Image.MAX_IMAGE_PIXELS = None
SIZE = (4313, 4897)   # half the museum's 8626 by 9793: the places named below are in these px
BAND = 4060           # px down: above it the cup's black band is as grey as its shadow, so what is darker than the backdrop is cup too
FOOT = 4200           # px down: from here the gold is reflected in the table, and only a warmer px is foot
# The ornament's darkest parts are grey as well. A gap in the outline this wide is closed there: y, y, x, x, px.
ORNAMENT = ((1240, 1460, 1262, 2998, 14), (1460, 2560, 1120, 3140, 20), (2560, 2745, 1120, 2150, 20), (2560, 2690, 2150, 3140, 7))
CLEAR = (2780, 3000, 2500, 2800)   # a small gap between the handle and the cup, which is backdrop


def warmth(rgb):
    """How much warmer than the backdrop each px is. Gold is warm where the backdrop is grey, by its own slow shading."""
    high, wide, _ = rgb.shape
    y, x = np.mgrid[0:high, 0:wide].astype(np.float32)
    y, x = y / high, x / wide
    balance = rgb[..., 0] - rgb[..., 2]
    some = (slice(None, None, 16), slice(None, None, 16))
    far = balance[some] < 22
    terms = lambda x, y: (np.ones_like(x), x, y, x * y, x * x, y * y)
    fit, *_ = np.linalg.lstsq(np.stack([t[far] for t in terms(x[some], y[some])], 1), balance[some][far], rcond=None)
    return balance - sum(k * t for k, t in zip(fit.astype(np.float32), terms(x, y)))


def outline(rgb, warm):
    high, wide = warm.shape
    blur = ndimage.gaussian_filter
    light, far = rgb.mean(2), warm < 8
    near = blur(far.astype(np.float32), 40)
    backdrop = blur(np.where(far, light, 0), 40) / np.maximum(near, 1e-3)
    least = np.full((high, 1), 24, np.float32)
    least[FOOT:FOOT + 60, 0] = np.linspace(24, 52, 60)
    least[FOOT + 60:] = 52
    cup = (blur(warm, 1.) > least) | ((blur(light, 1.) < backdrop - 55) & (near > .02) & (np.arange(high)[:, None] < BAND))
    y0, y1, x0, x1 = CLEAR
    gap = cup[y0:y1, x0:x1].copy()
    cup = ndimage.binary_closing(cup, iterations=4)
    cup[y0:y1, x0:x1] = gap
    for y0, y1, x0, x1, reach in ORNAMENT:
        wider = ndimage.distance_transform_edt(~cup[y0 - 60:y1 + 60, x0 - 60:x1 + 60]) <= reach
        closed = ndimage.distance_transform_edt(wider) > reach
        cup[y0:y1, x0:x1] |= closed[60:-60, 60:-60]
    parts, _ = ndimage.label(cup)
    sizes = np.bincount(parts.ravel())
    sizes[0] = 0
    cup = parts == sizes.argmax()
    # Of the holes in it, the two through its handles and the small gap are backdrop. The rest is ornament.
    holes, count = ndimage.label(~cup)
    sizes = np.bincount(holes.ravel())
    open_ = [holes[0, 0]]
    for n in range(1, count + 1):
        if n != holes[0, 0] and sizes[n] > 120 and warm[holes == n].mean() < 9:
            y, x = ndimage.center_of_mass(holes == n)
            if sizes[n] > 100000 or CLEAR[0] < y < CLEAR[1] and CLEAR[2] < x < CLEAR[3]:
                open_.append(n)
    return ~np.isin(holes, open_)


def cut(photograph):
    image = Image.open(photograph).convert("RGB")
    if abs(image.width / image.height - SIZE[0] / SIZE[1]) > .001 or image.width < SIZE[0]:
        raise SystemExit("This is not the museum's photograph at full size, which is 8626 by 9793 px.")
    rgb = np.asarray(image.resize(SIZE, Image.LANCZOS) if image.size != SIZE else image).astype(np.float32)
    cup = outline(rgb, warmth(rgb))
    # The edge is drawn in by two px and softened, and its colour is the cup's own from just inside: none of it is backdrop.
    soft = np.clip((ndimage.gaussian_filter(ndimage.binary_erosion(cup, iterations=2).astype(np.float32), 1.6) - .12) / .76, 0, 1)
    at = ndimage.distance_transform_edt(~ndimage.binary_erosion(cup, iterations=6), return_distances=False, return_indices=True)
    own = np.clip((ndimage.distance_transform_edt(cup) - 3) / 4, 0, 1)[..., None]
    colour = rgb[at[0], at[1]] * (1 - own) + rgb * own
    ys, xs = np.where(soft > .02)
    box = slice(ys.min() - 24, ys.max() + 24), slice(xs.min() - 24, xs.max() + 24)
    page = np.dstack([colour * soft[..., None], soft * 255]).clip(0, 255)[box]
    size = round(page.shape[1] / 2), round(page.shape[0] / 2)
    red, green, blue, alpha = (np.asarray(Image.fromarray(page[..., i].astype(np.float32)).resize(size, Image.LANCZOS)) for i in range(4))
    alpha = np.where(alpha < 3, 0, alpha.clip(0, 255))
    out = np.dstack([np.dstack([red, green, blue]) / np.maximum(alpha / 255, 1e-3)[..., None], alpha]).clip(0, 255).round().astype(np.uint8)
    out[out[..., 3] == 0] = 0
    return Image.fromarray(out)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    cut(sys.argv[1]).save(sys.argv[2], optimize=True)
    print(sys.argv[2])
