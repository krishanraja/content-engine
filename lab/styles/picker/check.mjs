// Run with a generated picker. No requests to a live board, cloud storage or the camera.
import {createRequire} from 'node:module'
import {readFileSync} from 'node:fs'
import {strict as assert} from 'node:assert'
import {execFileSync} from 'node:child_process'
import {fileURLToPath} from 'node:url'
const {chromium}=createRequire(import.meta.url)('playwright')
const html=readFileSync(process.argv[2],'utf8')
const root=fileURLToPath(new URL('../../../',import.meta.url))
const config=JSON.parse(readFileSync(root+'config/ve/pairings.json'))
const browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH})
const page=await browser.newPage({viewport:{width:1440,height:960}})
const errors=[]
page.on('pageerror',error=>errors.push(String(error)))
page.on('request',request=>{if(/^https?:/.test(request.url())) errors.push(request.url())})
page.setDefaultTimeout(6500)
const click=selector=>page.locator(selector).click()
const settle=()=>page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(()=>resolve(true)))))
const layout=async width=>{
  await page.setViewportSize({width,height:900})
  await settle()
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth), 'page wider than '+width)
}
try {
  await page.setContent(html)
  await page.evaluate(()=>document.fonts.ready)
  const buttons=page.locator('.option')
  assert.equal(await buttons.count(),config.pairings.length)
  const exports=[]
  for (const [i,pair] of config.pairings.entries()) {
    await buttons.nth(i).click()
    for(const aspect of Object.keys(pair.layouts)){
      await page.getByRole('button',{name:aspect,exact:true}).click()
      await settle()
      const stage=page.locator('.stage')
      assert.equal(await stage.locator('[data-caption-theme]').getAttribute('data-caption-theme'),pair.theme)
      assert.equal(await stage.locator('[data-measure-line]').count(),pair.stat?1:0)
      assert.equal(await stage.locator('[data-source-fold]').count(),pair.quote?1:0)
      if(pair.stat?.before)assert.match(await stage.innerText(),/£80[\s\S]*£20/)
      if(pair.stat?.denominator)assert.equal(await stage.locator('[data-share]').getAttribute('data-share'),'0.12')
      for(const time of [0,7,16,32,49,82,106,135,143]){
        await page.locator('.controls input').fill(String(time))
        const ok=await stage.evaluate(el=>{
          const frame=el.getBoundingClientRect()
          const cap=el.querySelector('[data-caption-theme]').getBoundingClientRect()
          const proof=el.querySelector('[data-region-fit]')?.getBoundingClientRect()
          return [...el.querySelectorAll('[data-bill-ground],[data-region-fit]')].every(block=>{
            const b=block.getBoundingClientRect()
            return b.width>0&&b.left>=frame.left-1&&b.right<=frame.right+1&&b.top>=frame.top-1&&b.bottom<=frame.bottom+1
          })&&(!proof||proof.bottom<=cap.top||proof.top>=cap.bottom)
        })
        assert.ok(ok,pair.id+' '+aspect+' at '+time)
      }
      const [file]=await Promise.all([page.waitForEvent('download'),click('.actions .solid')])
      exports.push([await file.path(),aspect,pair.id])
      await click('.mode button:nth-child(2)')
      assert.match(await stage.innerText().then(()=>stage.textContent()),/Eyes (40|47)%/)
      assert.equal(await stage.locator('[data-caption-theme]').count(),0)
      await click('.mode button:first-child')
      for(const width of [320,390,768,1024,1280,1440]) await layout(width)
    }
  }
  execFileSync(process.env.PYTHON || (process.platform==='win32'?'python':'python3'),['-c',`
import json, sys
sys.path.insert(0, 'scripts')
from velib.pairings import choice
for path, aspect, expected in json.load(sys.stdin):
    # Download managers can name the temporary file without its original extension.
    from pathlib import Path
    from tempfile import TemporaryDirectory
    with TemporaryDirectory() as tmp:
        f = Path(tmp) / 'preset.json'
        f.write_text(Path(path).read_text(encoding='utf8'), encoding='utf8')
        assert choice(str(f), {aspect})[0]['id'] == expected`],{cwd:root,input:JSON.stringify(exports)})
  await click('[aria-label="Restart"]')
  await page.waitForFunction(()=>Number(document.querySelector('.controls input').value)>2)
  await click('[aria-label="Pause"]')
  await click('[aria-label="Enlarge preview"]')
  await page.keyboard.press('Escape')
  assert.equal(await page.locator('.expanded').count(),0)
  await click('[aria-label="Enlarge preview"]')
  await click('.mode button:nth-child(2)')
  await click('[aria-label="Exit large view"]')
  assert.equal(await page.locator('.expanded').count(),0)
  await click('.mode button:first-child')
  await page.emulateMedia({reducedMotion:'reduce'})
  await page.locator('.controls input').fill('140')
  await click('[aria-label="Play"]')
  await page.waitForFunction(()=>document.querySelector('.controls input').value==='143' && !!document.querySelector('[aria-label="Play"]'))
  await page.emulateMedia({reducedMotion:'no-preference'})
  const picture=await page.locator('.stage').screenshot()
  await page.locator('input[type=file]').setInputFiles({name:'test.png',mimeType:'image/png',buffer:picture})
  await page.locator('.shot img').waitFor()
  await click('.try')
  assert.equal(await page.locator('.shot img').count(),0)
  await click('nav button:last-child')
  for (const [i,count] of [50,50,10].entries()) {
    await page.locator('.searchbar button').nth(i).click()
    const rows=page.locator('.ref')
    assert.equal(await rows.count(),count)
    await rows.last().click()
    await page.locator('dialog[open]').waitFor()
    await page.keyboard.press('Escape')
    await page.locator('dialog').waitFor({state:'hidden'})
  }
  await page.locator('input[type=search]').fill('blueprint')
  await click('.ref')
  assert.equal(await page.locator('dialog .solid').count(),2)
  await page.getByRole('button',{name:'Preview a price drop →'}).click()
  assert.match(await page.locator('.option[aria-pressed=true]').innerText(),/A price drop/i)
  if (process.argv[3]) {
    await page.locator('input[type=file]').setInputFiles(process.argv[3])
    await page.waitForFunction(()=>document.querySelector('video')?.videoWidth>0)
    await click('.mode button:first-child')
    await click('[aria-label="Play"]')
    await page.waitForFunction(()=>document.querySelector('video').currentTime>0.2)
    await click('[aria-label="Pause"]')
    await page.locator('.controls input').fill('45')
    await page.waitForFunction(()=>Math.abs(document.querySelector('video').currentTime-1.5)<0.1)
    await click('.try')
    assert.equal(await page.locator('video').count(),0)
  }
  assert.deepEqual(errors,[])
  console.log('Verified '+exports.length+' native exports, frame bounds, playback, local media, references and responsive layouts.')
}finally{await browser.close()}
