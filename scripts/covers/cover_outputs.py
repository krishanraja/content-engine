"""Post-pack filenames and byte-bound acceptance of an image-led render."""
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile

OUTPUTS = {"youtube": ("thumb-wide-1280x720.jpg", (1280, 720)),
           "substack": ("cover-1200x630.png", (1200, 630)),
           "vertical": ("cover-1080x1920.png", (1080, 1920)),
           "tall": ("thumb-tall-1080x1920.jpg", (1080, 1920)),
           "carousel": ("carousel/slide-01.png", (1080, 1350))}
# A look may draw one of them in a shape of its own. The News Bill's Substack cover is the 1800 x 1200 of the 51 covers live on
# home.makeyourmindup.ai since 28 December 2026 (bill_sheets.py), which Substack shows whole.
OF_LOOK = {"news-bill": {"substack": ("cover-1800x1200.png", (1800, 1200))}}


def outputs(look=None):
    """The files of a cover set in this look, {format: (name, size)}. None is v5, as in every receipt that names no look."""
    return {**OUTPUTS, **OF_LOOK.get(look, {})}


# Substack shows a post cover cropped to 3:2 in places (the email header and some post lists). A 1200 x 630 cover
# keeps its full height there and loses its sides: only the central 945 px are seen, x 127.5 to 1072.5. Words and the
# mark must sit inside them or the crop cuts them.
_W, _H = OUTPUTS["substack"][1]
SUBSTACK_CROP_3X2 = ((_W - _H * 3 / 2) / 2, (_W + _H * 3 / 2) / 2)
# Off until Krish approves a 3:2 Substack template in the locked Library: every wide template today sets its words
# from x 60, so holding on the crop now would hold every cover. While off, the crop is measured and recorded on the
# Substack row of covers.json (`crop_3x2`) and never holds; once on, a word outside it holds the set like any other
# safe-area miss.
SUBSTACK_3X2_HOLDS = False


def crop_3x2(regions, look=None):
    """Words, marks or an object drawn whole that a 3:2 crop of the Substack cover would cut. A cover that is 3:2 loses nothing to it."""
    width, height = outputs(look)["substack"][1]
    left, right = SUBSTACK_CROP_3X2 if (width, height) == OUTPUTS["substack"][1] else ((width - height * 3 / 2) / 2, (width + height * 3 / 2) / 2)
    cut = [f"{r['role']} outside the 3:2 crop, x {left:g} to {right:g}" for r in regions
           if r["role"] in ("text", "mark", "object") and (r["left"] < left - 0.5 or r["right"] > right + 0.5)]
    return list(dict.fromkeys(cut))


PACK = {"youtube": {"kind": "thumbnail", "shape": "wide"}, "substack": {"kind": "substack-cover"},
        "vertical": {"kind": "vertical-cover"}, "tall": {"kind": "thumbnail", "shape": "tall"},
        "carousel": {"category": "social", "purpose": "First slide of the carousel."}}


def _unique(pairs):
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError("Duplicate field in covers.json. Render the set again.")
    return fields


def install(stage, out, files, receipt_name):
    """Both makers hold .covers-running. Publish the receipt last and roll back an interrupted switch."""
    names = [Path(name) for name in files] + [Path(receipt_name)]
    for name in names:
        src, dest = stage / name, out / name
        if (name.is_absolute() or '..' in name.parts or src.resolve() != src or not src.is_file()
                or dest.resolve() != dest or (dest.exists() and not dest.is_file())):
            raise OSError(f"Missing render or link or directory in the way of {name}. Check the output folder.")
    # Outside the disposable stage so a second disk fault cannot erase the only recoverable copies.
    backup = Path(tempfile.mkdtemp(dir=out, prefix=".cover-backup-"))
    replaced = []
    try:
        for name in names:
            target = out / name
            target.parent.mkdir(parents=True, exist_ok=True)
            if target.exists():
                (backup / name).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(target, backup / name)
            (stage / name).replace(target)
            replaced.append(name)
    except BaseException as original:
        lost = []
        for name in reversed(replaced):
            try:
                if (backup / name).exists():
                    (backup / name).replace(out / name)
                else:
                    (out / name).unlink(missing_ok=True)
            except OSError:
                lost.append(str(name))
        if lost:
            raise OSError(f"Keep {backup.name} for recovery. Restore {', '.join(lost)} before retrying.") from original
        shutil.rmtree(backup)
        raise
    shutil.rmtree(backup)


