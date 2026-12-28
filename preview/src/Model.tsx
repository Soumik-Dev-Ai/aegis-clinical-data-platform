import {useEffect,useRef,useState} from 'react'
import {useReducedMotion} from 'motion/react'
import { Pause, Play, Layers, RotateCcw, Move } from 'lucide-react'
import type {View} from './sculpture'

const base={x:-.45,y:.5,spin:.21}
export function Model({dark}:{dark:boolean}){
  const reduced=useReducedMotion()
  const [play,setPlay]=useState(!reduced)
  const [spread,setSpread]=useState(false)
  const [status,setStatus]=useState('loading')
  const canvas=useRef<HTMLCanvasElement>(null)
  const fallback=useRef<HTMLDivElement>(null)
  const state=useRef<View>({...base,dark,play,spread})
  const start=useRef<{id:number,x:number,y:number,rx:number,ry:number}|null>(null)
  const redraw=useRef(()=>{})
  useEffect(()=>{
    const el=canvas.current!
    let stale=false, dispose=()=>{}
    const useFallback=()=>{
      if(stale)return
      dispose()
      setStatus('fallback')
      redraw.current=()=>{
        const s=state.current
        fallback.current!.style.transform='rotateY('+s.y+'rad) rotateX('+s.x+'rad) rotateZ('+s.spin+'rad)'
      }
      redraw.current()
    }
    el.addEventListener('webglcontextlost',useFallback)
    import('./sculpture').then(({createScene})=>{
      if(stale)return
      const scene=createScene(el,state.current)
      dispose=scene.dispose
      redraw.current=scene.wake
      setStatus('ready')
    }).catch(useFallback)
    return ()=>{stale=true;dispose();el.removeEventListener('webglcontextlost',useFallback)}
  },[])
  useEffect(()=>{if(reduced)setPlay(false)},[reduced])
  useEffect(()=>{Object.assign(state.current,{play,dark,spread});redraw.current()},[play,dark,spread])
  const reset=()=>{Object.assign(state.current,base);setSpread(false);setPlay(false);redraw.current()}
  return <figure className="model">
    <div className="stage" tabIndex={0} role="group" aria-label="3D Aegis asterisk. Drag or use the arrow keys to rotate. Press Home to reset."
    onKeyDown={e=>{
      if(e.key==='Home'){e.preventDefault();reset();return}
      if(!e.key.startsWith('Arrow'))return
      e.preventDefault()
      setPlay(false)
      state.current.y+=e.key==='ArrowLeft'?-.18:e.key==='ArrowRight'?.18:0
      state.current.x+=e.key==='ArrowUp'?-.18:e.key==='ArrowDown'?.18:0
      redraw.current()
    }}
    onPointerDown={e=>{
      e.currentTarget.setPointerCapture(e.pointerId)
      start.current={id:e.pointerId,x:e.clientX,y:e.clientY,rx:state.current.x,ry:state.current.y}
      setPlay(false)
    }}
    onPointerMove={e=>{
      const s=start.current
      if(s?.id!==e.pointerId)return
      state.current.x=s.rx+(e.clientY-s.y)*.009
      state.current.y=s.ry+(e.clientX-s.x)*.009
      redraw.current()
    }}
    onLostPointerCapture={()=>{start.current=null}}>
      <div className="ground"/>
      <div ref={fallback} className={'fallback '+(play?'spinning ':'')+status} aria-hidden="true">
        {[0,1,2,3,4].map(i=><i key={i} style={{transform:'translateZ('+(i-2)*(spread?34:12)+'px)'}}/>)}
      </div>
      <canvas ref={canvas} className={status} aria-hidden="true"/>
    </div>
    <figcaption>
      <span><Move size={16}/>Drag to rotate</span>
      <div className="tools">
      <button aria-label={play?'Pause rotation':'Play rotation'} title={play?'Pause rotation':'Play rotation'} onClick={()=>setPlay(!play)}>{play?<Pause fill="currentColor" size={14}/>:<Play fill="currentColor" size={14}/>}</button>
      <button aria-label="Separate layers" title={spread?'Reassemble':'Separate layers'} aria-pressed={spread} onClick={()=>setSpread(!spread)}><Layers size={17}/></button>
      <button title="Reset view" aria-label="Reset view" onClick={reset}><RotateCcw size={16}/></button>
      </div>
    </figcaption>
  </figure>
}
