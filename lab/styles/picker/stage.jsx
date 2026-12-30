import {useId, useLayoutEffect, useRef, useState} from 'react'
import {newsBillColumn, newsBillTurn, newsBillQuiet, newsBillUnderline} from '../../../apps/renderer/src/engine/captions/styles/news-bill-quiet'
import {faceLift} from '../../../apps/renderer/src/engine/kit/faceLift'
import {stagingGeometry} from '../../../apps/renderer/src/engine/kit/staging'
import {setMotionProfile} from '../../../apps/renderer/src/engine/clock'
import {setHouseLook} from '../../../apps/renderer/src/house/geometry'
import {MOTION_PROFILES} from '../../../apps/renderer/src/engine/kit/motionProfiles'
import {Device as Figure} from '../../../apps/renderer/src/engine/devices/kinetic_stat'
import {Device as Clause} from '../../../apps/renderer/src/engine/devices/quote_card'
import figure from '../../../apps/renderer/src/engine/devices/kinetic_stat/fixture.json'
import clause from '../../../apps/renderer/src/engine/devices/quote_card/fixture.json'
import fixture from '../../../fixtures/ve/engine-core/props.json'

export const colors = {lilac:'#B7A6FF',mint:'#7EF0C0',coral:'#FF6A4D',butter:'#FFD84D'}
const themes = {'news-bill-quiet':newsBillQuiet, 'news-bill-underline':newsBillUnderline,
  'news-bill-column':newsBillColumn, 'news-bill-turn':newsBillTurn}
export const frames = 144
export const eyes = pair => pair.motion==='speech-only' ? 40 : 47
export function settings(pair, aspect) {
  const {reason,theme,motion,layouts} = pair
  const {mode,placement} = layouts[aspect]
  return {look:'news-bill', captions:{theme,placement,reason}, motion:{module:motion,reason},
    layout:{mode,reason}, energy:'calm', camera:{move:'none',reason}, transitions:{kind:'cut',reason}}
}

// A schematic for the camera, independent of the take. All coordinates are in native 1080x1920 source pixels.
export function Presenter({line,accent}) {
  const dots=useId()
  return <svg viewBox="0 0 1080 1920" width="100%" height="100%" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
    <defs>
      <pattern id={dots} width="10" height="10" patternUnits="userSpaceOnUse"><circle cx="5" cy="5" r="2" fill="#0c1512"/></pattern>
    </defs>
    <rect width="1080" height="1920" fill={accent}/>
    <path fill="#f4efe4" opacity=".4" d="M0 0H1080V92L0 865ZM0 966L1080 193V365L0 1138Z"/>
    <path fill={'url(#'+dots+')'} opacity=".22" d="M0 1560L1080 781V1920H0Z"/>
    <g transform={'translate(540 '+(line*19.2)+')'} stroke="#0c1512" fill="#0c1512" strokeWidth="8" strokeLinejoin="round" strokeLinecap="round">
      <path d="M-720 1330L-514 617Q-495 470 -388 426L-112 309H112L388 426Q490 470 514 617L720 1330Z"/>
      <path d="M-117 145L-113 300L-183 353Q-15 520 177 350L109 300L114 145" fill="#c97952"/>
      <path d="M-114 145L-111 225Q-30 287 96 221L113 192V130"/>
      <path d="M-145 -38Q-210 -69 -201 9T-142 89M144 -38Q210 -69 201 9T142 89" fill="#d28960"/>
      <path d="M-157 -81C-189 -284 184 -285 157 -82L146 70C134 172 57 217 0 219C-63 218 -134 171 -146 70Z" fill="#eda876"/>
      <path stroke="none" d="M-151 -91L-133 47Q-97 137 -42 158L-22 166Q30 182 94 162C58 216 -18 234 -78 190Q-150 137 -151 -10Z" fill="#cd744b"/>
      <path d="M-150 6Q-201 -158 -121 -200L-144 -214L-85 -213L-98 -242L-48 -233L-41 -255L-8 -240L9 -253L21 -239Q75 -249 109 -213L104 -225Q188 -194 156 2L132 -95Q118 -171 51 -153Q-14 -132 -94 -148Q-126 -151 -136 -85Z"/>
      <path fill="none" stroke={accent} strokeWidth="5" d="M-110 -176Q-86 -183 -67 -185M-71 -204L-34 -212M113 -183L135 -152"/>
      <path d="M-129 -65Q-92 -90 -33 -63L-35 -51Q-94 -67 -129 -65M129 -65Q92 -90 33 -63L35 -51Q94 -67 129 -65"/>
      <path fill="#f4efe4" strokeWidth="4" d="M-116 -4Q-78 -35 -45 -5Q-79 19 -116 -4M116 -4Q78 -35 45 -5Q79 19 116 -4"/>
      <circle cx="-79" cy="-8" r="12"/><circle cx="79" cy="-8" r="12"/>
      <g fill="none"><path strokeWidth="14" d="M-153 -34Q-85 -52 -17 -29L-22 15C-25 76 -130 76 -141 9ZM153 -34Q85 -52 17 -29L22 15C25 76 130 76 141 9ZM-20 -18Q0 -29 20 -18"/>
        <path strokeWidth="6" d="M-4 0L-24 57L1 66L18 61"/>
        <path strokeWidth="4" d="M-82 68L-96 94M81 68L95 94"/></g>
      <path strokeWidth="5" fill="#f4efe4" d="M-66 99Q-9 114 68 97Q5 173 -66 99Z"/>
      <path d="M-128 100Q-80 208 46 186L99 162Q-3 259 -104 158Z" fill={'url(#'+dots+')'} stroke="none"/>
      <path d="M-180 355Q-14 538 180 355M-195 364Q-10 556 195 364M-392 493Q-293 586 -311 972M392 493Q293 586 311 972" stroke={accent} strokeWidth="7" fill="none"/>
      <path d="M-554 774L-388 552L-474 890M554 774L388 552L470 886" stroke="none" fill={accent} opacity=".19"/>
    </g>
  </svg>
}

