"""A cover with his face: drawn in v5, and the one v5 file a News Bill piece may hold.

The cover plan (Ruling, Krish, 2026-11-17: "yes to the face plan") puts his face on the covers of his own accounts and on one arm of
the YouTube cover test. Its channels are kept in config/look.json, `his_face`, and nowhere else in code. The News Bill draws no cover
with his face until he approves a picture of one, so make_covers.py draws these in v5, in the folder `his-face` beside the piece's own
covers, and the piece keeps its look. A piece asks for them in its cover-facts.json:

    "image_led": {"his_face": {"photo": "Natural headshot cutout.png"}}

`photo` is the name of a cutout at the top of his Photos folder, as `python3 scripts/post-pack/photos.py fetch` brings it to
.cache/photos. That command writes down what it fetched, and a file it did not fetch from there is refused.

`recorded` is what every way out asks: the files of a folder that make_covers.py drew as covers with his face, and the channels each
is for. A v5 file that is not in it is an ordinary v5 file, which a News Bill piece refuses as before."""
import hashlib
from html import escape
import json
from pathlib import Path
from string import Template
import sys

ROOT = Path(__file__).resolve().parents[2]
PHOTOS = ROOT / ".cache" / "photos"
FETCHED = "headshots.json"   # what photos.py fetched from the top of his Photos folder: {file name: sha256}
FOLDER, FAMILY = "his-face", "face"
RECEIPTS = ("covers.json", "face-covers.json")   # as it is drawn, and as a post pack names it beside the piece's own covers.json
V5_RECEIPTS = ("covers.json", "carousel-receipt.json", "library-receipt.json")
# Each file's name in the piece manifest (config/asset-spec.json).
ASSETS = {"youtube": "face_cover_wide", "vertical": "face_cover_tall", "tall": "face_cover_tall"}
MOST_WORDS = 7
# The boxes of the two templates that nothing of him may cross, (left, top, right, bottom), and where his hair begins and which x he
# stands on (docs/ve/cards/library/COVERS-PLAYBOOK.md 4A).
STANDS = {"youtube": {"clear": ((56, 44, 660, 560),), "top": 40, "middle": 990},
          "vertical": {"clear": ((90, 340, 990, 830),), "top": 845, "middle": 540}}
LARGEST = 1.35   # a cutout is never blown up further than this


def plan():
    return json.loads((ROOT / "config/look.json").read_text(encoding="utf-8"))["his_face"]


def channels_of(fmt):
    """{channel: what the plan puts there} for one drawn shape. The YouTube test is between two wide thumbnails."""
    return {name: what for name, what in plan()["channels"].items() if fmt == "youtube" or name != "youtube"}


def entry(fmt):
    """What a file's own row in the receipt says: that it holds his face, why it is v5, and the channels it is for."""
    return {"look": plan()["look"], "why": plan()["why"], "channels": channels_of(fmt)}


def asked(facts):
    return (facts.get("image_led") or {}).get("his_face")


def words(facts):
    found = (facts.get("thumbs") or {}).get("headline") or []
    return [line.strip() for line in ([found] if isinstance(found, str) else found) if line.strip()]


