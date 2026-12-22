import { spawnSync } from 'node:child_process'
import { mkdtempSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { describe, expect, it } from 'vitest'

// The guards on every failure Krish raised (config/failures.json), run on
// every push. Krish, 2026-10-14: "how are you going to ensure all this stuff
// and all the other issues we've had today can never be had again in a 100%
// guaranteed durable way?"

const ROOT = join(__dirname, '..')
const PY = process.platform === 'win32' ? 'python' : 'python3'
const py = (args: string[], input?: string) =>
  spawnSync(PY, args, { cwd: ROOT, encoding: 'utf8', input, env: { ...process.env, PYTHONIOENCODING: 'utf-8' } })

describe('the engine gates', () => {
  for (const [name, args] of [
    ['every failure in the register still has its guard', ['scripts/check_failures.py']],
    ['the title gate', ['scripts/post-pack/title_check.py', '--self-test']],
    ['the engine stamp', ['scripts/post-pack/engine_stamp.py']],
    ['the publish page', ['scripts/post-pack/publish_manager.py', '--self-test']],
    ['the article keeps its pictures: pack figures fed in, zero or stray pictures refused (Krish, 2026-10-31)', ['tests/publish_figures_test.py']],
    ['an article figure carries no mark, names its picture form and says nothing the article does not (Krish, 2026-11-19)', ['tests/article_figure_test.py']],
    ['the making record, drive-link and thumbnails', ['scripts/post-pack/making.py', '--self-test']],
    ['an edited article keeps its last verified pack and holds stale derivatives', ['tests/post_pack_recovery_test.py']],
    ['the working-files lane never sends its own list, or the copy the library sync keeps beside it, again (the loop of 30 Oct to 27 Nov 2026)', ['scripts/post-pack/working.py', '--self-test']],
    ['one spine per piece', ['scripts/post-pack/spine_check.py', '--self-test']],
    ['the style references: cuts, zooms and the ledger', ['scripts/quick-edit/references.py', '--self-test']],
    ['the cover drawer and thumbnails', ['scripts/pages/build.py', '--self-test']],
    ['series colours belong to the weekly piece and what carries it; every other cover, any day, wears none, and nothing sits on the words (Krish, 2026-11-04); one series skin a week, rotating through all nine (Krish, 2026-11-05)', ['tests/series_colour_test.py']],
    ['a generated carousel cover shows the house robot or no robot (Krish, 2026-11-05)', ['scripts/post-pack/cover_scene.py', 'self-test']],
    ['skill cores keep under their byte caps (W2.12)', ['scripts/check_skill_core.py', '--self-test']],
    ['a post folder is bound to its piece, frozen at the first send, and a spread piece is reported (W3.5)', ['scripts/post-pack/post_binding.py', 'self-test']],
    ['the rejection floor reader (AGENTS.md rule 20)', ['scripts/floor.py', '--self-test']],
    ['the rejection floor file, when it is there, is whole', ['scripts/floor.py', '--check']],
    ['the book\'s floor is only standards he set for prose formats, named when one leaves, and the engine\'s own maker wins (Ruling, Krish, 2026-12-03)', ['tests/floor_book_test.py']],
    ['Saturday is good-news carousels of varied, non-medical-led good news; memes, explainers and repeats never reach it (Krish, 2026-11-19)', ['tests/good_news_test.py']],
    ['the bar: the reference cuts Krish named, their page, and floor.py printing them first for every video maker', ['tests/floor_bar_test.py']],
    ['the floor blocks on his eight nevers alone, and a test reject shows for short_video (W2.10)', ['tests/floor_blocking_test.py']],
    ['the one-sitting floor sort is a proposal: patterns to him, one-offs as dated examples (W2.10)', ['scripts/floor_sort.py', '--self-test']],
    ['video transcript clocks, word cues, continuous music and delivery evidence', ['tests/quick_edit_quality_test.py']],
    ['the words gate: no content word he said is lost from a cut (chopped-words-published, open until calibrated)', ['tests/quick_edit_words_gate_test.py']],
    ['the production run files each cut with its receipt and stops loudly when a gate holds it', ['tests/quick_edit_produce_day_test.py']],
    ['a hand-built cut is filed only with Krish\'s words on those exact bytes (Ruling, Krish, 2026-11-11)', ['tests/hand_built_cuts_test.py']],
    ['the ten-second swipe: every carousel card a whole sentence with its picture, the story under ten seconds, no jargon, read back by fresh readers (Krish, 2026-11-13), now history: its decks are refused', ['tests/carousel_check_test.py']],
    ['the 3-second carousel format enforced as refusals on the deck, the one make route, the board options and the manifest (Krish, 2026-11-26)', ['tests/carousel_format_test.py']],
    ['picture against sound measured from the take on every span; a hand-built or excepted cut is never filed without it (Krish, 2026-11-12)', ['tests/av_sync_test.py']],
    ['no picture smeared into stripes: ve qc picture.smeared, and a hand-built cut is never filed without its receipt (F53, 8 Nov)', ['tests/frame_smear_test.py']],
    ['the technical watch-outs: each in shape, listed per maker with what stops it, and the 6 to 8 Nov failures registered (Krish, 2026-11-17)', ['tests/failure_watch_test.py']],
    ['the calibrated cut gates: words on every aligner, joins in gaps, captions clock and renderer truth, receipts, the joins reel (W2.4)', ['tests/cutgates_test.py']],
    ['Claude model routing preserves strict skill validation', ['tests/validate_skills_test.py']],
    ['no approvals during production: the four allowed asks, skills that wait mid-production refused, final-review lines recorded (Krish, 2026-11-19)', ['tests/no_ask_guard_test.py']],
    ['the chat backstop keeps only his flagged, scrubbed lines, locally, once each (W3.3)', ['tests/taste_backstop_test.py']],
    ['the Codex token ledger: calls, tokens, child agents and the weekly limit, never words', ['tests/session_token_audit_codex_test.py']],
    ['one music bed shape in both engines, nothing keyed to his voice, and no cut filed without its bed receipt (F40, Krish 2026-11-04)', ['tests/music_bed_test.py']],
    ['ve opens only the wide whole cut of a series piece on the intro sting, only on the clip Krish approved and never skipped, his voice laid 56 frames later in the stem (Krish, 2026-11-05)', ['-m', 'unittest', 'tests.ve_compile_test.StingTest', 'tests.ve_audio_test.StingLeadTest']],
  ] as const) {
    it(name, () => {
      const r = py([...args])
      expect(r.status, r.stdout + r.stderr).toBe(0)
    }, 240_000)
  }

  it('the photo turns over each publishing day: two new photos, then the original (Krish, 2026-10-14)', () => {
    const r = py(['-c', 'import sys; sys.path.insert(0, "scripts/pages"); import brand; print(",".join(brand.portrait_for(d) for d in ["2026-10-14", "2026-10-16", "2026-10-19", "2026-10-21", "2026-10-23"]))'])
    expect(r.stdout.trim(), r.stderr).toBe('krish,krish-pointing,krish-this-guy,krish,krish-pointing')
  })

  it('the publish hook refuses every artifact publish and lets a read through', () => {
    const dir = mkdtempSync(join(tmpdir(), 'gate-'))
    const page = join(dir, 'week-board.html')
    writeFileSync(page, '<title>This Week\'s Publish Board</title>\n<p>x</p>\n')
    const hook = (input: Record<string, unknown>, tool = 'Artifact') => py(['scripts/hooks/artifact_gate.py'], JSON.stringify({ tool_name: tool, tool_input: input }))
    // Claude artifacts are retired (Krish, 2026-10-19), and so are the old board pages (Ruling, Krish, 2026-11-13).
    const retired = hook({ file_path: page, url: 'https://claude.ai/artifact/x' })
    expect(retired.status).toBe(2)
    expect(retired.stderr).toContain('scripts/post-pack/live_board.py')
    expect(hook({ action: 'pin', url: 'https://claude.ai/artifact/x' }).status).toBe(2)
    expect(hook({ action: 'set', url: 'https://claude.ai/artifact/x' }, 'ArtifactData').status).toBe(2)
    expect(hook({ action: 'read', url: 'https://claude.ai/artifact/x' }).status).toBe(0)
    expect(hook({ action: 'query', url: 'https://claude.ai/artifact/x' }, 'ArtifactData').status).toBe(0)
  })

  it('the one standards check-in artifact may be refreshed and pinned; nothing else may (Ruling, Krish, 2026-11-15)', () => {
    const hook = (input: Record<string, unknown>, tool = 'Artifact') => py(['scripts/hooks/artifact_gate.py'], JSON.stringify({ tool_name: tool, tool_input: input }))
    const checkin = 'https://claude.ai/artifact/AmaXBSHYfZMF9RUEmgcSqH'
    expect(hook({ file_path: '/tmp/checkin.html', url: checkin }).status).toBe(0)
    expect(hook({ action: 'pin', url: checkin }).status).toBe(0)
    // A new artifact, a look-alike address, a copy from elsewhere and every store write stay refused.
    expect(hook({ file_path: '/tmp/checkin.html' }).status).toBe(2)
    expect(hook({ file_path: '/tmp/x.html', url: `${checkin}x` }).status).toBe(2)
    expect(hook({ file_path: '/tmp/x.html', url: 'https://claude.ai/artifact/other' }).status).toBe(2)
    expect(hook({ action: 'set', url: checkin }, 'ArtifactData').status).toBe(2)
  })
})
