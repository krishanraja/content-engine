import {useEffect, useRef, useState} from 'react'
import {createRoot} from 'react-dom/client'
import {Stage, settings, colors, eyes, frames, Presenter, Guides} from './stage.jsx'
import {pairings} from '../../../config/ve/pairings.json'
import refs from '../../../config/ve/reference-catalog.json'

const art = window.art
const kinds = ['captions','prompts','looks']
const titles = ['Captions','Motion','Looks']
const names={'news-bill-quiet':'Quiet, on a block','news-bill-underline':'The underline','news-bill-column':'The column',
  'news-bill-turn':'The turn','speech-only':'Speech only','measure-line':'Measure line','source-fold':'Source fold'}
const icon = {
  play:'M6 4L20 12L6 20Z',pause:'M8 4V20M16 4V20', download:'M12 3V15M6 10L12 16L18 10M4 16V21H20V16',
  camera:'M3 7H7L9 4H15L17 7H21V20H3ZM16 13A4 4 0 1 1 8 13A4 4 0 1 1 16 13',
  print:'M6 9V3H18V9M6 17H2V9H22V17H18M6 14H18V21H6Z', check:'M4 12L10 18L21 6',
  expand:'M3 9V3H9M15 3H21V9M21 15V21H15M9 21H3V15', back:'M21 12H3M10 5L3 12L10 19',
  close:'M5 5L19 19M19 5L5 19', plus:'M12 4V20M4 12H20', reset:'M5 9V3M5 9H11M5 9A8 8 0 1 1 4 15',
}
function Icon({name}) {return <svg className="icon" aria-hidden="true" viewBox="0 0 24 24" fill={name==='play'?'currentColor':'none'} stroke="currentColor" strokeWidth={name==='pause'?5:2} strokeLinejoin="round"><path d={icon[name]}/></svg>}
function Artwork({id}) {
  const designs={
    'key-word':<span className="highlight">small <b>print</b></span>,
    'show-the-number':<span className="amount">12/100<span/></span>,
    'the-reversal':<span className="twist">went<br/><b>up</b></span>,
    'in-writing':<span className="quote">“<span>One campaign<br/>only.”</span></span>,
    'straight-talk':<span className="still">said <b>yes</b></span>,
    'the-drop':<span className="price"><s>£80</s> £20</span>
  }
  return <div className={'art '+id} aria-hidden="true">{designs[id]}</div>
}
function download(pair,aspect,ref) {
  const contents={schema:'ve-pairing/1',id:pair.id,aspect,style:settings(pair,aspect),
    ...(ref?{reference:ref}:{})}
  const url = URL.createObjectURL(new Blob([JSON.stringify(contents,null,2)+'\n'],{type:'application/json'}))
  const link=document.createElement('a')
  link.href=url
  link.download=pair.id+'-'+aspect.replace(':','x')+'.json'
  link.click()
  setTimeout(()=>URL.revokeObjectURL(url),10000)
}
function relevant(kind,row) {
  // One editorial route per source, followed by any other pairings that cite it.
  const suggested=pairings.find(p=>refs.suggestions[p.id][kind].includes(row.id))
  return [suggested,...pairings.filter(p=>p!==suggested && p.refs[kinds.indexOf(kind)]===row.id)]
}
function Gallery({pick,initial}) {
  const [kind,setKind]=useState(initial?.kind||'captions'),[query,setQuery]=useState('')
  const [detail,setDetail]=useState(initial?.row)
  const dialog=useRef(null)
  const rows=refs[kind].filter(r=>[r.id,r.group,r.name,r.use].join(' ').toLowerCase().includes(query.trim().toLowerCase()))
  useEffect(()=>{if(detail) dialog.current.showModal()},[detail])
  function picture(r) {
    if(kind==='prompts' && art.pages) return <img className="promptpage" alt={r.name+' source page'} src={art.pages[r.id-1]}/>
    if(kind==='captions' && art.sheet) return <div className="sourcecard" aria-hidden="true" style={{
      backgroundImage:'url('+art.sheet+')',backgroundPosition:((r.id-1)%10)*100/9+'% '+Math.floor((r.id-1)/10)*25+'%'}}/>
    if(kind==='looks' && art[r.id]) return <img className="lookboard" alt={r.name+' source examples'} src={art[r.id]}/>
    return <div className="promptname">{String(r.id).padStart(2,'0')}</div>
  }
  return <div className="library">
    <h1>Reference library</h1>
    <p>Choose a reference to see the closest News Bill pairing. {art.sheet?'The examples show the original artwork.':'This edition contains the text index.'}</p>
    {art.guide&&<details className="sourceguide"><summary>Original filming reference · three crops</summary>
      <p>These are the pack’s framing ideas. Use the camera target on the pairing for your recording. The engine exports portrait or wide cuts.</p>
      <img alt="Pack examples for 9:16, 4:5 and 16:9, with a central face and space above the head" src={art.guide}/>
    </details>}
    <div className="searchbar">
      <div className="tabs">{kinds.map((k,i)=><button key={k} onClick={()=>{setKind(k);setQuery('')}} aria-pressed={kind===k}>{titles[i]} · {refs[k].length}</button>)}</div>
      <input type="search" aria-label="Search references" placeholder="Search by name or purpose" value={query} onChange={e=>setQuery(e.target.value)}/>
    </div>
    <div className={'library-grid '+kind}>
      {rows.map(row=><button className="ref" key={row.id} onClick={()=>setDetail(row)}>{picture(row)}
        <strong>{row.name}</strong>{kind==='prompts' && <small>{row.use}</small>}
      </button>)}
    </div>
    {!rows.length&&<p role="status">No matches. <button onClick={()=>setQuery('')}>Clear search</button></p>}
    <dialog ref={dialog} onClose={()=>setDetail(null)}>
      {detail&&<><button className="dismiss" aria-label="Close" onClick={()=>dialog.current.close()}><Icon name="close"/></button>
        <div className={'refdetail '+kind}>{picture(detail)}<div><small>Original reference · {detail.group}</small>
          <h2>{detail.name}</h2><p>{detail.use} {detail.seconds?detail.seconds+' seconds.':''}</p>
          {detail.capture && <p>{detail.capture==='whole'?'For the original effect, keep your whole body in frame, head to toe. ':''}Leave space around your outline for a clean cutout. Keep loose cables out of shot.</p>}
          {kind==='prompts' && <p>Motion prompts · PDF page {detail.page}</p>}
          {kind==='prompts' && art.prompts && <details><summary>Read original prompt</summary><p>{art.prompts[detail.id-1]}</p></details>}
          <p className="caption">Try this idea in the house style</p>
          {relevant(kind,detail).map(p=><button className="solid" key={p.id} onClick={()=>pick(p,{kind,id:detail.id})}>Preview {p.name.toLowerCase()} →</button>)}
        </div></div></>}
    </dialog>
  </div>
}
function stored() {
  try{return JSON.parse(localStorage.getItem('mymu-style-pick'))||{}}catch{return {}}
}
const poster=p=>['the-reversal','straight-talk','the-drop'].includes(p.id)?134:64
const start=stored()
const first=pairings.find(p=>p.id===start.id)||pairings[0]
function App() {
  const [library,setLibrary]=useState(null), [pair,setPair]=useState(first), [ref,setRef]=useState()
  const [aspect,setAspect]=useState(first.layouts[start.aspect]?start.aspect:'9:16')
  const [guide,setGuide]=useState(false),[playing,setPlaying]=useState(false),[frame,setFrame]=useState(poster(first))
  const [print,setPrint]=useState(matchMedia('print').matches)
  useEffect(()=>{
    const q=matchMedia('print')
    const update=()=>setPrint(q.matches)
    q.addEventListener('change',update)
    return ()=>q.removeEventListener('change',update)
  },[])
  const [saved,setSaved]=useState('')
  const [media,setMedia]=useState(null),[feedback,setFeedback]=useState(''),[large,setLarge]=useState(false)
  const timeline=useRef(poster(first)), upload=useRef(null), preview=useRef(null)
  const band=pair.motion!=='speech-only'
  const inspiration=ref && refs[ref.kind].find(r=>r.id===ref.id)
  const selected=pairings.indexOf(pair)
  function seek(n){timeline.current=n;setFrame(n)}
  useEffect(()=>{
    if (!playing||library) return
    const t0=performance.now()-timeline.current*1000/30
    const once=matchMedia('(prefers-reduced-motion: reduce)').matches
    let req
    function tick(t){
      const n=Math.max(0,Math.floor((t-t0)*30))
      if(once && n>=frames){seek(frames-1);setPlaying(false);return}
      seek(n%frames)
      req=requestAnimationFrame(tick)
    }
    req=requestAnimationFrame(tick)
    return ()=>cancelAnimationFrame(req)
  },[playing,library])
  useEffect(()=>{
    setSaved('')
    try{localStorage.setItem('mymu-style-pick',JSON.stringify({id:pair.id,aspect}))}catch{}
  },[pair,aspect])
  useEffect(()=>()=>{if(media) URL.revokeObjectURL(media.url)},[media])
  useEffect(()=>{
    const close=e=>{if(e.key==='Escape')setLarge(false)}
    window.addEventListener('keydown',close)
    return ()=>window.removeEventListener('keydown',close)
  },[])
  function pick(p,source) {
    setLibrary(null);setRef(source);setSaved('');setPair(p);setFeedback('');setPlaying(false);setGuide(false)
    if(!p.layouts[aspect])setAspect('9:16')
    seek(poster(p))
    requestAnimationFrame(()=>{
      if(matchMedia('(max-width:760px)').matches) preview.current?.scrollIntoView({block:'start'})
      else if (library) window.scrollTo(0,0)
    })
  }
  const onError=()=>{setMedia(null);setFeedback('This file could not be read. Try an MP4, JPEG or PNG.')}
  function openFile(e) {
    const f=e.target.files[0];e.target.value=''
    if(!f)return
    if(!/^video\//.test(f.type)&&!/^image\/(jpeg|png|webp)$/.test(f.type))return onError()
    setMedia({url:URL.createObjectURL(f),video:f.type.startsWith('video/')})
    setGuide(true);setPlaying(false);seek(0);setFeedback('Your test shot stays on this device.')
    preview.current?.scrollIntoView({block:'nearest'})
  }
  const pairNumber=String(selected+1).padStart(2,'0')
  return <div className="page">
    <header inert={large}><img className="logo" src={art.logo} alt="Make Your Mind Up"/>
      <nav><button aria-pressed={!library} onClick={()=>setLibrary(null)}>Style pairings</button>
        <button aria-pressed={!!library} onClick={()=>setLibrary({})}>References <span>110</span></button></nav>
    </header>
    {library?<Gallery initial={library} pick={pick}/>:<>
    <main>
      <section inert={large} className="choices">
        <h1>Pick a pairing</h1>
        <p>Choose what your viewer should remember.</p>
        <div className="options">{pairings.map((p,i)=><button key={p.id} className="option" aria-pressed={p===pair}
          onClick={()=>pick(p)} aria-label={p.name+', '+names[p.theme]+' and '+names[p.motion]}>
          <Artwork id={p.id}/><span className="title"><span>{String(i+1).padStart(2,'0')}</span>{p.name}</span>
          {p===pair&&<span className="check"><Icon name="check"/></span>}</button>)}</div>
        <p className="fine">Each pairing combines compatible captions, motion and framing. Sample colours follow the series in the final cut.</p>
      </section>
      <section ref={preview} className={'view '+(large?'expanded':'')} aria-label="Pairing preview">
        <div className="tabs mode">
          <button aria-pressed={!guide} onClick={()=>setGuide(false)}>Cut preview</button>
          <button aria-pressed={guide} onClick={()=>{setGuide(true);setPlaying(false)}}><Icon name="camera"/>Camera guide</button>
        </div>
        <div className="viewer"><Stage {...{pair,aspect,guide,frame,media,playing,onError}}/></div>
        {guide&&!media?<p className="fine guide-caption">Match the dotted line with your eyes on the raw vertical shot. {large && <button className="print" aria-label="Exit large view" onClick={()=>setLarge(false)}>Close</button>}</p>:<div className="controls">
          <button aria-label={playing?'Pause':'Play'} onClick={()=>{if(!playing && (frame===poster(pair)||frame===frames-1))seek(0);setPlaying(!playing)}}><Icon name={playing?'pause':'play'}/></button>
          <button aria-label="Restart" onClick={()=>{seek(0);setPlaying(true)}}><Icon name="reset"/></button>
          <input type="range" min={0} max={frames-1} value={frame} aria-label="Preview time" onChange={e=>{setPlaying(false);seek(+e.target.value)}}/>
          <span>{(frame/30).toFixed(1)}s</span>
          <button aria-label={large?'Exit large view':'Enlarge preview'} onClick={()=>setLarge(!large)}><Icon name={large?'close':'expand'}/></button>
        </div>}
        <button className="try" onClick={()=>media?(setMedia(null),setFeedback('')):upload.current.click()}>
          <Icon name={media?'close':'plus'}/>{media?'Remove test shot':'Try my photo or clip'}</button>
        <input type="file" accept="image/jpeg,image/png,image/webp,video/*" ref={upload} hidden onChange={openFile}/>
        {feedback&&<small role="status">{feedback}</small>}
      </section>
      <section inert={large} className="plan" aria-label="Recording plan">
        <div className="label"><span>Pairing {pairNumber} / 06</span><span className="swatch" style={{background:colors[pair.accent]}}/></div>
        <h2 aria-live="polite">{pair.name}</h2>
        <div className="ingredients">{names[pair.theme]} <span>+</span> {names[pair.motion]}</div>
        <p>{pair.reason}</p>
        {inspiration&&<p className="fine">House interpretation of <b>{inspiration.name}</b>. The preset uses the caption and motion above. {pair.quote?'Bring the exact wording and source.':pair.stat?.before?'Use two falling amounts in the same unit.':pair.stat?'Use a count with a known total.':'Keep the speaker in shot throughout.'}</p>}
        <div className="format"><strong>Output</strong>
          <div className="tabs">{Object.keys(pair.layouts).map(a=><button key={a} aria-pressed={aspect===a} onClick={()=>{setAspect(a);setGuide(false)}}>{a}</button>)}</div>
          {!band&&<small>Portrait only</small>}</div>
        <div className="line"/>
        <h3>How to record</h3>
        {print&&<div className="print-comparison">
          <div><strong>01　Camera frame</strong>
            <Stage pair={pair} aspect={aspect} frame={poster(pair)} guide={true}/>
          </div>
          <div><strong>02　Sample edit</strong>
            <Stage pair={pair} aspect={aspect} frame={poster(pair)} guide={false}/>
          </div>
        </div>}
        <div className="mini"><button aria-label="Show camera guide" onClick={()=>{setGuide(true);preview.current.scrollIntoView({block:'nearest'})}}>
          <Presenter line={eyes(pair)} accent={colors[pair.accent]}/><Guides line={eyes(pair)}/></button>
          <div><strong>Film vertically · 9:16</strong>
            <p>Lens at eye level. Centre your head with your eyes {eyes(pair)}% down the frame. {band?'Leave room around both shoulders.':'Keep gestures below your chin.'}</p>
          </div>
        </div>
        <p>{pair.delivery}</p>
        <p className="print-only">Use a steady phone at 1080 × 1920 or higher. Face soft light. Listen for background noise and watch the test on mute to check your framing.</p>
        <p className="fine">{band?(aspect==='16:9'?'The same vertical take fills the right column.':'The edit crops your take below the evidence.'):'Keep the camera fixed and the space above your head clear.'} Test five seconds first.</p>
        <p className="print-only">Preset · {pair.id} · {aspect} output</p>
        <div className="actions">
          <button className="solid" onClick={()=>{download(pair,aspect,ref);setSaved(pair.id+'-'+aspect.replace(':','x')+'.json')}}><Icon name="download"/>Save engine preset</button>
          <button className="print" onClick={()=>{setPrint(true);requestAnimationFrame(()=>requestAnimationFrame(()=>{window.print();setPrint(false)}))}}><Icon name="print"/>Print guide</button>
        </div>
        {saved&&<p role="status" className="fine saved">Keep <b>{saved}</b> with your recording. Give both to Content Engine for the draft.</p>}
        <details className="notes"><summary>What goes into the edit?</summary>
          <p>Use this preset with an unsigned News Bill draft. The engine checks your script and evidence before writing a new draft. Confirm the final crop against the recorded take.</p>
          <p>{pair.quote?'Supply an attributed quote card with an entrance cue.':pair.stat?.before?'Supply a sourced amount with a previous reading, two count cues and the previous figure visible.':pair.stat?'Supply a sourced count and a positive total, with enter and count cues.':'Use a continuous face shot with word timings and no other graphics.'}</p>
          <p>Inspired by</p>
          {pair.refs.map((id,i)=>{const kind=kinds[i],row=refs[kind].find(r=>r.id===id)
            return <button key={kind} onClick={()=>setLibrary({kind,row})}>{row.name} ↗</button>})}
        </details>
      </section>
    </main>
    <footer>News Bill <span>Make Your Mind Up · Video style lab</span></footer>
    </>}
  </div>
}
createRoot(document.getElementById('root')).render(<App/>)
