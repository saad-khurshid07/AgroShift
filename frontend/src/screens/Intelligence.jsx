import {useContext,useEffect,useState} from 'react';
import {createPortal} from 'react-dom';
import {FileDown,Link2,ChevronDown} from 'lucide-react';
import LiquidGlass from '../LiquidGlass.jsx';
import {Language,Loading,Notice,useResource,human} from '../shared.jsx';
import {Count} from '../Feedback.jsx';
import {api} from '../api.js';
import './intelligence.css';
import {LocalePicker} from '../Auth.jsx';
import {languages,tag,badge,translateKey,displayDigits} from '../i18n.js';

const title='Field Intelligence Report|کھیت کی تجزیاتی رپورٹ';
const ur={
 heading:'بالیاں نکلنا',grain_fill:'دانہ بھرنا',establishment:'ابتدائی بڑھوتری',tillering:'شاخیں بننا',boll_opening:'ٹینڈے کھلنا',cutting_season:'کٹائی',flowering:'پھول آنا',flowering_boll_set:'پھول اور ٹینڈے',flowering_pod_fill:'پھول اور پھلی',growth_cuts:'بڑھوتری اور کٹائی',pod_fill:'پھلی بھرنا',transplant_establishment:'منتقلی اور جڑ پکڑنا',vegetative:'نباتاتی بڑھوتری',
 forecast_stale:'پرانی پیش گوئی',forecast_not_fetched:'پیش گوئی موصول نہیں ہوئی',critical:'شدید',moderate:'درمیانہ',watch:'نگرانی',wind:'ہوا',heavy_rain:'تیز بارش',
 min_c:'کم ترین درجہ حرارت',max_c:'زیادہ ترین درجہ حرارت',rain_mm:'بارش ملی میٹر',rain_probability_pct:'بارش کا امکان ٪',wind_kmh:'ہوا کلومیٹر فی گھنٹہ',weighted_heat_days:'مرحلے کے مطابق گرم دن',dry_spell_probability:'خشک وقفے کا امکان',deficit_mm:'پانی کی کمی ملی میٹر',frost_days:'پالے کے دن',hardiness:'پالے کی برداشت',extreme_rain_days:'شدید بارش کے دن',soil_anomaly:'جڑوں کی نمی میں فرق',sensitive_stage:'حساس مرحلہ',rainfed:'بارانی',slow_draining:'سست نکاسی',unknown_soil:'نامعلوم مٹی',water_downgrade:'پانی کی دستیابی کے باعث خطرے میں کمی',

 wheat:'گندم',cotton:'کپاس',rice:'چاول',sorghum:'جوار',chickpea:'چنا',mungbean:'مونگ',berseem:'برسیم',maize:'مکئی',mustard:'سرسوں',oats:'جئی',alfalfa:'لوسرن',
 rabi:'ربی',kharif:'خریف',year_round:'سال بھر',heat:'گرمی',drought:'خشک سالی',frost:'پالا',dry:'خشک',normal:'معمول',wet:'مرطوب',
 complete:'مکمل',partial:'جزوی',unavailable:'دستیاب نہیں',limited:'محدود',ready:'تیار',unknown:'نامعلوم',ambiguous:'غیر واضح',separated:'الگ',
 missing_weather:'موسمی ریکارڈ نامکمل',need_last_watering:'آخری آبپاشی کی تاریخ درکار ہے',irrigate:'آبپاشی درکار ہے',wait_for_rain:'بارش کا انتظار کریں',soon:'جلد',not_needed:'فی الحال ضرورت نہیں',water_deficit:'پانی کی کمی',waterlogging:'پانی کھڑا ہونا',soil_drying:'مٹی کی خشکی',high:'زیادہ',medium:'درمیانہ',low:'کم'
};
function translate(lang,text){
 const [en,local]=String(text).split('|');
 const source=translateKey(lang,en);
 if(source!==en)return displayDigits(source);
 if(lang==='ur'&&local)return displayDigits(local);
 return displayDigits(en.replace(/\b[a-z_]+\b/g,w=>{
  if(!Object.hasOwn(ur,w))return w.replaceAll('_',' ');
  if(lang==='ur')return ur[w];
  const name=human(w), translated=translateKey(lang,name);
  return translated===name&&local?w.replaceAll('_',' '):translated;
 }));
}
function Info({section,lang,print=false}){
 const t=s=>translate(lang,s);
 return <>
  <p className="fi-source"><bdi>{section.source}</bdi> · {t(section.confidence)}</p>
  <dl>{section.rows.map(({label,value,unit},i)=><div key={i}>
    <dt>{t(label)}</dt>
    {value!=='' && <dd dir={unit?"ltr":"auto"}>{typeof value==='number'&&!print&&unit==='/100'?<Count value={value} digits={2}/>:<bdi>{label.startsWith('Field|')?value:value==null?'—':t(value)}</bdi>} <bdi>{unit}</bdi></dd>}
  </div>)}</dl>
 </>;
}
function Paper({data,secondary}){
 return createPortal(<div className="fi-paper">{['en',secondary].map(lang=>
  <article key={lang} lang={tag(lang)} dir={lang==='en'?'ltr':'rtl'}>
   <small>{badge(lang)} AgroShift · {data.version} · <bdi>{data.generated.slice(0,16)} UTC</bdi></small>
   <h1>{translate(lang,title)} · {translate(lang,data.crop)}</h1>
   <p>{translate(lang,'A dash means unavailable. Confirm with a local agricultural expert.|لکیر کا مطلب معلومات دستیاب نہیں۔ مقامی زرعی ماہر سے تصدیق کریں۔')}</p>
   {data.sections.map((s,i)=><section key={i}><h2>{i+1} · {translate(lang,s.title)}</h2><Info section={s} lang={lang} print/></section>)}
  </article>)}</div>,document.body);
}
function estimateSection({assumptions:a,results,ranking,version}){
 const rows=[];
 const add=(label,value,unit='')=>rows.push({label,value,unit});
 const n=v=>v==null?'–':v.toFixed(2);
 add('Private estimate · verify locally. Actual yields, costs and prices vary.|نجی تخمینہ، مقامی تصدیق کریں۔ پیداوار، لاگت اور قیمت مختلف ہو سکتی ہے۔',a.date);
 add('Area and climate change|رقبہ اور موسمی تبدیلی',a.area+' ac · '+(a.hot?'+2':'0')+' °C · '+(a.dry?'−30':'0')+'%');
 add('Yield / price / cost changes|پیداوار، قیمت، لاگت میں تبدیلی',[a.yield_pct,a.price_pct,a.cost_pct].join('% / ')+'%');
 const totals=cases=>['pessimistic','expected','optimistic'].map(k=>n(cases[k])).join(' / ');
 for(const v of a.items){
  const r=results[v.crop], c=r.cases;
  add(v.crop,v.yield_kg+' kg/ac × '+v.price+' PKR / '+v.kg_per_unit+' kg − '+n(v.cost)+' PKR/ac');
  add('Sensitivity / price date / cost date|حساسیت، قیمت اور لاگت کی تاریخ',[v.sensitivity,v.price_source?.date||a.date,v.cost_source?.date||a.date].join(' / '));
  for(const m of ['net','field'])add(m==='net'?'Low / expected / high per acre|فی ایکڑ کم، متوقع، زیادہ':'Whole field|پورا کھیت',totals(Object.fromEntries(Object.entries(c).map(([k,x])=>[k,x[m]]))),'PKR');
  add('Break-even|نہ نفع نہ نقصان',n(c.expected.break_price)+' PKR/kg · '+n(c.expected.break_yield)+' kg/ac');
 }
 if(ranking){
  add('Profit / water / soil weights|منافع، پانی، زمین کے وزن',['profit','water','soil'].map(k=>n(ranking.weights[k])).join(' / '));
  ranking.top.forEach(p=>add(p.crops.join(' · '),totals(p.totals),'PKR'));
 }
 return {rows,title:'Estimated profit|متوقع منافع',source:'NASA POWER · '+version,confidence:'Low · manual assumptions|کم اعتماد، ذاتی مفروضے'};
}

