import LiquidGlass from './LiquidGlass.jsx';
import {useContext,useEffect,useRef,useState,lazy,Suspense} from 'react';
import {Search,MapPin} from 'lucide-react';
import {Language,Loading,useText} from './shared.jsx';
import {api} from './api.js';
import './places.css';
const Map=lazy(()=>import('./FieldMap.jsx'));

export default function PlaceSearch({onSelect,enabled}){
 const {locale}=useContext(Language);
 const t=useText();
 const [rows,show]=useState(null),[error,warn]=useState(''),[busy,setBusy]=useState(false);
 const input=useRef(),list=useRef(),request=useRef();
 useEffect(()=>()=>request.current?.abort(),[]);
 function reset(){
  request.current?.abort();
  show(null);warn('');setBusy(false);
 }
 async function search(event){
  event.preventDefault();
  reset();
  const q=input.current.value.trim();
  if(q.length<2){warn('Enter at least two characters');return}
  const controller=request.current=new AbortController();
  setBusy(true);
  try{
   const scope=event.currentTarget.elements.scope.value;
   const lang=/[\u0600-\u06ff]/.test(q)?'ur':locale==='ur'?'ur':'en';
   const data=await api('/places?'+new URLSearchParams({q,scope,lang}),{signal:controller.signal});
   if(!controller.signal.aborted){show(data.results);input.current.focus()}
  }catch(e){
   if(!controller.signal.aborted)warn(e.status===429?'Please wait a second and search again.':'Place search unavailable. Use the map or coordinates.');
  }finally{if(!controller.signal.aborted)setBusy(false)}
 }
 function keys(e){
  if(e.key==='Escape'){reset();input.current.focus();return}
  if(!rows?.length||!['ArrowDown','ArrowUp'].includes(e.key))return;
  e.preventDefault();
  const buttons=Array.from(list.current.querySelectorAll('button'));
  const i=buttons.indexOf(e.target);
  buttons[(i<0?(e.key==='ArrowDown'?0:buttons.length-1):(i+(e.key==='ArrowDown'?1:-1)+buttons.length)%buttons.length)].focus();
 }
 return <div className="place-search" onKeyDown={keys} onBlur={e=>{if(!e.currentTarget.contains(e.relatedTarget)&&rows)show(null)}}>
  <form onSubmit={search} onChange={reset}>
   <label>{t('Search a place')}<input ref={input} name="place" autoComplete="off" dir="auto" minLength={2} maxLength={120} required disabled={!enabled} placeholder="Faisalabad · فیصل آباد"/></label>
   <select aria-label={t('Search area')} name="scope" disabled={!enabled}><option value="pk">{t('Pakistan')}</option><option value="world">{t('Worldwide')}</option></select>
   <button disabled={busy||!enabled} aria-busy={busy} aria-label={t('Search a place')}><Search size={18}/></button>
  </form>
  <small>© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> · Nominatim</small>
  <div role="status">{enabled===false?t('Place search unavailable. Use the map or coordinates.'):error?t(error):rows?t(rows.length?'Choose a result':'No results'):null}</div>
  {!!rows?.length&&<LiquidGlass as="ul" level={3} ref={list} className="geo-options">{rows.map((p,i)=><li key={i}>
   <button type="button" onClick={()=>{reset();input.current.value=p.label;input.current.focus();onSelect([+p.latitude,+p.longitude])}}>
    <MapPin size={17}/><bdi>{p.label}</bdi>
   </button></li>)}</LiquidGlass>}
 </div>
}

export function GuideMap({field,enabled}){
 const [pin,set]=useState(null);
 const t=useText();
 return <LiquidGlass as="section" level={2} className="panel stack guide-location">
  <div className="section-head"><h2>{t('Field location')}</h2><strong>{field?.name}</strong></div>
  <p>{t('Search to preview a location. Reports use your saved field.')}</p>
  <PlaceSearch enabled={enabled} onSelect={set}/>
  {pin&&<div className="section-head"><bdi dir="ltr">{pin.map(x=>x.toFixed(5)).join(', ')}</bdi>
   <a className="button" href={'#fields?'+new URLSearchParams({lat:pin[0],lng:pin[1]})}>{t('Set up new field')}</a>
   <button className="quiet" onClick={()=>set(null)}>{t('Clear preview')}</button></div>}
  <Suspense fallback={<Loading/>}><Map location={pin||(field?[field.latitude,field.longitude]:null)} onSelect={set}/></Suspense>
 </LiquidGlass>;
}
