import {useEffect,useRef} from 'react';
import {animate,motion,useMotionValue,useTransform} from 'motion/react';
import {elastic, springBouncy, springSoft, timing, useReveal, useStill} from './motion.ts';
import {fmt} from './shared.jsx';

export function Count({value,digits=1,format=n=>fmt(n,digits)}) {
  const {ref,show,play}=useReveal();
  const number=useMotionValue(0);
  const label=useTransform(number,n=>format(n));
  useEffect(()=>{
    if(!show || !Number.isFinite(value)) return;
    if(!play){number.set(value);return;}
    const animation=animate(number,value,{duration:timing.metric,ease:timing.ease});
    return ()=>animation.stop();
  },[show,play,value,number]);
  return <span ref={ref} className="count"><motion.span aria-hidden="true">{play && Number.isFinite(value)?label:format(value)}</motion.span><span className="sr-number">{format(value)}</span></span>;
}
export function Confirm({children}) {
  const still=useStill();
  return <motion.span className="confirmation" initial={still?false:{scale:.91}} animate={{scale:1}}
    transition={still?{duration:0}:springBouncy}>
    <svg width="20" height="20" viewBox="0 0 20 20" aria-hidden="true">
      <motion.path d="M3 10l5 5 9-10" fill="none" stroke="currentColor" strokeWidth="2.3"
        initial={still?false:{pathLength:0}} animate={{pathLength:1}} transition={{duration:still?0:timing.snappy,delay:still?0:.12}}/>
    </svg>{children}</motion.span>;
}
export function Handle({close}) {
  const still=useStill();
  const handle=useRef(null);
  const y=useMotionValue(0);
  useEffect(()=>{
    const dialog=handle.current.closest('dialog');
    const reset=()=>{y.stop();y.set(0);dialog.style.removeProperty('translate')};
    reset();
    dialog.addEventListener('close',reset);
    const unsubscribe=y.on('change',v=>{dialog.style.translate='0 '+v+'px'});
    return ()=>{unsubscribe();dialog.removeEventListener('close',reset);reset()};
  },[still,y]);
  return <motion.div ref={handle} style={{y,transform:'none'}} transformTemplate={()=>'none'} className="sheet-grip" aria-hidden="true" {...elastic} drag={still?false:'y'}
    onDragEnd={(_,info)=>{if(info.offset.y>95) close()}}/>;
}
export function DetailLabel({kind}) {
  const still=useStill();
  return <motion.span aria-hidden="true" className="detail-dot" key={kind} layoutId={still?undefined:'detail-'+kind}
    transition={springSoft}/>;
}

export function ChartFrame({children}) {
  const {ref,show,play}=useReveal();
  return <div ref={ref} className="chart-frame" aria-hidden="true">{show && children(play)}</div>;
}
