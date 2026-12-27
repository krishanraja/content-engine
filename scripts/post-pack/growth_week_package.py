#!/usr/bin/env python3
"""growth_week_package: hold a weekly package to the growth repository's own checker.

krishanraja/growth-makeyourmindup reads the package from GET /api/board/<Monday>/week-package, which works it out from
the board's records at that moment (apps/control-plane/api/board/_weekPackage.ts; docs/GROWTH-HANDOFF.md, "The weekly
package"). This runs that repository's own code over a saved answer, from a checkout of it, so the two sides can be
compared without a copy of its rules here. It reads two things and changes nothing.

    python3 scripts/post-pack/growth_week_package.py PACKAGE.json --growth GROWTH_CHECKOUT

Exit 0 taken, 1 refused, 2 could not be checked. A package holds captions and Drive ids and this repository is public:
save one outside the repository or under .cache/. What is printed is growth's own reason code, never what is in it.
"""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import subprocess
import sys

# Growth's own code, run in its own process from its own checkout: its closed shape, then its planner's idea rules. A
# carousel of a past piece comes from Growth's own backlog, so the package names it without listing it as an idea.
GROWTH_CHECK = '''
import json, sys
from engine import mix
from engine.run import weekplan
p = json.load(open(sys.argv[1], encoding="utf-8"))
try:
    weekplan.check_package(p)
except weekplan.PackageRejected as error:
    print("growth refuses it: " + error.code); sys.exit(1)
rules = json.load(open("mix.json", encoding="utf-8"))
week, seen = mix.week_days(p["week_of"]), set()
for name, lane in rules["lanes"].items():
    if lane.get("source") != "ideas": continue
    pool, refused = mix.idea_pool(p["ideas"], name, lane, week)
    if refused: print("growth refuses an idea: " + refused[0]["why"]); sys.exit(1)
    seen |= {c["concept_id"] for c in pool}
if any(not c.startswith("carousel-") for c in set(p["mocks"]) - seen):
    print("growth does not know a post by its name"); sys.exit(1)
'''


class NotChecked(Exception):
    """The checkout or the file could not be used: exit 2."""


def growth_check(path, checkout):
    """[] when Growth's own checker takes the package, else what it said."""
    checkout = Path(checkout).resolve()
    if not (checkout / 'engine' / 'run' / 'weekplan.py').is_file():
        raise NotChecked('the growth checkout has no engine/run/weekplan.py')
    run = subprocess.run([sys.executable, '-c', GROWTH_CHECK, str(Path(path).resolve())], cwd=checkout, capture_output=True, text=True,
                         env={**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'})
    if run.returncode == 0:
        return []
    if run.returncode == 1 and run.stdout.startswith('growth '):
        return [run.stdout.strip()]
    raise NotChecked("the growth repository's own checker could not run on this file")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('package')
    ap.add_argument('--growth', required=True, help='a checkout of krishanraja/growth-makeyourmindup')
    a = ap.parse_args(argv)
    try:
        said = growth_check(a.package, a.growth)
    except NotChecked as error:
        print(error, file=sys.stderr)
        return 2
    print(said[0] if said else "The growth repository's own checker takes this package.")
    return 1 if said else 0


if __name__ == '__main__':
    sys.exit(main())