function ReportBody({data,lang,estimate}){
 const secondary=lang==='en'?'ur':lang;
 const t=s=>translate(lang,s);
 return <>
  <div className="fi-tools"><span><bdi>{data.generated.slice(0,16)} UTC</bdi> · {data.version}</span>
  <button onClick={async()=>{
    document.body.classList.add('print-field');
    try {await document.fonts.ready;window.print()} finally {document.body.classList.remove('print-field')}
  }}><FileDown size={18}/>{t('Export as PDF')} · EN + {languages[secondary][0]}</button></div>
  <small>{t('Choose Save as PDF in Print. A dash means unavailable. Verify with a local agricultural expert.|پرنٹ میں پی ڈی ایف محفوظ کریں۔ لکیر کا مطلب معلومات دستیاب نہیں۔ مقامی زرعی ماہر سے تصدیق کریں۔')}</small>
  {data.sections.map((s,i)=><LiquidGlass as="details" level={1} key={data.crop+i} open={i===0} className="fi-fold">
    <summary><span>0{i+1}</span>{t(s.title)}<ChevronDown aria-hidden="true"/></summary>
    <Info section={s} lang={lang}/>
  </LiquidGlass>)}
  <Paper secondary={secondary} data={estimate&&!data.public?{...data,sections:[...data.sections,estimateSection(estimate)]}:data}/>
 </>;
}
function Sharing({base,path,lang,enabled}){
 const t=s=>translate(lang,s);
 const list=useResource(base+'/shares');
 const [url,setUrl]=useState(null),[busy,setBusy]=useState(false),[error,setError]=useState('');
 async function act(id){
  setBusy(true);setError('');
  try{
   if(id){
    await api('/report-shares/'+id,{method:'DELETE'});
    if(url?.id===id)setUrl(null);
   }else{
    const item=await api(path,{method:'POST'});
    setUrl({id:item.id,text:location.origin+location.pathname+'#shared/'+item.token});
   }
   list.reload();
  }catch(e){setError(e.message)}finally{setBusy(false)}
 }
 return <LiquidGlass as="details" level={1} className="fi-share"><summary><Link2 size={17}/>{t('Share link|رابطہ شیئر کریں')}</summary>
  <p>{t('Anyone with this link can read the crop, climate, soil and rotation snapshot for 24 hours. Field identity, coordinates, area, current crops, live forecast, watering logs and finances are hidden. Copies cannot be recalled.|رابطے والا کوئی بھی شخص ۲۴ گھنٹے تک فصل، موسم، مٹی اور گردش دیکھ سکتا ہے۔ نام، مقام، رقبہ، موجودہ فصلیں، پیش گوئی، آبپاشی اور مالی ریکارڈ پوشیدہ ہیں۔ بنائی گئی نقول واپس نہیں لی جا سکتیں۔')}</p>
  {enabled && <button disabled={busy} onClick={()=>act()}>{t('Create read-only link|صرف دیکھنے کا رابطہ بنائیں')}</button>}
  {url&&<label>{t('Copy this link now|ابھی رابطہ نقل کریں')}<input dir="ltr" readOnly value={url.text} onFocus={e=>e.target.select()}/></label>}
  <Notice tone="error">{error||list.error}</Notice>
  {list.data?.map(s=><div className="fi-tools" key={s.id}>{t(s.crop)} · {new Date(s.expires).toLocaleString(lang)}
   <button disabled={busy} onClick={()=>act(s.id)}>{t('Revoke|منسوخ کریں')}</button></div>)}
 </LiquidGlass>;
}
export function CropBrief({run,crops,initial,children}){
 const {locale}=useContext(Language);
 const t=s=>translate(locale,s);
 const [choice,pick]=useState(initial||'');
 const crop=crops.some(c=>c.slug===choice)?choice:'';
 const data=useResource(crop?'/rotation-runs/'+run.id+'/field-report?crop='+encodeURIComponent(crop):null);
 const sections=data.data?.sections;
 return <LiquidGlass as="div" level={1} className="fi-brief stack" aria-live="polite">
  <div className="section-head"><h3>{t('Crop outlook|فصل کا جائزہ')}</h3>
   <label>{t('Report crop|رپورٹ کی فصل')}<select value={crop} onChange={e=>pick(e.target.value)}>
    <option value="">{t('Choose a crop|فصل منتخب کریں')}</option>
    {crops.map(c=><option key={c.slug} value={c.slug}>{t(c.slug)}</option>)}
   </select></label></div>
  {data.loading&&<Loading/>}
  <Notice tone="error">{data.error}</Notice>
  {sections&&<>
   <dl>{[[3,0,'Climate fit|موسمی موزونیت'],[4,1,'Historical flags|تاریخی خطرات'],[5,1,'Water demand|پانی کی ضرورت']].map(([i,j,label])=>{
    const row=sections[i].rows[j];
    return <div key={i}><dt>{t(label)}</dt><dd><bdi>{row.value==null?t('No data|معلومات دستیاب نہیں'):row.value+' '+row.unit}</bdi></dd></div>
   })}</dl>
   <small>{sections[3].source} · {t(sections[3].confidence)} · {t('Drought is historical|خشک سالی کا خطرہ تاریخی ہے')}</small>
   <a href={'#guide?run='+run.id+'&crop='+crop}>{t('Full field report in Crop Guide|فصل گائیڈ میں مکمل رپورٹ')}</a>
  </>}
  {crop&&children?.(crops.find(c=>c.slug===crop))}
 </LiquidGlass>;
}

