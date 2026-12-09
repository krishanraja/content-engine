Status: Built and committed on a branch, not merged: the Substack cover's 3:2 crop is measured on every render (scripts/covers/cover_outputs.py `crop_3x2`, the central 945 px of 1200, x 127.5 to 1072.5) and recorded as `crop_3x2` on the Substack row of covers.json. It holds nothing yet: `SUBSTACK_3X2_HOLDS` is off, because every wide template sets its words from x 60 and switching it on now would hold every cover.
Changed: a word Substack's 3:2 crop cuts was invisible to the cover gate; now each render names it.
Next: Krish approves a 3:2 Substack template in the locked Library, then `SUBSTACK_3X2_HOLDS` is set to True in cover_outputs.py.
North Star check (2026-12-08): holds.
