import LiquidGlass from './LiquidGlass.jsx';
import {AnimatePresence,motion} from 'motion/react';
import {Menu,X,LogOut} from 'lucide-react';
import {useEffect,useRef,useState} from 'react';
import {Brand,useText} from './shared.jsx';
import {drawerMotion,useStill} from './motion.ts';

export default function Navigation({routes,active,signOut,sign}){
  const t=useText();
  const still=useStill();
  const trigger=useRef(null);
  const dialog=useRef(null);
  const [open,setOpen]=useState(false);
  const variants=drawerMotion(sign,still,Object.keys(routes).length);
  const close=()=>setOpen(false);

  function show(){
    const root=document.documentElement;
    root.style.setProperty('--drawer-gutter',(window.innerWidth-root.clientWidth)+'px');
    dialog.current.showModal();
    setOpen(true);
  }
  function finish(){
    dialog.current?.close();
    document.documentElement.style.removeProperty('--drawer-gutter');
    trigger.current?.focus({preventScroll:true});
  }
  useEffect(()=>{
    if(!open)return;
    const panel=dialog.current;
    panel.querySelector('.drawer-close')?.focus({preventScroll:true});
    panel.querySelector('[aria-current]')?.scrollIntoView({block:'nearest',inline:'nearest'});
    window.addEventListener('hashchange',close);
    return ()=>window.removeEventListener('hashchange',close);
  },[open]);

  function trap(event){
    if(event.key!=='Tab')return;
    const controls=dialog.current.querySelectorAll('button,a[href]');
    const first=controls[0],last=controls[controls.length-1];
    if(event.shiftKey&&event.target===first){
      event.preventDefault();last.focus();
    }else if(!event.shiftKey&&event.target===last){
      event.preventDefault();first.focus();
    }
  }
  const label=t('Primary navigation');
  return <>
    <button type="button" className="drawer-toggle" aria-label={label} aria-controls="route-menu"
      aria-expanded={open} aria-haspopup="dialog" ref={trigger} onClick={show}>
      <Menu size={22} aria-hidden="true"/>
    </button>
    <a className="toolbar-brand" href="#dashboard"><Brand/></a>
    <dialog className="route-menu" id="route-menu" aria-label={label} ref={dialog}
      onCancel={event=>{event.preventDefault();close()}} onKeyDown={trap}>
      <AnimatePresence onExitComplete={finish}>
        {open&&<motion.div key="navigation" className="drawer-layer" initial="hidden" animate="visible" exit="out">
          <motion.div className="drawer-shade" aria-hidden="true" onClick={close} variants={variants.shade}/>
          <LiquidGlass as={motion.div} level={3} className="drawer-panel" variants={variants.panel}>
            <div className="drawer-heading">
              <button className="drawer-close" aria-label={t('Close')} onClick={close}><X aria-hidden="true" size={21}/></button>
              <a href="#dashboard" onClick={close}><Brand/></a>
            </div>
            <motion.nav aria-label={label} variants={variants.list}>
              {Object.entries(routes).map(([key,[name,Icon]])=>
                <motion.a key={key} href={'#'+key} aria-current={active===key?'page':undefined}
                  variants={variants.item} onClick={close}>
                  <Icon size={19} aria-hidden="true"/><span>{t(name)}</span>
                </motion.a>)}
            </motion.nav>
            <button className="drawer-signout" onClick={()=>{close();signOut()}}>
              <LogOut size={18} aria-hidden="true"/>{t('Sign out')}
            </button>
          </LiquidGlass>
        </motion.div>}
      </AnimatePresence>
    </dialog>
  </>;
}