def photo_of(facts):
    """(the cutout, its sha256), or ValueError with what to do."""
    given = asked(facts)
    if not isinstance(given, dict) or not isinstance(given.get("photo"), str) or set(given) - {"photo", "variant"}:
        raise ValueError('image_led.his_face is {"photo": the name of a cutout at the top of his Photos folder}')
    if given.get("variant", "real") != "real":
        raise ValueError("v5 draws only the real variant of a face cover, from his own cutout. The generated one has no template: tell Krish, and never draw it another way")
    name, path = given["photo"], PHOTOS / given["photo"]
    try:
        known = json.loads((PHOTOS / FETCHED).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        known = {}
    if name != Path(name).name or not path.is_file() or known.get(name) != (digest := hashlib.sha256(path.read_bytes()).hexdigest()):
        raise ValueError(f"{name} is not a photograph fetched from the top of his Photos folder: run python3 scripts/post-pack/photos.py fetch, then name one of its files")
    return path, digest


def placed(path, fmt, size):
    """Where the cutout stands: (left, top, width, height). His shoulders are never cut off on the colour (Krish, 2026-11-17: "the fact
    that my shoulders cut off is unacceptable"), so every row where the photograph runs off its own side or foot lies at or below the foot
    of the cover, and nothing of him crosses the words or the mark."""
    from PIL import Image
    with Image.open(path) as image:
        if image.mode != "RGBA":
            raise ValueError(f"{path.name} has a background: a face cover takes a cutout, one of the PNG files with none")
        solid = image.getchannel("A").point(lambda a: 255 if a > 40 else 0)
    wide, tall = solid.size
    box = solid.getbbox()
    sides = [edge[1] for x in (0, wide - 1) if (edge := solid.crop((x, 0, x + 1, tall)).getbbox())]
    foot = min([box[3] if box else 0, *sides])
    if not box or foot - box[1] < tall / 2:
        raise ValueError(f"{path.name} is cut off at the side of his head or has no cutout in it: name another photograph")
    stand = STANDS[fmt]
    scale = (size[1] - stand["top"]) / (foot - box[1])
    if scale > LARGEST:
        raise ValueError(f"{path.name} is too small for this cover: name a larger photograph")
    head = solid.crop((0, box[1], wide, box[1] + (foot - box[1]) // 3)).getbbox()
    left, top = stand["middle"] - scale * (head[0] + head[2]) / 2, stand["top"] - scale * box[1]
    for clear in stand["clear"]:
        there = [round((edge - at) / scale) for edge, at in zip(clear, (left, top, left, top))]
        there = [max(0, min(edge, limit)) for edge, limit in zip(there, (wide, tall, wide, tall))]
        if there[0] < there[2] and there[1] < there[3] and solid.crop(tuple(there)).getbbox():
            raise ValueError(f"{path.name} would stand over the words of the {fmt} cover: name another photograph")
    return left, top, wide * scale, tall * scale


def document(facts, fmt, size):
    """One v5 page with his face: the picked thumbnail words, the official mark, the series colour, and his cutout as it is."""
    from cover_facts import SERIES
    from datetime import date
    import layout
    said = words(facts)
    if not said or len(" ".join(said).split()) > MOST_WORDS:
        raise ValueError(f"a face cover holds at most {MOST_WORDS} words (thumbs.headline), and this piece has {len(' '.join(said).split())}")
    photo, _ = photo_of(facts)
    left, top, wide, tall = placed(photo, fmt, size)
    colour, when, hot = SERIES[facts["subchannel"]], date.fromisoformat(facts["date"]), (facts.get("image_led") or {}).get("kicker_accent_line")
    body = Template((layout.TEMPLATES / f"{FAMILY}-{fmt}.html").read_text(encoding="utf-8")).substitute(
        colour=colour, series=escape(facts["subchannel"]), date=f"{when:%a} {when.day} {when:%b}".upper(), wordmark=layout.wordmark(False),
        photo=layout.image_uri(photo), left=round(left, 2), top=round(top, 2), wide=round(wide, 2), tall=round(tall, 2),
        headline="".join(f'<div style="color:{colour if n == hot else "#F4EFE4"}">{escape(line)}</div>' for n, line in enumerate(said)))
    return (f'<!doctype html><html><head><meta charset="utf-8"><style>:root{{--W:{size[0]}px;--H:{size[1]}px;--series:{colour}}}{layout.stylesheet()}</style></head>'
            f'<body>{body}<script>{(layout.TEMPLATES / "fit.js").read_text(encoding="utf-8")}</script></body></html>')


def recorded(folder):
    """{sha256: {"asset", "channels", "piece"}} of the covers with his face a folder holds, by the receipt make_covers.py wrote for them. A
    receipt that did not pass, says another look, family or channel, or names no photograph of his, records none."""
    sys.path[:0] = [str(Path(__file__).resolve().parent)] if str(Path(__file__).resolve().parent) not in sys.path else []
    import cover_outputs
    out = {}
    for home in (Path(folder), Path(folder) / FOLDER):
        for name in RECEIPTS:
            try:
                data = cover_outputs.receipt(home / name)
                photo = data["inputs"]["his_photo"]
                if data.get("look") != plan()["look"] or set(data["families"].values()) != {FAMILY} or not (photo["file"] and len(photo["sha256"]) == 64):
                    continue
                rows = [row for row in data["files"] if row.get("sha256") and row["format"] in ASSETS and row.get("his_face") == entry(row["format"])]
            except (OSError, ValueError, KeyError, TypeError, AttributeError):
                continue
            out.update({row["sha256"]: {"asset": ASSETS[row["format"]], "channels": row["his_face"]["channels"], "piece": data.get("piece_id"), "file": row["file"]}
                        for row in rows})
    return out


def drawn_in_v5(folder):
    """The sha256 of every picture a folder's receipts say they drew in v5. A receipt that names no look is one."""
    out = set()
    for name in V5_RECEIPTS:
        try:
            data = json.loads((Path(folder) / name).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(data, dict) and data.get("look") in (None, "v5"):
            out |= {row["sha256"] for key in ("files", "slides") for row in data.get(key) or [] if isinstance(row, dict) and row.get("sha256")}
    return out


def misplaced(assets, channels, faces, piece=None):
    """Why covers with his face may not stand where a manifest puts them, or []. `assets` is {name: sha256}, `faces` what `recorded` found."""
    out, names = [], set(ASSETS.values())
    for name, sha in assets.items():
        face = faces.get(sha)
        if name in names and not face:
            out.append(f"{name}: no receipt says make_covers.py drew this file as a cover with his face. Draw it with the piece's covers (image_led.his_face), and "
                       'name their folder under "receipts"')
        if not face:
            continue
        if face["asset"] != name:
            out.append(f"{name}: this file is a cover with his face, and its name in the manifest is {face['asset']}")
        if piece and face["piece"] and face["piece"] != piece:
            out.append(f"{name}: this cover with his face was drawn for another piece")
        shown = [ch for ch, post in channels.items() if isinstance(post, dict)
                 and (name in (post.get("assets") or []) or isinstance(post.get("cover"), dict) and post["cover"].get("asset") == name)]
        wrong = [ch for ch in shown if ch not in face["channels"]]
        if wrong:
            out.append(f"{name}: the cover plan puts no cover with his face on {', '.join(wrong)}. It puts one on {', '.join(face['channels'])}")
        test = "youtube" in channels and "youtube" in face["channels"]
        if not shown and not test:
            out.append(f"{name}: no channel here that the cover plan gives his face to uses this cover")
        if test and (not shown or "youtube" in shown) and "thumb_wide" not in assets:
            out.append(f"{name}: his face is one arm of the YouTube cover test, and the other arm, the piece's own thumb_wide, is not here")
    return out
