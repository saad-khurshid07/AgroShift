import LiquidGlass from '../LiquidGlass.jsx';
import {useEffect,useState} from 'react';
import {api} from '../api.js';
import {Count} from '../Feedback.jsx';
import {useEdgeMotion} from '../edgeMotion.js';
import {fmt,human,Loading,Notice,useResource,useText} from '../shared.jsx';
import './profit.css';

const crops=['wheat','cotton','rice','maize','chickpea','sorghum','mungbean','mustard','berseem'];
const cases=['pessimistic','expected','optimistic'];
const disclaimer='This is an estimate, not a guarantee. Actual prices, yields and costs vary. Confirm with a local expert.';
const money=n=>n==null?'—':fmt(n,2);
const labels={yield_kg:'Yield (kg/acre)',price:'Price (PKR/unit)',kg_per_unit:'kg per unit',cost:'Cost (PKR/acre)',sensitivity:'Stress sensitivity (0–1)'};

function Slider({name,value,change,weight=false}){
 const edge=useEdgeMotion();
 const t=useText();
 return <label>{t(name)} · {value}{weight?'':'%'}
  <input {...edge.slider} style={edge.style} type="range" className="edge-slide" min={weight?0:-100} max="100" value={value} onChange={e=>change(+e.target.value)}/>
 </label>;
}

function Range({row,metric,bounds}){
 const [low,high]=bounds;
 const position=n=>((n-low)/(high-low||1)*100)+'%';
 const values=cases.map(k=>row.cases[k][metric]);
 return <div className="profit-range" dir="ltr" aria-hidden="true">
   <span style={{left:position(values[0]),width:position(values[2]+low-values[0])}}/>
   <i style={{left:position(0)}}/><b style={{left:position(values[1])}}/>
 </div>;
}

export function Outcomes({data}){
 const t=useText();
 const [metric,show]=useState('net');
 const rows=Object.entries(data.results);
 const amounts=rows.flatMap(([,row])=>row.cases?cases.map(k=>row.cases[k][metric]):[]);
 const bounds=[Math.min(0,...amounts),Math.max(0,...amounts)];
 const rank=data.ranking;
 const a=data.assumptions;
 const sources=Object.fromEntries(a.items.map(item=>[item.crop,item]));
 return <div className="stack outcomes">
  <div className="section-head"><h3>{t('Profit range')} · PKR</h3>
   <div className="inline">{['net','field'].map(k=><button key={k} className="quiet" aria-pressed={metric===k} onClick={()=>show(k)}>{t(k==='net'?'Per acre':'Whole field')}</button>)}</div></div>
  <small>{t('Line = zero profit · dot = expected')} · {a.area} ac · {a.date} · {a.hot?'+2 °C':'Δ 0 °C'} / {a.dry?'−30%':'Δ 0%'}</small>
  <small>{data.climate.source} · {data.climate.start} – {data.climate.end} · {data.climate.coverage} · KNN {data.climate.through}</small>
  <p className="pill amber">{t('Low confidence · manual economics, modeled climate')}</p>
  <small>{t('KNN uses matching sowing years as a proxy. The range spans the expected value and three climate group means.')}</small>
  {rows.map(([slug,row])=>!row.cases?<Notice key={slug}>{t(human(slug))} · {t(row.reason)}</Notice>:
   <LiquidGlass as="article" level={1} className="profit-item" key={slug}>
    <strong>{t(human(slug))} · {t(human(row.season))}</strong>
    <Range row={row} metric={metric} bounds={bounds}/>
    <div className="profit-cols">{cases.map(k=><div key={k}><small>{t(human(k))}</small>
     <bdi>{k==='expected'?<Count value={row.cases[k][metric]} digits={2}/>:money(row.cases[k][metric])}</bdi>
     <small>{money(row.cases[k].yield_kg)} kg/ac</small></div>)}</div>
    <p>{t('Break-even')} · {money(row.cases.expected.break_price)} PKR/kg · {money(row.cases.expected.break_yield)} kg/ac</p>
    <details><summary>{t('Assumptions and evidence')}</summary>
     <p>{t('Price')} · {sources[slug].price_source?t('Manual quote'):t('Manual')} · {sources[slug].price_source?.date||a.date} · {sources[slug].price} PKR / {sources[slug].kg_per_unit} kg</p>
     <p>{t('Cost')} · {sources[slug].cost_source?t('Records'):t('Manual')} · {sources[slug].cost_source?.date||a.date} · {money(sources[slug].cost)} PKR/ac</p>
     <p>{t('Yield')} · {sources[slug].yield_kg} kg/ac · {t('Stress sensitivity (0–1)')} · {sources[slug].sensitivity}</p>
     <p>{t('Yield × price − cost per acre')}</p>
     <p>{money(row.price)} PKR/kg × {money(row.cases.expected.yield_kg)} kg/ac − {money(row.cost)} PKR/ac</p>
     <p>{t('Climate groups')} · {row.seasons} {t('Seasons')} · {t('Mean stress')} {fmt(row.reference,4)}</p>
     {row.groups.map(g=><p key={g.label}>{t(human(g.label))} · n={g.n} {g.n===1?t('Single year'):''} · ×{fmt(g.low,4)} – {fmt(g.high,4)} · μ {fmt(g.factor,4)}</p>)}
     <p>KNN · {t('Sowing year / distance / yield factor')}</p>
     {row.neighbors.map(n=><div key={n.year}>{n.year} / {fmt(n.distance,4)} / ×{fmt(n.factor,4)}</div>)}
    </details>
   </LiquidGlass>)}
  {rank&&<section className="profit-rank stack"><h3>{t('Four-year ranking')} · PKR</h3>
   <p>{t("Weights are relative. Inputs repeat each season. Profit scales from 0 to 100 across eligible plans, ties score 50.")}</p><p>BFS · {rank.eligible} / {rank.valid} · {rank.excluded} {t('excluded for missing crop inputs or climate evidence')}</p>
   <small>{Object.entries(rank.weights).map(([k,v])=>t(human(k))+' '+fmt(v*100,1)+'%').join(' · ')}</small>
   {!rank.top.length&&<p>{t('Add crops for both seasons and a soil-builder.')}</p>}
   {rank.top.map((plan,i)=><LiquidGlass as="article" level={1} key={i}><strong>{i+1}. {fmt(plan.score,2)} / 100</strong>
    <p>{plan.crops.map(s=>t(human(s))).join(document.documentElement.dir==='rtl'?' ← ':' → ')}</p>
    <small>{['profit','water','soil'].map(k=>t(human(k))+' '+fmt(plan[k],2)).join(' · ')}</small>
    {cases.map(k=><div key={k}>{t(human(k))} · {money(plan.totals[k]/(metric==='net'?a.area:1))}</div>)}</LiquidGlass>)}
   {rank.genetic.winner&&<details><summary>GA · {t('Gap to best')} {fmt(rank.genetic.gap_to_exhaustive,4)}</summary>
    <p>{rank.genetic.winner.crops.map(s=>t(human(s))).join(' · ')}</p>
    <p>{t('Fitness')} {fmt(rank.genetic.winner.score,2)} · {t('Generations')} {rank.genetic.parameters.generations}</p></details>}
  </section>}
 </div>;
}

