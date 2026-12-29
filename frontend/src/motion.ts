import { useEffect, useRef, useState, useSyncExternalStore } from 'react';
import { animate, useInView, useMotionValue } from 'motion/react';

export const springSnappy = { type:'spring', stiffness:500, damping:30 } as const;
export const springSoft = { type:'spring', stiffness:220, damping:26 } as const;
export const springBouncy = { type:'spring', stiffness:380, damping:14 } as const;
export const timing = { snappy:.18, smooth:.38, stagger:.035, metric:.45, chart:400, ease:[.2,.7,.24,1] } as const;
const media = matchMedia('(prefers-reduced-motion: reduce)');
function subscribe(update:()=>void) {
  media.addEventListener('change',update);
  return ()=>media.removeEventListener('change',update);
}
export const useStill = () => useSyncExternalStore(subscribe,()=>media.matches);
export function routeMotion(sign:number, still:boolean) {
  return still ? {initial:false as const,animate:{x:0,opacity:1},transition:{duration:0}} : {
    initial:{x:sign*18,opacity:0},animate:{x:0,opacity:1},
    transition:{duration:timing.smooth,ease:timing.ease},
  };
}
export const stretch = {scaleX:[1,1.13,.97,1],scaleY:[1,.92,1.03,1]};
export const elastic = {dragConstraints:{top:0,bottom:0},dragElastic:{top:.07,bottom:.48},
  dragTransition:{bounceStiffness:500,bounceDamping:30},dragMomentum:false};
export function useReveal() {
  const ref=useRef<HTMLDivElement>(null);
  const seen=useInView(ref,{once:true});
  const still=useStill();
  return {ref,show:seen||still,play:!still};
}
export function useCounter(value:number|null) {
  const {ref,show,play}=useReveal();
  const number=useMotionValue(0);
  const [frame,setFrame]=useState<number|null>(null);
  useEffect(()=>{
    if(!show || value==null || !Number.isFinite(value)) return;
    if(!play){ number.set(value); setFrame(value); return; }
    const stop=number.on('change',setFrame);
    const animation=animate(number,value,{duration:timing.metric,ease:timing.ease});
    return ()=>{stop();animation.stop()};
  },[value,show,play,number]);
  return {ref,current:!play||value==null?value:frame??0};
}

// Restore only after lazy data has made the saved position reachable.
export function useRouteScroll(key:string) {
  const positions=useRef(new Map<string,number>());
  useEffect(()=>{
    const target=positions.current.get(key)??0;
    let y=target;
    const record=()=>{y=window.scrollY};
    const observer=new ResizeObserver(restore);
    function end(){observer.disconnect();window.removeEventListener('wheel',end);window.removeEventListener('touchstart',end);window.removeEventListener('keydown',end);window.removeEventListener('pointerdown',end)}
    function restore(){
      window.scrollTo({top:target,behavior:'instant'});
      if(Math.abs(window.scrollY-target)<1) end();
    }
    observer.observe(document.body);
    window.addEventListener('wheel',end);
    window.addEventListener('touchstart',end);window.addEventListener('keydown',end);window.addEventListener('pointerdown',end);
    window.addEventListener('scroll',record,{passive:true});
    restore();
    const timer=setTimeout(end,3000);
    return ()=>{positions.current.set(key,y);end();clearTimeout(timer);window.removeEventListener('scroll',record)};
  },[key]);
}

export const drawerStagger = .12;
export function drawerMotion(sign:number, still:boolean, count:number) {
  const ease:[number,number,number,number]=[.22,1,.36,1];
  const item={duration:still?0:.45,ease};
  const staggerChildren=still?0:drawerStagger;
  const panel={duration:still ? .14:.32,ease};
  const shift=still?0:(-100*sign)+'%';
  return {
    shade:{
      hidden:{opacity:0}, visible:{opacity:1,transition:panel},
      out:{opacity:0,transition:{...panel,delay:still?0:item.duration+(count-1)*staggerChildren}},
    },
    panel:{
      hidden:{x:shift,opacity:0}, visible:{x:0,opacity:1,transition:panel},
      out:{x:shift,opacity:0,transition:{...panel,when:'afterChildren'}},
    },
    list:{
      hidden:{}, visible:{transition:{delayChildren:still?0:.06,staggerChildren}},
      out:{transition:{staggerChildren,staggerDirection:-1}},
    },
    item:{
      hidden:{opacity:still?1:0,x:still?0:-50*sign},
      visible:{opacity:1,x:0,transition:item},
      out:{opacity:still?1:0,x:still?0:-50*sign,transition:item},
    },
  };
}
