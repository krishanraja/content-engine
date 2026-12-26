#!/usr/bin/env node
/** Open a page in the browser Remotion renders with, stop it at chosen moments and read it (ve qc --page;
 *  scripts/velib/qc_page.py writes the plan and judges what comes back).
 *
 *  The page is either a cut's own composition, built from its compiled props exactly as ve-render.mjs builds it
 *  (--props), or one plain HTML file (--html), which is how the checks are proved on a page with planted faults and how
 *  a Library template can be read. At each moment in the plan it reads the words on the page (page-inventory.browser.js)
 *  and, where the plan asks, runs the two HyperFrames inspection scripts held in vendor/hyperframes-audit/: the layout
 *  audit, and the contrast audit, which hides each text's own paint so that one screenshot shows what is behind it.
 *
 *  It writes <out>/page-audit.json and one PNG per contrast sample. It judges nothing and changes no file of the cut.
 *
 *    node apps/renderer/scripts/ve-page-audit.mjs --props <props.json> --plan <plan.json> --out <dir>
 *    node apps/renderer/scripts/ve-page-audit.mjs --html <page.html> --plan <plan.json> --out <dir>
 *
 *  plan.json: { fps, width, height, tolerance, prose_coverage_floor, samples: [{ frame, audit }] }
 *  (width and height are read only with --html; a composition brings its own). */
import { createRequire } from 'node:module'
import { readFile, writeFile, mkdir, mkdtemp, rm } from 'node:fs/promises'
import { tmpdir } from 'node:os'
import path from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'
import { browserExecutable, renderClock, stageRenderAssets } from './ve-render.mjs'

const here = path.dirname(fileURLToPath(import.meta.url))
const root = path.resolve(here, '../../..')
export const VENDOR = path.join(root, 'vendor/hyperframes-audit')
const TIMEOUT = 120000

/** The three page scripts as source text: the two vendored ones, byte for byte, and this repository's inventory. */
export async function pageScripts(vendor = VENDOR) {
  const [layout, contrast, inventory] = await Promise.all([
    readFile(path.join(vendor, 'layout-audit.browser.js'), 'utf8'),
    readFile(path.join(vendor, 'contrast-audit.browser.js'), 'utf8'),
    readFile(path.join(here, 'page-inventory.browser.js'), 'utf8'),
  ])
  return { layout, contrast, inventory }
}

export function parseArgs(argv) {
  const args = {}
  for (let i = 0; i < argv.length; i += 2) {
    const key = argv[i]
    if (!['--props', '--html', '--plan', '--out'].includes(key) || argv[i + 1] === undefined) {
      throw new Error('usage: ve-page-audit.mjs (--props <props.json> | --html <page.html>) --plan <plan.json> --out <dir>')
    }
    args[key.slice(2)] = argv[i + 1]
  }
  if (!args.plan || !args.out || Boolean(args.props) === Boolean(args.html)) {
    throw new Error('usage: ve-page-audit.mjs (--props <props.json> | --html <page.html>) --plan <plan.json> --out <dir>')
  }
  return args
}

export function checkPlan(plan) {
  if (!plan || !Array.isArray(plan.samples) || !plan.samples.length) throw new Error('the plan names no moment to read')
  if (!(Number(plan.fps) > 0)) throw new Error('the plan needs the frame rate (fps)')
  for (const sample of plan.samples) {
    if (!Number.isInteger(sample.frame) || sample.frame < 0) throw new Error(`a plan frame must be a whole number from 0: ${sample.frame}`)
  }
  return plan
}