export function SavedEstimates({base}){
 const saved=useResource(base+'/estimates');
 const t=useText();
 return <LiquidGlass as="section" level={2} className="panel stack"><h2>{t('Saved estimates')}</h2>
  <Notice tone="error">{saved.error}</Notice>
  {saved.loading&&<Loading/>}
  <small>{t(disclaimer)}</small>
  {!saved.data?.length&&!saved.loading&&<a href="#market">{t('Profit estimator')}</a>}
  {saved.data?.map(data=><details key={data.id}><summary>{new Date(data.created).toLocaleString()} · {Object.keys(data.results).map(s=>t(human(s))).join(', ')}</summary>
   <Outcomes data={data}/>
   <details><summary>{t('Original assumptions')}</summary>
    {data.assumptions.items.map(v=><p key={v.crop}>{t(human(v.crop))} · {v.yield_kg} kg/ac · {v.price} PKR / {v.kg_per_unit} kg · {v.cost} PKR/ac · {v.sensitivity} · {v.cost_source?.date} {v.price_source?.date}</p>)}
    <p>{['yield','price','cost'].map(k=>t(human(k))+' '+data.assumptions[k+'_pct']+'%').join(' · ')}</p>
   </details>
   <a href={'#guide?crop='+data.assumptions.items[0].crop+'&run='+data.assumptions.run+'&estimate='+data.id}>{t('Field report PDF')}</a></details>)}
 </LiquidGlass>;
}