def receipt(path):
    lock = path.parent / ".covers-running"
    if lock.exists() or lock.is_symlink():
        raise ValueError("A cover render may still be running. Check the writer before using covers.json.")
    try:
        data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_unique)
    except RecursionError as exc:
        raise ValueError("Unreadable covers.json. Render the set again.") from exc
    if (not isinstance(data, dict) or data.get("renderer") != "scripts/covers/make_covers.py" or data.get("status") != "passed"
            or data.get("issues") != []):
        raise ValueError(f"{path.name}: cover rendering is held or incomplete")
    rows, named = data.get("files"), outputs(data.get("look") if isinstance(data.get("look"), str) else None)
    if (not isinstance(rows, list) or not rows or
            any(not isinstance(row, dict) or not isinstance(row.get("format"), str)
                or row["format"] not in named or row.get("file") != named[row["format"]][0] for row in rows)
            or len({row["format"] for row in rows}) != len(rows)):
        raise ValueError("Unknown or duplicate cover in covers.json. Render the set again.")
    return data


def _check_pixels(source, fmt, metrics, families, size):
    # Use the maker's actual gates, including its exceptions for ink grounds and Substack.
    # There is no way to recover the isolated lead glyphs from a flattened JPEG.
    # Only those two measurements come from the matching render.
    from PIL import Image
    library = str(Path(__file__).resolve().parents[2] / "docs/ve/cards/library")
    if library not in sys.path:
        sys.path.insert(0, library)
    from thumb_gate import measure

    try:
        with Image.open(source) as image:
            if (image.size != size or image.format != ("JPEG" if source.suffix == ".jpg" else "PNG")
                    or getattr(image, "is_animated", False)):
                raise ValueError(f"{source.name} does not have the recorded size or format")
            image.verify()
    except (Image.DecompressionBombError, SyntaxError, EOFError) as exc:
        raise ValueError(f"Unreadable cover image {source.name}. Render the set again.") from exc
    vertical = families.get("vertical") if fmt in ("carousel", "vertical", "tall") else None
    measured, failed = measure(source, metrics, vertical_family=vertical, sidebar=fmt != "substack")
    if failed or any(value != metrics[key] for key, value in measured.items()):
        raise ValueError(f"{source.name} no longer matches its 160 px check. Render and inspect the set again.")


def validate_file(source, fmt, data, logos=()):
    name, size = outputs(data.get("look"))[fmt]
    row = next((r for r in data["files"] if r["format"] == fmt and r["file"] == name), {})
    if (source.name != Path(name).name or row.get("dimensions") != list(size) or row.get("safe_area") != []
            or row.get("sha256") != hashlib.sha256(source.read_bytes()).hexdigest()):
        raise ValueError(f"covers.json does not match {source.name} as {fmt}")
    gate = row.get("gate_160")
    metrics = gate.get("metrics") if isinstance(gate, dict) else None
    # All four image measurements are fractions. Reject non-finite and impossible type readings too.
    bounds = {"colour": 1, "contrast": 1, "light": 1, "busy": 1}
    if fmt in {"youtube", "substack"}:
        bounds.update(cap_height_px=160, local_contrast=21)
    if (not isinstance(metrics, dict) or gate.get("fails") != []
            or any(type(metrics.get(key)) not in (int, float) or not 0 <= metrics[key] <= upper for key, upper in bounds.items())
            or not isinstance(data.get("families", {}), dict)):
        raise ValueError(f"{source.name} has no passing 160 px gate")
    if not isinstance(row.get("logos"), list) or not all(isinstance(s, str) for s in row["logos"]) or set(logos) - set(row["logos"]):
        raise ValueError(f"{source.name} declares a logo absent from its receipt")
    _check_pixels(source, fmt, metrics, data.get("families", {}), size)
    return row


def pack_entries(path, piece_id=None):
    data = receipt(path)
    if piece_id and data.get("piece_id") != piece_id:
        raise ValueError("covers.json belongs to a different piece")
    entries = []
    for fmt, (name, size) in outputs(data.get("look")).items():
        source = path.parent / name
        row = validate_file(source, fmt, data)
        # A shape of the look's own is filed under its own size, never under v5's.
        own = {} if (name, size) == OUTPUTS[fmt] else {
            "name": f"{PACK[fmt]['kind']}-{size[0]}x{size[1]}{source.suffix}",
            "purpose": f"The post's cover. Upload it in Substack's post settings, as the cover image: it is the {size[0]} x {size[1]} of the covers on the site, which Substack shows whole."}
        entries.append(dict(PACK[fmt], file=str(source.resolve()), logos=row["logos"], **own))
    entries.append({"category": "covers", "file": str(path.resolve()), "name": "covers.json",
                    "purpose": "Cover families, image credits and checks for this post."})
    return entries
