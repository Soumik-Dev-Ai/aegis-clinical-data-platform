import '@fontsource/instrument-serif/latin-400.css'
import '@fontsource/instrument-serif/latin-400-italic.css'
import '@fontsource-variable/dm-sans'
import './styles.css'
import { useEffect, useRef, useState, lazy, Suspense } from 'react'
import {createRoot} from 'react-dom/client'
import {ArrowDown,ArrowUpRight,ArrowRight,Asterisk,Moon,Sun,Play,X,Database,SlidersHorizontal,ChartNoAxesColumn} from 'lucide-react'
import {MotionConfig, motion, useReducedMotion} from 'motion/react'
import {Model} from './Model'
import {Guide} from './Guide'
const Workspace=lazy(()=>import('./Workspace'))
const steps=[
  {title:'Check files', text:'Review the four source files.',icon:Database},
  {title:'Define a cohort',text:'Set clinical criteria and timing.',icon:SlidersHorizontal},
  {title:'Review runs',text:'Trace each check to its inputs.',icon:ChartNoAxesColumn}
]
const tabs=['Datasets','Research','Runs']
function App(){
  const [dark,setDark]=useState(document.documentElement.dataset.theme==='dark')
  const [section,setSection]=useState(1)
  const [guide,setGuide]=useState(false)
  const [tour,setTour]=useState(0)
  const dialog=useRef<HTMLDialogElement>(null)
  const reduce=useReducedMotion()
  useEffect(()=>{
    document.documentElement.dataset.theme=dark?'dark':'light'
    document.querySelector('meta[name="theme-color"]')?.setAttribute('content',dark?'#101216':'#faf8f3')
    try{localStorage.setItem('aegis-theme',dark?'dark':'light')}catch{}
  },[dark])
  function go(i:number){
    setSection(i)
    setGuide(false)
    const target=document.getElementById('workspace')!
    target.focus({preventScroll:true})
    target.scrollIntoView({behavior:reduce?'instant':'smooth'})
  }
  return <MotionConfig reducedMotion="user">
  <header id="home"><div className="wrap bar">
    <a href="#home" className="brand" aria-label="Aegis home"><img width="41" height="37" src="/aegis.svg" alt=""/>Aegis</a>
    <nav aria-label="Main">{tabs.map((tab,i)=><button key={tab} onClick={()=>go(i)}>{tab}</button>)}</nav>
    <div className="utilities"><button className="iconBtn" aria-label={'Switch to '+(dark?'light':'dark')+' theme'} title="Switch theme" onClick={()=>setDark(!dark)}>{dark?<Sun/>:<Moon/>}</button>
    <button className="ask" aria-haspopup="dialog" onClick={()=>setGuide(true)}><Asterisk strokeWidth={2.5}/> Ask Aegis</button></div>
  </div></header>
  <main className="wrap">
    <div className="hero">
    <motion.div className="intro" initial={{opacity:0,y:10}} animate={{opacity:1,y:0}} transition={{duration:.48}}>
      <div className="eyebrow">Clinical data platform</div>
      <h1>From clinical<br/>records to<br/><em>cohort counts.</em></h1>
      <p>Explore synthetic clinical data, define a patient group, and trace every count back to its criteria.</p>
      <div className="actions">
      <button className="primary" onClick={()=>go(1)}>Explore workspace <ArrowUpRight size={19}/></button>
      <button className="link" aria-haspopup="dialog" onClick={()=>{setTour(0);dialog.current?.showModal()}}><span><Play size={12} fill="currentColor"/></span> How it works</button>
      </div>
    </motion.div>
    <Model dark={dark}/>
    </div>
    <section className="steps" aria-label="Workflow">
      {steps.map(({title,icon:Icon,text},i)=><button key={title} onClick={()=>go(i)}>
        <span className="num">0{i+1}</span><span><b>{title}</b><small>{text}</small></span><ArrowDown size={19}/>
      </button>)}
    </section>
    <section id="workspace" tabIndex={-1} aria-label="Workspace preview">
      <div className="eyebrow">Interactive design preview</div>
      <h2>{tabs[section]}</h2>
      <p className="sub">Try the workflow locally. This preview checks filenames and query definitions only. No uploads or patient counts.</p>
      <div className="tabrow">{tabs.map((name,i)=><button aria-pressed={section===i} onClick={()=>setSection(i)} key={name}>{name}</button>)}<a href="#home">Back to top ↑</a></div>
      <Suspense fallback={<div className="skeleton" role="status" aria-label="Loading workspace"/>}><Workspace index={section} setIndex={setSection}/></Suspense>
    </section>
  </main>
  <dialog ref={dialog} aria-label="How it works" onClick={e=>{if(e.target===dialog.current)dialog.current.close()}}>
    <div className="modal"><button className="close iconBtn" aria-label="Close tour" onClick={()=>dialog.current?.close()}><X/></button>
    <div className="eyebrow">Workflow · 0{tour+1} / 03</div>
    <motion.div key={tour} initial={{opacity:0,x:10}} animate={{opacity:1,x:0}}>
    {(()=>{const Icon=steps[tour].icon;return <Icon size={44} strokeWidth={1.4}/>})()}
    <h2>{steps[tour].title}</h2>
    <p>{['Start with patients, conditions, medications and observations. Check that all four CSV filenames are present before processing.','Choose the diagnosis, first prescription and lab result. The example requires a test on a later calendar day, even if a same-day test occurred hours later.','Review the criteria and time of each check. Reopen an earlier definition to edit it. This preview stores your checks only for the current page session.'][tour]}</p></motion.div>
    <div className="actions"><button className="primary" onClick={()=>{if(tour===2){dialog.current?.close();go(0)}else setTour(tour+1)}}>{tour===2?'Check files':'Next'} <ArrowRight size={18}/></button>
    {tour>0&&<button className="link" onClick={()=>setTour(tour-1)}>Previous</button>}</div></div>
  </dialog>
  <Guide open={guide} close={()=>setGuide(false)} go={go} dark={dark} setDark={setDark}/>
  </MotionConfig>
}
createRoot(document.getElementById('root')!).render(<App/>)