export default function Profit({field,prices,query,today}){
 const t=useText();
 const base='/fields/'+field.id;
 const dash=useResource(base+'/dashboard');
 const records=useResource(base+'/records');
 const run=query.get('run')||dash.data?.latest_rotation_run;
 const [area,setArea]=useState(field.area_acres??'');
 const [date,setDate]=useState(today);
 const [items,edit]=useState([]);
 const [options,set]=useState({hot:query.get('hot')==='1',dry:query.get('dry')==='1',rank:false,weights:{profit:50,water:50,soil:50},price_pct:0,yield_pct:0,cost_pct:0});
 const [preview,put]=useState(null),[saving,save]=useState(false),[message,note]=useState('');
 const valid=run&&area>0&&date&&items.length&&items.every(v=>Object.keys(labels).every(k=>v[k]!==''&&v[k]!=null));
 const invalid=valid&&(area<.01||area>1e6||items.some(v=>v.kg_per_unit<.001||v.kg_per_unit>1e6||v.sensitivity<0||v.sensitivity>1||v.cost<0||v.price<0||v.yield_kg<0||v.yield_kg>1e6||v.price>1e9||(!v.cost_id&&v.cost>1e10)));
 const payload=JSON.stringify({run,date,area,items,...options});
 const current=valid&&preview?.key===payload?preview:null;
 useEffect(()=>{
  note('');
  if(!valid||invalid)return;
  const abort=new AbortController();
  const timer=setTimeout(()=>api(base+'/estimates',{method:'POST',body:JSON.parse(payload),signal:abort.signal})
    .then(data=>put({key:payload,data})).catch(e=>{if(!abort.signal.aborted)put({key:payload,error:e.message})}),350);
  return ()=>{clearTimeout(timer);abort.abort()};
 },[base,payload,valid,invalid]);
 async function persist(){
  save(true);note('');
  try{await api(base+'/estimates',{method:'POST',body:{...JSON.parse(payload),save:true}});note(t('Saved'))}
  catch(e){note(e.message)}finally{save(false)}
 }
 function patch(crop,delta){edit(items.map(v=>v.crop===crop?{...v,...delta}:v))}
 return <LiquidGlass as="section" level={2} className="panel stack profit">
  <h2>{t('Profit estimator')}</h2><Notice>{t(disclaimer)}</Notice>
  <Notice tone="error">{dash.error||records.error||current?.error}</Notice>
  {!run?<a href="#planner">{t('Run comparison')}</a>:<>
  <p>{t('Enter manual assumptions per crop season. Use the full field area for each alternative.')}</p>
  <div className="profit-inputs"><label>{t('Area (acres)')}<input type="number" min=".01" step="any" value={area} onChange={e=>setArea(e.target.value)}/></label>
  <label>{t('Assumption date')}<input type="date" value={date} onChange={e=>setDate(e.target.value)}/></label></div>
  <div className="inline wrap">{crops.map(s=><button className="quiet" key={s} aria-pressed={items.some(v=>v.crop===s)}
   onClick={()=>edit(items.some(v=>v.crop===s)?items.filter(v=>v.crop!==s):[...items,{crop:s,kg_per_unit:1}])}>{t(human(s))}</button>)}</div>
  <small>{t('Oats and alfalfa lack modeled stage hazards. A dash means unavailable.')}</small>
  <small>{t('Sensitivity is a manual loss fraction per unit increase in stress. Zero disables climate adjustment.')}</small>
  <small>{t("A recorded cost replaces the manual cost each time that crop occurs. Tasks have no assumed price.")}</small>
  {items.map(v=><LiquidGlass as="fieldset" level={1} key={v.crop}><legend>{t(human(v.crop))}</legend>
   <div className="profit-inputs">
   {Object.entries(labels).map(([key,title])=><label key={key}>{t(title)}
    <input type="number" min={key==='kg_per_unit' ? 0.001 : 0} step="any" max={{sensitivity:1,kg_per_unit:1e6,yield_kg:1e6,price:1e9,cost:1e10}[key]} value={key==='cost'&&v.cost_id?(area>0?v.cost/area:''):v[key]??''}
      disabled={!!((key==='cost'&&v.cost_id)||(key==='price'&&v.quote_id))}
      onChange={e=>patch(v.crop,{[key]:e.target.value})}/></label>)}
   {[[prices,'quote_id','price','Manual quote'],[records.data?.filter(x=>x.type==='cost'),'cost_id','cost','Allocate one full-field cost instead']].map(([rows,id,key,label])=>
    rows?.length?<label key={id}>{t(label)}<select value={v[id]||''} onChange={e=>{
     const entry=rows.find(r=>r.id===e.target.value);
     patch(v.crop,{[id]:entry?.id,[key]:entry?.amount??'',...(id==='quote_id'?{kg_per_unit:''}:{})});
    }}><option value="">{t('Manual')}</option>{rows.map(r=><option key={r.id} value={r.id}>{r.date} · {r.description} · {r.amount} {r.unit}</option>)}</select></label>:null)}
   </div></LiquidGlass>)}
  <div className="profit-inputs">{['price','yield','cost'].map(k=><Slider key={k} name={human(k)} value={options[k+'_pct']} change={v=>set({...options,[k+'_pct']:v})}/>)}</div>
  <div className="inline wrap">{[['hot','+2 °C'],['dry','30% less rain'],['rank','Rank rotations by profit']].map(([k,l])=><label className="check" key={k}><input type="checkbox" checked={options[k]} onChange={e=>set({...options,[k]:e.target.checked})}/>{t(l)}</label>)}
   <a target="_blank" rel="noreferrer" href={'#whatif?run='+run+'&hot='+Number(options.hot)+'&dry='+Number(options.dry)}>{t('What-If')}</a></div>
  {options.rank&&<div className="profit-inputs">{Object.entries(options.weights).map(([k,value])=><Slider weight key={k} name={human(k)} value={value} change={v=>set({...options,weights:{...options.weights,[k]:v}})}/>)}</div>}
  {!valid?<p>{t('Choose crops and complete all inputs to preview.')}</p>:invalid?<Notice tone="error">{t("Check input limits. Area and kg per unit must be positive. Sensitivity must be between 0 and 1.")}</Notice>:!current?<Loading/>:current.data&&<>
   <Outcomes data={current.data}/>
   <button disabled={saving||Object.values(current.data.results).some(v=>v.reason)} onClick={persist}>{t('Save estimate')}</button>
   <p role="status">{message} <a href="#records">{t('Saved estimates')}</a></p>
  </>}
  </>}
 </LiquidGlass>;
}