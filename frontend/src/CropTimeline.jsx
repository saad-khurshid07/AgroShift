import {useContext, useState} from 'react';
import {ChevronLeft, ChevronRight, Leaf} from 'lucide-react';
import {motion} from 'motion/react';
import LiquidGlass from './LiquidGlass.jsx';
import {Language, human, useText} from './shared.jsx';
import {translateKey, displayDigits} from './i18n.js';
import {useEdgeMotion} from './edgeMotion.js';
import {timing, useStill} from './motion.ts';
import {calendarAt, seasonAt} from './cropCalendar.mjs';
import library from './assets/crops/crop-stages.json';
import './cropTimeline.css';

const files = import.meta.glob('./assets/crops/*/*.webp',{eager:true,import:'default'});
const url = (slug,name) => files['./assets/crops/'+slug+'/'+name];
const descriptions = {
  establishment:'Seedlings take root and develop their first leaves.',
  transplant_establishment:'Transplanted seedlings settle into the field.',
  tillering:'New shoots form at the base of the plant.',
  vegetative:'Leaves and stems expand.',
  heading:'The grain head emerges from the stem.',
  grain_fill:'Developing grains gain weight.',
  flowering:'Flowers open on the plant.',
  flowering_boll_set:'Flowers give way to young cotton bolls.',
  boll_opening:'Bolls split open and expose the fibre.',
  pod_fill:'Seeds develop inside the pods.',
  flowering_pod_fill:'Flowers give way to pods and developing seeds.',
  cutting_season:'The calendar covers repeated forage cuts.',
  growth_cuts:'Forage grows back between cuts.',
  harvest:'The typical growing window ends this month.'
};
export function monthLabels(locale) {
  return 'January February March April May June July August September October November December'
    .split(' ').map(name=>translateKey(locale,name));
}

function Frame({slug, photo, name, direction, empty}) {
  const still=useStill();
  const [loaded,ready]=useState(false);
  const [failed,fail]=useState(false);
  if (!photo || failed || !url(slug,photo.large)) return <div className="cycle-empty">
    <Leaf aria-hidden="true" size={36}/><strong>{empty}</strong>
  </div>;
  const small=url(slug,photo.small), large=url(slug,photo.large);
  return <motion.figure className="cycle-frame" style={{backgroundColor:photo.color}}
    initial={still?false:{x:direction*28,y:4,scale:.975,opacity:.5}}
    animate={{x:0,y:0,scale:1,opacity:1}} transition={{duration:still?0:timing.snappy,ease:timing.ease}}>
    <img loading="lazy" decoding="async" className={loaded?'resolved':''} width="840" height="525"
      src={large} srcSet={small+' 420w, '+large+' 840w'} sizes="(max-width: 500px) 90vw, 640px"
      alt={name+' · '+photo.title} onLoad={()=>ready(true)} onError={()=>fail(true)}/>
    <figcaption dir="ltr"><a href={photo.source} target="_blank" rel="noreferrer">{photo.author}</a>
      {' · '}<a href={photo.licenseUrl} target="_blank" rel="noreferrer">{photo.license}</a></figcaption>
  </motion.figure>;
}

export default function CropTimeline({crop,month:controlled,onMonth}) {
  const {locale}=useContext(Language);
  const t=useText(), edge=useEdgeMotion();
  const [local,setLocal]=useState(crop.sow_month);
  const [chosen,choose]=useState(null);
  const [direction,slide]=useState(1);
  const month=controlled??local;
  const {slug}=crop;
  const entry=library[slug];
  const {key,start,end,at,length,offset}=calendarAt(crop,month);
  const track=entry?.sow===crop.sow_month && entry.harvest===crop.harvest_month ? entry : null;
  const frame=track?.months.find(m=>m.month===month && m.stage===key);
  const primary=key==='harvest'?track?.photos.length-1:frame?.photo;
  const index=chosen?.month===month ? chosen.index : primary;
  const photo=key && track?.photos[index];
  const names=monthLabels(locale);
  const label=m=>names[m-1];
  const stage=key?t(human(key)):t('Outside the source crop calendar');
  const name=t(human(slug)), sign=locale==='en'?1:-1;
  const active=offset<=length;
  const missing=t('Stage photos not available yet');
  function move(value,dir,selected=null){
    slide(dir);
    choose(selected==null?null:{month:value,index:selected});
    (onMonth??setLocal)(value);
  }
  return <LiquidGlass as="section" level={1} className="crop-cycle" aria-label={name+' · '+t('Season timeline')}>
    <div className="cycle-layout">
      <div className="cycle-window">
        <Frame key={slug+':'+month+':'+index} slug={slug} photo={photo} name={name}
          direction={sign*direction} empty={key?missing:stage}/>
      </div>
      <div className="cycle-story">
        <div className="cycle-meta"><strong>{name}</strong><span>{label(month)} · {t(seasonAt(month))}</span></div>
        <h3>{stage}</h3>
        {key&&<><strong className="cycle-range">{label(start)}{end!==start?' – '+label(end):''}</strong>
          <p>{t(descriptions[key]??'Growth stages')}</p></>}
        <div className="cycle-controls">
          <button type="button" className="quiet" aria-label={t('Previous')} disabled={active&&offset===0}
            onClick={()=>move(active?at(offset-1):crop.harvest_month,-1)}><ChevronLeft size={18}/></button>
          <span>{label(crop.sow_month)} {sign===1?'→':'←'} {label(crop.harvest_month)}</span>
          <button type="button" className="quiet" aria-label={t('Next')} disabled={active&&offset===length}
            onClick={()=>move(active?at(offset+1):crop.sow_month,1)}><ChevronRight size={18}/></button>
        </div>
        {track&&<div className="cycle-strip">{track.photos.map((item,i)=>
          <button type="button" key={item.original} aria-pressed={index===i}
            aria-label={name+' · '+label(item.startMonth)+' · '+displayDigits(i+1)}
            onClick={()=>move(item.startMonth,i<(index??0)?-1:1,i)}>
            <img alt="" loading="lazy" width="80" height="50" src={url(slug,item.small)}/>
          </button>)}</div>}
      </div>
    </div>
    <div className="cycle-axis">
      <div className="cycle-bands" aria-hidden="true"><span>{t('Rabi')}</span><span>{t('Kharif')}</span><span>{t('Rabi')}</span></div>
      <input {...edge.slider} style={edge.style} className="edge-slide" type="range" min="1" max="12" step="1"
        aria-label={t('Season timeline')} value={month} aria-valuetext={[label(month),t(seasonAt(month)),stage].join(', ')}
        onChange={e=>move(e.target.valueAsNumber,Math.sign(e.target.valueAsNumber-month))}/>
      <div className="cycle-ticks" aria-hidden="true">{names.map((s,i)=><span key={i}
        data-current={month===i+1} data-growing={!!calendarAt(crop,i+1).key}>
        {locale==='en'?<><bdi className="cycle-short">{s.slice(0,3)}</bdi><bdi className="cycle-number">{displayDigits(i+1)}</bdi></>:displayDigits(i+1)}</span>)}</div>
    </div>
    <small className="cycle-note">{t('Typical crop calendar · illustrative photos')}
      {crop.season==='year_round'?' · '+t('Year-round'):''}</small>
  </LiquidGlass>;
}