export function GuideReport({field,crop,crops,pick,query}){
 const {locale}=useContext(Language);
 const t=s=>translate(locale,s);
 const dash=useResource('/fields/'+field.id+'/dashboard');
 const requested=query.get('run');
 const chosen=useResource(requested?'/rotation-runs/'+requested:null);
 const id=chosen.data?.field_id===field.id?requested:dash.data?.latest_rotation_run;
 const baseline=useResource(id&&id!==requested?'/rotation-runs/'+id:null);
 const run=id===requested?chosen.data:baseline.data;
 if(chosen.loading||baseline.loading||(!run&&dash.loading))return <Loading/>;
 if(!run||run.field_id!==field.id||run.archive_reason||!['ready','partial'].includes(run.status))
  return <LiquidGlass as="div" level={2} className="panel stack"><Notice tone="error">{baseline.error||chosen.error||dash.error}</Notice>
   <a href="#planner">{t('Run a comparison for this field to see its report|رپورٹ کے لیے اس کھیت کا موازنہ کریں')}</a></LiquidGlass>;
 return <Intelligence key={run.id} run={run} crops={crops} crop={crop} pick={pick}/>;
}

function Intelligence({run,crops,crop,pick}){
 const {locale}=useContext(Language);
 const t=s=>translate(locale,s);
 const saved=useResource('/fields/'+run.field_id+'/estimates');
 const matches=saved.data?.filter(x=>x.assumptions.run===run.id)||[];
 const [choice,select]=useState(()=>new URLSearchParams(location.hash.split('?')[1]).get('estimate')||'');

 const base='/rotation-runs/'+run.id;
 const path=base+'/field-report?crop='+encodeURIComponent(crop);
 const data=useResource(run.archive_reason?null:path);
 return <LiquidGlass as="section" level={2} className="fi stack">
  <LiquidGlass className="fi-head"><h2>{t(title)}</h2>
  {!run.archive_reason&&<label>{t('Report crop|رپورٹ کی فصل')}<select value={crop} onChange={e=>pick(e.target.value)}>
    {crops.map(c=><option key={c.slug} value={c.slug}>{t(c.slug)}</option>)}</select></label>}</LiquidGlass>
  {data.loading&&<Loading shape="comparison"/>}
  <Notice tone="error">{data.error}</Notice>
  <Notice tone="error">{saved.error}</Notice>
  {!!matches.length&&<label>{t('Private estimate in PDF only|صرف ذاتی پی ڈی ایف میں تخمینہ')}<select value={choice} onChange={e=>select(e.target.value)}>
   <option value="">—</option>{matches.map(x=><option key={x.id} value={x.id}>{new Date(x.created).toLocaleString(locale)} · {Object.keys(x.results).map(t).join(', ')}</option>)}
  </select></label>}
  {data.data&&<ReportBody key={crop+locale} lang={locale} data={data.data} estimate={matches.find(x=>x.id===choice)}/>}
  <Sharing key={crop} base={base} path={path} lang={locale} enabled={!!data.data}/>
 </LiquidGlass>;
}
export function PublicReport(){
 const [lang,setLang]=useState('en'),[data,set]=useState(null);
 useEffect(()=>{
  const token=location.hash.slice(8);
  fetch('/api/v1/shared-report',{method:'POST',credentials:'omit',headers:{'Content-Type':'application/json'},body:JSON.stringify({token})})
   .then(r=>r.ok?r.json():false).then(set).catch(()=>set(false));
 },[]);
 useEffect(()=>{document.documentElement.lang=tag(lang);document.documentElement.dir=lang==='en'?'ltr':'rtl'},[lang]);
 return <LiquidGlass as="main" level={2} className="fi stack public-fi" lang={tag(lang)} dir={lang==='en'?'ltr':'rtl'}>
  <div className="fi-tools">AgroShift<LocalePicker locale={lang} setLocale={setLang}/></div>
  <h1>{translate(lang,title)}</h1>
  {data===null?'…':data===false?translate(lang,'Link expired, revoked or unavailable.|رابطہ ختم ہو گیا یا دستیاب نہیں۔'):<>
   <p>{translate(lang,'Read-only · expires|صرف مطالعہ · اختتام')} {new Date(data.expires).toLocaleString(lang)}</p>
   <ReportBody data={data} lang={lang}/></>}
 </LiquidGlass>;
}