import { createContext, useContext, useEffect, useId, useRef } from 'react';

const Inside = createContext(false);
const visible = new Set();
let lenses = 0, idle;
function scrolling() {
  document.documentElement.toggleAttribute('data-scrolling', true);
  clearTimeout(idle);
  idle = setTimeout(() => document.documentElement.removeAttribute('data-scrolling'), 140);
}
function allocate() {
  // Only two visible lenses pay for displacement. Frost and tint are independent.
  let remaining = 2;
  for (const node of visible) node.toggleAttribute('data-live', remaining-- > 0);
}

export default function LiquidGlass({ as: Tag = 'div', className = '', edge = 'subtle',
  level = 2, children, ref: suppliedRef, ...props }) {
  const inside = useContext(Inside);
  const overlay = Tag === 'dialog' || className === 'drawer-panel';
  const nested = inside && !overlay;
  const local = useRef(null);
  const ref = suppliedRef ?? local;
  const id = 'water' + useId().replace(/[^a-z0-9]/gi, '');
  const lens = !nested && level === 2 && Tag !== 'header' && Tag !== 'details';
  useEffect(() => {
    if (nested) return;
    const node = ref.current;
    const simple = navigator.hardwareConcurrency <= 4 || navigator.deviceMemory <= 4 || navigator.connection?.saveData;
    node.toggleAttribute('data-simple', Boolean(simple));
    if (!lens || simple || !window.IntersectionObserver) return;
    if (window.chrome) node.style.setProperty('--refraction', 'url("#' + id + '")');
    const observer = new IntersectionObserver(([entry]) => {
      if (entry.isIntersecting) visible.add(node);
      else { visible.delete(node); node.removeAttribute('data-live'); }
      allocate();
    });
    observer.observe(node);
    if (++lenses === 1) window.addEventListener('scroll', scrolling, {passive:true,capture:true});
    return () => {
      observer.disconnect(); visible.delete(node); allocate();
      if (--lenses === 0) {
        window.removeEventListener('scroll', scrolling, true);
        clearTimeout(idle); document.documentElement.removeAttribute('data-scrolling');
      }
    };
  }, [nested, lens, id, ref]);
  function illuminate(event) {
    if (event.pointerType !== 'mouse' || !matchMedia('(hover:hover) and (prefers-reduced-motion:no-preference)').matches) return;
    const node = event.currentTarget;
    if (event.target.closest('.liquid') !== node) return;
    const rect = node.getBoundingClientRect();
    node.style.setProperty('--light', (event.clientX - rect.left) + 'px ' + (event.clientY - rect.top) + 'px');
  }
  return <Tag {...props} ref={ref} className={'liquid rim ' + className} data-edge={edge}
    data-glass={level} data-nested={nested || undefined}
    onPointerMove={illuminate} onPointerLeave={event => event.currentTarget.style.removeProperty('--light')}>
    {lens && <svg width="0" height="0" aria-hidden="true" style={{position:'absolute'}}>
      <defs><filter id={id} colorInterpolationFilters="sRGB">
        <feTurbulence type="fractalNoise" baseFrequency=".018" numOctaves="1" result="wave"/>
        <feDisplacementMap in="SourceGraphic" in2="wave" scale="6" xChannelSelector="R" yChannelSelector="G"/>
      </filter></defs>
    </svg>}
    <Inside.Provider value={true}>{children}</Inside.Provider>
  </Tag>;
}