/** Run an expression in the page and return its value. */
async function evaluate(page, expression) {
  const { value } = await page._client().send('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true })
  if (value.exceptionDetails) {
    const detail = value.exceptionDetails.exception?.description ?? value.exceptionDetails.text
    throw new Error(`the page refused a script: ${String(detail).split('\n')[0]}`)
  }
  return value.result.value
}

async function screenshot(page, width, height, file) {
  const { value } = await page._client().send('Page.captureScreenshot', {
    format: 'png', clip: { x: 0, y: 0, width, height, scale: 1 }, captureBeyondViewport: true, fromSurface: true })
  await writeFile(file, Buffer.from(value.data, 'base64'))
}

/** Read the page as it stands: its words always, the two audits when asked. The contrast audit hides text paint, so
 *  its restore runs whatever happens between the hide and the screenshot. */
export async function readPage(page, { time, audit, width, height, tolerance, proseCoverageFloor, shot }) {
  const out = { texts: await evaluate(page, 'window.__vePageInventory({})') }
  if (!audit) return out
  const options = JSON.stringify({ time, tolerance, proseCoverageFloor, faces: false })
  out.layout = await evaluate(page, `window.__hyperframesLayoutAudit(${options})`)
  try {
    out.contrast = await evaluate(page, 'window.__contrastAuditPrepare()')
    await screenshot(page, width, height, shot)
    out.contrast_shot = path.basename(shot)
  } finally {
    await evaluate(page, 'window.__contrastAuditRestoreIfPending()')
  }
  return out
}

async function inject(page, scripts) {
  for (const source of [scripts.inventory, scripts.layout, scripts.contrast]) await evaluate(page, `${source}\n;undefined`)
}

/** Stop a plain page at a time in seconds: its own drawFrame(t) or __veSeek(t) when it has one, else every CSS and Web
 *  Animation paused at that time. */
const SEEK = `(async (t) => {
  if (typeof window.drawFrame === 'function') { await window.drawFrame(t); return 'drawFrame' }
  if (typeof window.__veSeek === 'function') { await window.__veSeek(t); return '__veSeek' }
  for (const a of document.getAnimations()) { a.pause(); a.currentTime = t * 1000 }
  await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))
  return 'animations'
})`

async function openPage(executable) {
  const { openBrowser } = await import('@remotion/renderer')
  const browser = await openBrowser('chrome', { browserExecutable: executable, chromiumOptions: { gl: 'swangle' }, forceDeviceScaleFactor: 1 })
  const page = await browser.newPage({ context: () => null, logLevel: 'error', indent: false, pageIndex: 0,
    onBrowserLog: null, onLog: () => undefined })
  return { browser, page }
}

async function auditHtml(args, plan, scripts, out) {
  const width = Number(plan.width) || 1080, height = Number(plan.height) || 1920
  const { browser, page } = await openPage(await browserExecutable())
  try {
    await page.setViewport({ width, height, deviceScaleFactor: 1 })
    await page.goto({ url: pathToFileURL(path.resolve(args.html)).href, timeout: TIMEOUT })
    await evaluate(page, 'document.fonts ? document.fonts.ready.then(() => true) : true')
    await inject(page, scripts)
    const samples = []
    let seekBy = null
    for (const sample of plan.samples) {
      const time = sample.frame / plan.fps
      seekBy = await evaluate(page, `${SEEK}(${time})`)
      samples.push({ frame: sample.frame, time_s: time, ...await readPage(page, { time, audit: Boolean(sample.audit), width, height,
        tolerance: plan.tolerance, proseCoverageFloor: plan.prose_coverage_floor,
        shot: path.join(out, `contrast-${String(sample.frame).padStart(6, '0')}.png`) }) })
    }
    return { mode: 'html', page: path.resolve(args.html), seek: seekBy, width, height, samples }
  } finally {
    await browser.close({ silent: true })
  }
}

async function auditProps(args, plan, scripts, out) {
  const require = createRequire(import.meta.url)
  const { tsImport } = await import('tsx/esm/api')
  const { bundle } = await import('@remotion/bundler')
  const { selectComposition, RenderInternals } = await import('@remotion/renderer')
  // The two steps that put a composition on a page at one frame are not part of Remotion's public interface, so they
  // are taken from the installed package by path. package.json pins the version; a release that moves them fails here
  // by name, before any page is read.
  const dist = path.join(path.dirname(require.resolve('@remotion/renderer/package.json')), 'dist')
  const { setPropsAndEnv } = require(path.join(dist, 'set-props-and-env.js'))
  const { seekToFrame } = require(path.join(dist, 'seek-to-frame.js'))
  if (typeof setPropsAndEnv !== 'function' || typeof seekToFrame !== 'function' || !RenderInternals?.makeOrReuseServer) {
    throw new Error('this Remotion release no longer offers the page steps the audit uses; see apps/renderer/scripts/ve-page-audit.mjs')
  }
  const { EngineRenderPropsSchema } = await tsImport('../src/engine/props.ts', import.meta.url)
  const { toAsciiProps } = await tsImport('../src/engine/transport.ts', import.meta.url)
  const { NoReactInternals } = require('remotion/no-react')
  const inputProps = EngineRenderPropsSchema.parse(JSON.parse(await readFile(args.props, 'utf8')))
  const id = inputProps.aspect === '9:16' ? 'VeFormatMasterTall' : 'VeFormatMasterWide'
  const temporary = await mkdtemp(path.join(tmpdir(), 've-page-audit-'))
  let browser, cleanupServer
  try {
    const publicDir = path.join(temporary, 'public')
    await mkdir(publicDir)
    await stageRenderAssets(inputProps, args.props, publicDir)
    const bundled = await bundle({ entryPoint: path.join(root, 'apps/renderer/src/index.ts'), publicDir, outDir: path.join(temporary, 'bundle') })
    const transportProps = toAsciiProps(inputProps)
    const executable = await browserExecutable()
    const composition = await selectComposition({ serveUrl: bundled, id, inputProps: transportProps, browserExecutable: executable, chromiumOptions: { gl: 'swangle' } })
    const clock = renderClock(inputProps)
    for (const sample of plan.samples) {
      if (sample.frame >= inputProps.durationFrames) throw new Error(`plan frame ${sample.frame} is past the cut (${inputProps.durationFrames} frames)`)
    }
    const made = await RenderInternals.makeOrReuseServer(undefined, { webpackConfigOrServeUrl: bundled, port: null,
      remotionRoot: RenderInternals.findRemotionRoot(), offthreadVideoThreads: 2, logLevel: 'error', indent: false,
      offthreadVideoCacheSizeInBytes: null, binariesDirectory: null, forceIPv4: false, sampleRate: 48000 }, { onDownload: null })
    cleanupServer = made.cleanupServer
    const opened = await openPage(executable)
    browser = opened.browser
    const page = opened.page
    page.setBrowserSourceMapGetter?.(made.server.sourceMap)
    const { width, height } = composition
    await page.setViewport({ width, height, deviceScaleFactor: 1 })
    const serialize = (data) => NoReactInternals.serializeJSONWithSpecialTypes({ data, indent: undefined, staticBase: null }).serializedString
    const first = clock.toRender(plan.samples[0].frame)
    await setPropsAndEnv({ serializedInputPropsWithCustomSchema: serialize(transportProps), envVariables: {}, page,
      serveUrl: made.server.serveUrl, initialFrame: first, timeoutInMilliseconds: TIMEOUT, proxyPort: made.server.offthreadPort,
      retriesRemaining: 2, audioEnabled: false, videoEnabled: true, indent: false, logLevel: 'error',
      onServeUrlVisited: () => undefined, isMainTab: true, mediaCacheSizeInBytes: null,
      initialMemoryAvailable: 4 * 1024 * 1024 * 1024, darkMode: false, sampleRate: 48000 })
    const mode = JSON.stringify({ type: 'composition', compositionName: id,
      serializedResolvedPropsWithSchema: serialize(composition.props), compositionDurationInFrames: clock.frames,
      compositionFps: composition.fps, compositionHeight: height, compositionWidth: width,
      compositionDefaultCodec: composition.defaultCodec, compositionDefaultOutName: composition.defaultOutName,
      compositionDefaultVideoImageFormat: composition.defaultVideoImageFormat,
      compositionDefaultPixelFormat: composition.defaultPixelFormat,
      compositionDefaultProResProfile: composition.defaultProResProfile,
      compositionDefaultSampleRate: composition.defaultSampleRate })
    await evaluate(page, `window.remotion_setBundleMode(${mode})`)
    const samples = []
    let injected = false
    for (const sample of plan.samples) {
      await seekToFrame({ frame: clock.toRender(sample.frame), page, composition: id, timeoutInMilliseconds: TIMEOUT,
        indent: false, logLevel: 'error', attempt: 0 })
      if (!injected) { await inject(page, scripts); injected = true }
      const time = sample.frame / inputProps.fps
      samples.push({ frame: sample.frame, file_frame: clock.toRender(sample.frame), time_s: time,
        ...await readPage(page, { time, audit: Boolean(sample.audit), width, height, tolerance: plan.tolerance,
          proseCoverageFloor: plan.prose_coverage_floor,
          shot: path.join(out, `contrast-${String(sample.frame).padStart(6, '0')}.png`) }) })
    }
    return { mode: 'props', page: path.resolve(args.props), composition: id, seek: 'remotion', width, height, samples }
  } finally {
    if (browser) await browser.close({ silent: true }).catch(() => undefined)
    if (cleanupServer) await cleanupServer(true).catch(() => undefined)
    await rm(temporary, { recursive: true, force: true })
  }
}

async function main() {
  const args = parseArgs(process.argv.slice(2))
  const plan = checkPlan(JSON.parse(await readFile(args.plan, 'utf8')))
  const out = path.resolve(args.out)
  await mkdir(out, { recursive: true })
  const scripts = await pageScripts()
  const result = await (args.html ? auditHtml(args, plan, scripts, out) : auditProps(args, plan, scripts, out))
  const file = path.join(out, 'page-audit.json')
  await writeFile(file, JSON.stringify({ schema: 've-page-audit/1', fps: plan.fps, ...result }, null, 1))
  console.log(`ve page audit: ${result.samples.length} moment(s) read -> ${file}`)
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  main().then(() => process.exit(process.exitCode ?? 0),
    (error) => { console.error(`ve page audit: ${error.message}`); process.exit(1) })
}
