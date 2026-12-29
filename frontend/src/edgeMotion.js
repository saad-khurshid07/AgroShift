import {animate,useMotionValue} from 'motion/react';
import {springSoft,useStill} from './motion.ts';
import { useRef, useEffect } from 'react';

export function useEdgeMotion() {
  const origin = useRef(null);
  const offset = useMotionValue(0);
  const still = useStill();
  const ref = useRef(null);
  useEffect(()=>{
    if(still){offset.stop();offset.set(0)}
    return offset.on('change',value=>ref.current?.style.setProperty('--edge-shift',(Math.abs(value)<.01?0:value)+'px'));
  },[offset,still]);
  function setOffset(n){if(!still){offset.stop();offset.set(n)}}
  const limit = (distance) => Math.max(-10, Math.min(10, distance * .16));
  const reset = () => { origin.current = null; if(!still) animate(offset,0,springSoft); };
  function sliderMove(event) {
    if (origin.current === null || !event.buttons) return;
    const bounds = event.currentTarget.getBoundingClientRect();
    setOffset(limit(event.clientX < bounds.left ? event.clientX - bounds.left :
      event.clientX > bounds.right ? event.clientX - bounds.right : 0));
  }
  function stripMove(event) {
    if (origin.current === null) return;
    const strip = event.currentTarget;
    const delta = event.touches[0].clientX - origin.current;
    const rtl = getComputedStyle(strip).direction === 'rtl';
    const end = strip.scrollWidth - strip.clientWidth - 1;
    const edges = rtl ? (delta > 0 ? strip.scrollLeft <= -end : strip.scrollLeft >= 0) :
      (delta > 0 ? strip.scrollLeft <= 0 : strip.scrollLeft >= end);
    setOffset(end > 0 && edges ? limit(delta) : 0);
  }
  return {
    style: {transition:"none"},
    slider: { ref, onPointerDown: (event) => { event.currentTarget.setPointerCapture(event.pointerId); origin.current = event.clientX; }, onPointerMove: sliderMove,
      onPointerUp: reset, onPointerCancel: reset, onLostPointerCapture: reset },
    strip: { ref, onKeyDown: event=>{
      if(!['ArrowLeft','ArrowRight'].includes(event.key)) return;
      event.preventDefault();
      event.currentTarget.scrollBy({left:event.key==='ArrowLeft'?-96:96,behavior:still?'instant':'smooth'});
    }, onTouchStart: (event) => { origin.current = event.touches[0].clientX; }, onTouchMove: stripMove,
      onTouchEnd: reset, onTouchCancel: reset },
  };
}
