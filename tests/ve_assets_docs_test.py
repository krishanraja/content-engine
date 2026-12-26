#!/usr/bin/env python3
"""The documents agree with the code about generated plates and about `ve assets plan`.

Three documents said compile refuses generated plates and that nothing writes assets.requests.json. The code draws a
generated asset in a photo_plate or scene_plate once it carries its tool, job id and sha256
(scripts/velib/compile.py, generated_plate_problem), and `ve assets plan` writes the request file. This test fails if
one of those stale sentences comes back."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))


class DocsTest(unittest.TestCase):
    """The documents say what the code does about generated plates (they said compile refuses them; it draws them in a
    photo_plate or scene_plate once they carry their record)."""

    def test_no_document_says_the_planner_is_not_built_or_that_compile_refuses_every_generated_plate(self):
        files = ['docs/ve/STATUS.md', '.agents/skills/ve/SKILL.md', '.claude/skills/ve/SKILL.md',
                 '.agents/skills/directed-shoot/references/post.md',
                 '.claude/agents/ve-assets.md', 'CLAUDE.md']
        for name in files:
            text = (ROOT / name).read_text(encoding='utf-8')
            for stale in ('`ve assets plan` is not built', 'Compile still refuses generated plates',
                          'No generated assets pipeline', 'nothing writes that file yet', 'nothing writes it yet'):
                self.assertNotIn(stale, text, f'{name} still says: {stale}')
        learning = next(item for item in json.loads((ROOT / 'config/learnings.json').read_text(encoding='utf-8'))['learnings']
                        if item['id'] == 'one-staging-per-cut')
        self.assertNotIn('Nothing generated in a cut', learning['means'])
        self.assertIn('metaphor', learning['means'])

    def test_the_agent_and_the_status_page_name_the_command(self):
        self.assertIn('ve.py assets plan', (ROOT / '.claude/agents/ve-assets.md').read_text(encoding='utf-8'))
        self.assertIn('ve.py assets record', (ROOT / 'docs/ve/STATUS.md').read_text(encoding='utf-8'))


if __name__ == '__main__':
    unittest.main()