export function Guides({line}) {
  return <svg className="guide-lines" viewBox="0 0 1080 1920" aria-hidden="true">
    <path stroke="#0c1512" fill="none" strokeWidth="9" d="M56 196V56H196M884 56H1024V196M56 1724V1864H196M884 1864H1024V1724"/>
    <path stroke="#F4EFE4" strokeWidth="10" strokeDasharray="24 16" d={'M0 '+line*19.2+'h1080'}/>
    <path stroke="#0c1512" strokeWidth="5" strokeDasharray="24 16" d={'M0 '+line*19.2+'h1080'}/>
    <g fill="#0C1512"><rect x="0" y={line*19.2-46} width="265" height="92"/>
      <rect x="257" y="148" width="566" height="96"/><rect x="205" y="1484" width="670" height="104"/></g>
    <g fill="#F4EFE4" fontSize="52" textAnchor="middle" fontWeight="650">
      <text x="132" y={line*19.2+17}>Eyes {line}%</text><text x="540" y="214">Leave clear space</text>
      <text x="540" y="1554">Keep shoulders in shot</text></g>
  </svg>
}

function Evidence({pair,frame,aspect,box,tokens}) {
  const common = {frame,aspect,box,tokens}
  if (pair.quote) {
    const o = clause.objects[0]
    return <Clause {...common} object={{...o,params:{...o.params,quote:pair.quote.text,label:pair.quote.label}}}
      events={[{...clause.events[0],atFrame:4}]} />
  }
  if (!pair.stat) return null
  const {before,value,denominator,source,unit}=pair.stat
  const rows = [{value,label:'now'}]
  const events = [{...figure.events[0],atFrame:0}]
  if (before) {
    rows.unshift({value:before,label:'then'})
    events.push({...figure.events[1],id:'old',atFrame:0,toState:'then'})
  }
  events.push({...figure.events[1],atFrame:before?84:12,toState:'now'})
  return <Figure {...common} object={{...figure.objects[0],params:{ghost:!!before},
    dataset:{unit,denominator,producerLabel:source,rows}}} events={events}/>
}

export function Stage({pair,aspect,guide,frame,media,playing,onError}) {
  const view = useRef(null), video=useRef(null)
  const [scale,setScale]=useState(0)
  const wide=aspect==='16:9' && !guide
  const width=wide?1920:1080, height=wide?1080:1920
  const {mode,placement}=pair.layouts[aspect]
  const {take,region,hairline}=stagingGeometry(mode,aspect,placement,true)
  const line=eyes(pair), accent=colors[pair.accent]
  const tokens={...fixture.tokens,channel:accent}
  const captions=pair.lines.map(([phrase,swipeIndex],i)=>({fromFrame:i*36,toFrame:(i+1)*36,swipeIndex,
    words:phrase.split(' ').map((text,j)=>({text,atFrame:i*36+j*8}))}))
  const props={...fixture,aspect,captionTheme:pair.theme,captionPlacement:placement,captions,tokens}
  useLayoutEffect(()=>{
    const box=view.current
    const fit=()=>setScale(box.clientWidth/width)
    fit()
    const observer=new ResizeObserver(fit)
    observer.observe(box)
    return ()=>observer.disconnect()
  },[width])
  useLayoutEffect(()=>{
    const v=video.current
    if (!v) return
    if (playing) { v.play().catch(()=>{}) }
    else v.pause()
  },[playing,media])
  useLayoutEffect(()=>{
    const v=video.current
    if (v && (frame===0 || !playing) && isFinite(v.duration)) v.currentTime=(frame/30)%v.duration
  },[frame,playing])
  setHouseLook('news-bill')
  setMotionProfile(MOTION_PROFILES[pair.motion])
  return <div className={'stage'+(wide?' wide':'')} ref={view} aria-label={guide?'Camera framing':'Illustrative cut'}>
    <div className="pixels" style={{width,height,transform:'scale('+scale+')'}}>
      <div className="shot" style={guide?{inset:0}:{left:take.left,top:take.top,width:take.width,height:take.height}}>
        <div className="take" style={{transform:guide?'none':'scale('+faceLift(aspect,0)+')'}}>
          {media ? media.video ? <video muted loop playsInline src={media.url} ref={video} onError={onError}/>
            : <img alt="Your test shot" src={media.url} onError={onError}/> : <Presenter line={line} accent={accent}/>}
        </div>
      </div>
      {guide ? <Guides line={line}/> : <>
        {hairline && <div style={{position:'absolute',background:accent,...hairline}}/>}
        <Evidence {...{pair,frame,aspect,tokens}} box={region}/>
        {themes[pair.theme](props,frame)}
      </>}
    </div>
  </div>
}
