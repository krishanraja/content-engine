import { createHash } from 'node:crypto'
import { spawnSync } from 'node:child_process'
import { mkdtempSync, mkdirSync, readFileSync, rmdirSync, rmSync, symlinkSync, unlinkSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { afterAll, describe, expect, it, vi } from 'vitest'

// Every test here runs a Python self-test as a child process. On a loaded Windows runner (CI runs 238 files at once)
// Python's start alone can pass vitest's 5 s default, as build.py --self-test did on 6 Nov 2026 (it takes under a
// second here), so these get the minute the repository's other subprocess tests are given.
vi.setConfig({ testTimeout: 60_000 })

vi.hoisted(() => {
  // The voice checks load the engine's content module. A dead local address,
  // so nothing here can reach a real database whatever the shell holds.
  process.env.SUPABASE_URL = 'http://127.0.0.1:9'
  process.env.SUPABASE_SERVICE_ROLE_KEY = 'not-a-key'
})

import { notXYConstructions } from '../../apps/control-plane/api/_judges/deterministic.js'

// scripts/post-pack: one post's launch set sorted into its folder for Krish's
// asset library, and sent to the engine for his machine to write into Drive.
// Krish, 2026-10-06: "I want every single asset in there, permanent and for
// individual posts, categorized properly, clear what to use them for, and
// every new post gets its own new folder with all assets including the
// article HTML I can copy paste, video scripts, etc etc".

const ROOT = join(__dirname, '..', '..')
const PY = process.platform === 'win32' ? 'python' : 'python3'
// No test here may reach the engine: no key, and an address that cannot resolve.
const env: NodeJS.ProcessEnv = { ...process.env, ENGINE_BASE_URL: 'https://engine.invalid' }
delete env.ENGINE_OPERATOR_TOKEN
const work = mkdtempSync(join(tmpdir(), 'post-pack-test-'))
afterAll(() => rmSync(work, { recursive: true, force: true }))

function run(script: string, args: string[]) {
  return spawnSync(PY, [join(ROOT, 'scripts', 'post-pack', script), ...args], { encoding: 'utf8', env, cwd: work })
}

describe('the post pack tools check themselves', () => {
  it('build.py --self-test: the shared cases, the naming and a build', () => {
    const result = run('build.py', ['--self-test'])
    expect(result.status, result.stderr).toBe(0)
    expect(result.stdout).toMatch(/post-pack self-test passed: \d+ checks/)
  })

  it('story_check.py --self-test: the Higgsfield failures are refused, a good script passes', () => {
    const result = run('story_check.py', ['--self-test'])
    expect(result.status, result.stderr).toBe(0)
    expect(result.stdout).toMatch(/story check self-test passed: \d+ checks/)
  })

  it('visual_gate.py --self-test: logos for every named company, real pages for a volume piece, the house cover (VISUAL_EVIDENCE)', () => {
    const result = run('visual_gate.py', ['--self-test'])
    expect(result.status, result.stderr).toBe(0)
    expect(result.stdout).toMatch(/visual gate self-test passed/)
  })

  it('publish_kit.py --self-test: one Substack video post, then every channel in order (docs/AMPLIFICATION.md)', () => {
    const result = run('publish_kit.py', ['--self-test'])
    expect(result.status, result.stderr).toBe(0)
    expect(result.stdout).toMatch(/publish kit self-test passed/)
  })

  it('send.py --self-test: planning and sending against a stand-in engine', () => {
    const result = run('send.py', ['--self-test'])
    expect(result.status, result.stderr).toBe(0)
    expect(result.stdout).toMatch(/send self-test passed: \d+ checks/)
  })

  it('recording.py --self-test: finding, waiting for and checking a recording against a stand-in', () => {
    const result = run('recording.py', ['--self-test'])
    expect(result.status, result.stderr).toBe(0)
    expect(result.stdout).toMatch(/recording self-test passed: \d+ checks/)
  })
})

describe('the recordings lane, from a cloud session', () => {
  // Krish, 2026-10-06, after a session told him it could not reach his file:
  // "figure out how to never make that error again".
  it('recording.py without a key says what to do, and fetches nothing', () => {
    const result = run('recording.py', ['get', 'take 1.mp4', '--out', join(work, 'recordings')])
    if (process.platform !== 'win32') {
      expect(result.status).not.toBe(0)
      expect(result.stderr).toContain('Set ENGINE_OPERATOR_TOKEN')
    }
    expect(result.stdout).not.toContain('fetched')
  })

  it('its help and its refusals say which step failed, and never that a recording cannot be reached', () => {
    const source = readFileSync(join(ROOT, 'scripts', 'post-pack', 'recording.py'), 'utf8')
    expect(source).toContain('recordings-upload.log')
    expect(source).toContain('Never tell Krish a recording cannot be reached.')
    expect(source).not.toMatch(/[\u2013\u2014]/)
    expect(notXYConstructions(source)).toEqual([])
  })
})

describe('a pack Krish reads', () => {
  const post = {
    date: '2026-10-07', subchannel: 'under.the.hood', subject: 'Why Koa works',
    headline: 'Salesforce built a small model for one job. Should you?',
    links: { Substack: 'https://home.makeyourmindup.ai/p/why-koa-works' },
    files: [
      { kind: 'substack-copy', file: 'substack.html' },
      { kind: 'web-page', file: 'page.html' },
      { kind: 'fact-checked-text', file: 'body.md' },
      { kind: 'email-pictures-off', file: 'email-pictures-off.html' },
      { kind: 'cover', file: 'cover.png' },
      { kind: 'cover-crops', file: 'cover-crops.png' },
      { kind: 'phone-check', file: 'phone-images.png' },
      { kind: 'image', file: 'stack.png' },
      { kind: 'share-card', file: 'card.png' },
      { kind: 'video-script', file: 'script.md' },
      { kind: 'video', shape: 'tall', file: 'v-9x16.mp4' },
      { kind: 'video', shape: 'wide', file: 'v-16x9.mp4' },
      // A thumbnail for every video size, every time (Krish, 2026-10-12).
      { kind: 'thumbnail', shape: 'tall', file: 'thumbs/thumb-tall-1080x1920.jpg' },
      { kind: 'thumbnail', shape: 'wide', file: 'thumbs/thumb-wide-1280x720.jpg' },
      { kind: 'captions', file: 'captions.srt' },
      { kind: 'linkedin-post', text: 'One line for LinkedIn.' },
      { kind: 'linkedin-card', file: 'card.png' },
    ],
  }

  it('says what every file is for in plain words, with no long dashes and no "Not X, Y"', () => {
    for (const name of ['substack.html', 'page.html', 'body.md', 'email-pictures-off.html', 'cover.png', 'cover-crops.png',
      'phone-images.png', 'stack.png', 'card.png', 'script.md', 'v-9x16.mp4', 'v-16x9.mp4', 'captions.srt']) {
      writeFileSync(join(work, name), name)
    }
    // A picture must be whole to be packed (edge check, 2026-10-07): a plain one is.
    writeFileSync(join(work, 'stack.png'), Buffer.from('iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAIAAACQkWg2AAAAGUlEQVR4nGPcvuw/AymAiSTVoxpGNQwpDQBpOQJ8Y386+gAAAABJRU5ErkJggg==', 'base64'))
    // A script must pass the story check to be packed (walk log F75). It opens straight on the hook, with no
    // series line (house rule SERIES_OPENER, Krish, 2026-10-21); a short one has no room for the close (SCRIPT_CLOSE).
    writeFileSync(join(work, 'script.md'), "I put Koa and the old way head to head.\n\nWhy does this matter? Say this.\n")
    // the house drawer's receipt beside the cover, so the visual gate takes it (visual_gate.py)
    writeFileSync(join(work, 'cover.json'), JSON.stringify({ sha256: createHash('sha256').update(readFileSync(join(work, 'cover.png'))).digest('hex'), template: 'receipt', proof: { html: { path: 'figure.html' } }, portrait: false, rows: [] }))
    // A cover for every place it is shown, beside cover.png with its receipt (scripts/pages/build.py --cover).
    for (const [w, h] of [[1200, 630], [1200, 675], [1080, 1080], [1080, 1920]]) {
      const file = `cover-${w}x${h}.png`
      const drawnCover = spawnSync(PY, ['-c', 'import sys; from PIL import Image; Image.new("RGB", (int(sys.argv[2]), int(sys.argv[3]))).save(sys.argv[1])', join(work, file), String(w), String(h)], { encoding: 'utf8' })
      expect(drawnCover.status, drawnCover.stderr).toBe(0)
      writeFileSync(join(work, `cover-${w}x${h}.json`), JSON.stringify({ sha256: createHash('sha256').update(readFileSync(join(work, file))).digest('hex'), template: 'receipt', proof: { html: { path: 'figure.html' } }, portrait: false, rows: [] }))
    }
    // Each thumbnail at its size, with the drawer's receipt (scripts/pages/build.py --thumbs).
    mkdirSync(join(work, 'thumbs'))
    const drawn = spawnSync(PY, ['-c', 'import sys; from PIL import Image; Image.new("RGB", (1280, 720)).save(sys.argv[1]); Image.new("RGB", (1080, 1920)).save(sys.argv[2])',
      join(work, 'thumbs', 'thumb-wide-1280x720.jpg'), join(work, 'thumbs', 'thumb-tall-1080x1920.jpg')], { encoding: 'utf8' })
    expect(drawn.status, drawn.stderr).toBe(0)
    const hash = (name: string) => createHash('sha256').update(readFileSync(join(work, 'thumbs', name))).digest('hex')
    writeFileSync(join(work, 'thumbs', 'thumbs.json'), JSON.stringify({ template: 'receipt', proof: { html: { path: 'figure.html' } }, portrait: false, logos: [], files: [
      { file: 'thumb-wide-1280x720.jpg', shape: 'wide', sha256: hash('thumb-wide-1280x720.jpg') },
      { file: 'thumb-tall-1080x1920.jpg', shape: 'tall', sha256: hash('thumb-tall-1080x1920.jpg') },
    ] }))
    writeFileSync(join(work, 'post.json'), JSON.stringify(post))
    const out = join(work, 'packs')
    mkdirSync(out)
    const result = run('build.py', ['post.json', '--out', out])
    expect(result.status, result.stderr).toBe(0)
    const folder = '2026-10-07 Wed under.the.hood - Why Koa works'
    const readme = readFileSync(join(out, folder, 'READ ME.txt'), 'utf8')
    expect(readme.startsWith('Why Koa works\nunder.the.hood, Wednesday 7 October 2026\n')).toBe(true)
    for (const section of ['1 Article', '2 Covers and images', '3 Video', '4 Social']) expect(readme).toContain(`\n${section}\n`)
    expect(readme).toContain('- Why Koa works - tall 9x16 - Shorts, Reels, TikTok, LinkedIn.mp4')
    expect(readme).toContain('- Why Koa works - wide 16x9 - YouTube, Substack.mp4')
    expect(readme).toContain('- Why Koa works - wide 16x9 - thumbnail.jpg\n  The thumbnail for the wide 16:9 video. Set it as the YouTube thumbnail')
    expect(readme).toContain('- Why Koa works - tall 9x16 - thumbnail.jpg\n  The thumbnail for the tall 9:16 video. Set it as the cover on Reels and TikTok.')
    expect(readme).not.toMatch(/[\u2013\u2014]/)
    expect(notXYConstructions(readme)).toEqual([])
    const manifest = JSON.parse(readFileSync(join(out, folder, '.pack.json'), 'utf8')) as { library_prefix: string; files: Array<{ path: string; purpose: string }> }
    expect(manifest.library_prefix).toBe(`3 Posts/${folder}`)
    expect(manifest.files).toHaveLength(22) // with a cover for every place it is shown, added from beside cover.png
    for (const name of ['substack-cover-1200x630.png', 'substack-feed-1200x800.png', 'share-card-1200x675.png', 'square-1080x1080.png',
      'vertical-cover-1080x1920-shorts-tiktok-reels.png']) {
      expect(manifest.files.map((f: { path: string }) => f.path)).toContain(`2 Covers and images/${name}`)
    }
    for (const item of manifest.files) {
      expect(item.purpose.length).toBeGreaterThan(10)
      expect(item.purpose.length).toBeLessThanOrEqual(200)
      expect(notXYConstructions(item.purpose)).toEqual([])
    }

    const dry = run('send.py', [join(out, folder), '--dry-run'])
    expect(dry.status, dry.stderr).toBe(0)
    expect(dry.stdout).toContain(`3 Posts/${folder}/1 Article/substack-copy.html`)
    expect(dry.stdout).toContain('22 files would be sent. Nothing was sent.')
  })

  it('recognises the output directory by either Windows spelling and refuses a redirected pack', () => {
    const out = join(work, 'long output directory')
    const folder = '2026-10-07 Wed under.the.hood - Why Koa works'
    const input = join(work, 'path-check.json')
    const article = (text: string) => {
      writeFileSync(input, JSON.stringify({ ...post, files: [{ kind: 'fact-checked-text', text }] }))
      const built = run('build.py', [input, '--out', out, '--replace'])
      expect(built.status, built.stderr).toBe(0)
    }
    article('There were 42 entries.')
    const original = readFileSync(join(out, folder, '.pack.json'))
    const code = createHash('sha256').update(original).digest('hex').slice(0, 12)
    // NTFS returns the original spelling on volumes where short names are off.
    let parent = out
    if (process.platform === 'win32') {
      const short = spawnSync(PY, ['-c', [
        'import ctypes, json, sys',
        'buf = ctypes.create_unicode_buffer(32768)',
        'n = ctypes.windll.kernel32.GetShortPathNameW(sys.argv[1], buf, len(buf))',
        'assert 0 < n < len(buf)',
        'print(json.dumps(buf.value))',
      ].join('\n'), out], { encoding: 'utf8', env })
      expect(short.status, short.stderr).toBe(0)
      parent = JSON.parse(short.stdout)
    }
    article('There were 24 entries.')
    const pack = join(parent, folder)
    const inspect = run('build.py', ['--inspect', pack])
    expect(inspect.status, inspect.stderr).toBe(0)
    expect(inspect.stdout).toContain('Restore ' + code)
    const dry = run('send.py', [pack, '--dry-run'])
    expect(dry.status, dry.stderr).toBe(0)
    const restored = run('build.py', ['--out', parent, '--restore', code])
    expect(restored.status, restored.stderr).toBe(0)
    expect(readFileSync(join(pack, '.pack.json'))).toEqual(original)

    const alias = join(work, 'redirected')
    symlinkSync(out, alias, process.platform === 'win32' ? 'junction' : 'dir')
    try {
      const redirected = join(alias, folder)
      const blocked = run('build.py', ['--inspect', redirected])
      expect(blocked.status).toBe(1)
      expect(blocked.stderr).toContain('Open the original directory directly.')
      expect(blocked.stderr).not.toContain('Restore ')
      expect(blocked.stderr).not.toContain('Move the damaged folder')
      expect(run('send.py', [redirected, '--dry-run']).status).not.toBe(0)
      for (const args of [['--out', alias, '--restore', code], [input, '--out', alias, '--replace']]) {
        const refused = run('build.py', args)
        expect(refused.status).not.toBe(0)
        expect(refused.stderr).toContain('Choose the original output directory.')
      }
    } finally {
      if (process.platform === 'win32') rmdirSync(alias)
      else unlinkSync(alias)
    }
    expect(readFileSync(join(pack, '.pack.json'))).toEqual(original)
  })

  it('a checked pack with no piece is refused before consulting the key', () => {
    const result = run('send.py', [join(work, 'packs', '2026-10-07 Wed under.the.hood - Why Koa works')])
    expect(result.status).not.toBe(0)
    expect(result.stderr).toContain('piece ID and current check')
    expect(result.stdout).not.toContain('sent ')
  })

  it('send.py without a key says what to do, and sends nothing', () => {
    const kit = join(work, 'unbound-kit')
    mkdirSync(kit)
    writeFileSync(join(kit, 'readme.txt'), 'Synthetic kit')
    const result = run('send.py', ['--brand-kit', kit])
    if (process.platform !== 'win32') {
      expect(result.status).not.toBe(0)
      expect(result.stderr).toContain('Set ENGINE_OPERATOR_TOKEN')
    }
    expect(result.stdout).not.toContain('sent ')
  })
})
