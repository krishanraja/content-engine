"""Invoke the shared FormatMaster renderer; no per-piece render code."""
from __future__ import annotations

import math
import subprocess
import sys
from pathlib import Path

from .common import ROOT, load_json, sha256_file
from .compile import source


def check_asset_hashes(spec: dict, assets_dir: str | Path) -> None:
    """Verify declared hashes for all staged spec assets before rendering."""
    for asset in spec.get('assets', []):
        if not asset.get('sha256'):
            continue
        staged = Path(source(asset['path'], assets_dir))
        if staged.exists() and (not staged.is_file() or sha256_file(staged) != asset['sha256']):
            raise ValueError(f'asset {asset["id"]}: sha256 mismatch')


def render(props_path: str | Path, out_mp4: str | Path, scale: float = 1.0) -> None:
    if not math.isfinite(scale) or scale <= 0:
        raise ValueError('scale must be finite and positive')
    subprocess.run(['node', str(ROOT / 'apps/renderer/scripts/ve-render.mjs'),
                    str(Path(props_path).resolve()), str(Path(out_mp4).resolve()), '--scale', str(scale)],
                   cwd=ROOT, check=True)
    if Path(out_mp4).is_file():
        keep_claims(props_path, out_mp4)


def landing_claims(props_path: str | Path) -> list | None:
    """What a cut in the News Bill look prints on its landing, from the compile that wrote these exact props, or None when no
    such compile is beside them."""
    props_path = Path(props_path)
    try:
        report = load_json(props_path.with_name(f'compile.{load_json(props_path).get("cutId")}.json'))
    except (OSError, ValueError):
        return None
    return report.get('landing_claims') if report.get('props_sha256') == sha256_file(props_path) else None


def keep_claims(props_path: str | Path, out_mp4: str | Path) -> None:
    """A cut in the News Bill look says so inside its own file, with its cards beside it, so no route files it unread
    (scripts/covers/bill_cards.py). A cut in any other look is not touched. One whose claims are not on record is marked too,
    and no route files it until it is compiled and rendered again."""
    if load_json(props_path).get('look') != 'news-bill':
        return
    sys.path.insert(0, str(ROOT / 'scripts' / 'covers'))
    import bill_cards  # noqa: PLC0415
    claims = landing_claims(props_path)
    if claims is None:
        bill_cards.mark(out_mp4, ['its landing is on no record'])
    else:
        bill_cards.beside(out_mp4, claims)
