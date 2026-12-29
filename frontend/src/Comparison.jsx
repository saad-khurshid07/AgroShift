import {useEffect,useState} from 'react';
import {api} from './api.js';
import {fmt,human,useResource,useText,variantName} from './shared.jsx';
import {Count} from './Feedback.jsx';
import LiquidGlass from './LiquidGlass.jsx';
import './comparison.css';

const metrics={water:'Water fit',climate:'Climate safety',soil:'Soil health',erosion:'Land protection',pest:'Pest break',income:'Income potential'};
const axes=Object.keys(metrics);
const reasons={missing_drought:'Missing drought history',missing_aligned_history:'Missing aligned seasons',soc_reference:'Regional soil carbon benchmarks unavailable',
  select_estimate:'Select a saved estimate',incomplete_estimate:'Missing crop costs or returns',infeasible:'Constraints exceeded',missing_sequence:'Missing rotation',
  missing_family:'Missing family',missing_calendar:'Missing calendar',zero_weights:'Choose a positive weight',insufficient_plans:'Two feasible rotations required',
  missing_scores:'Missing scores with positive weights'};
const fixed=n=>Number(n).toFixed(2);
const line=(i,value)=>{
  const angle=i*Math.PI/3;
  return [120+value*Math.sin(angle),120-value*Math.cos(angle)];
};

function Radar({plans}){
  // Only connect adjacent known values. Missing evidence is never plotted as zero.
  return <svg className="cmp-radar" viewBox="0 0 240 240" aria-hidden="true">
    {[20,40,60,80,100].map(r=><polygon key={r} points={axes.map((_,i)=>line(i,r)).join(' ')} fill="none" stroke="#9ba997"/>)}
    {axes.map((k,i)=>{
      const [x,y]=line(i,100),[tx,ty]=line(i,112);
      return <g key={k}><line x1="120" y1="120" x2={x} y2={y} stroke="#9ba997"/>
        <text x={tx} y={ty+4} textAnchor="middle" fontSize="12" fill="#153522">{i+1}</text></g>;
    })}
    {plans.map((p,j)=><g key={p.kind} className={'cmp-tone-'+j} stroke="var(--series)" fill="var(--series)">
      {axes.map((k,i)=>{
        const v=p.scores[k],next=p.scores[axes[(i+1)%6]];
        if(v==null)return null;
        const [x,y]=line(i,v),[x2,y2]=line(i+1,next);
        return <g key={k}>{next!=null&&<line x1={x} y1={y} x2={x2} y2={y2} strokeWidth="2" strokeDasharray={['3 3','none','7 3'][j]}/>}
          {j===0?<rect x={x-3} y={y-3} width="6" height="6"/>:j===1?<circle cx={x} cy={y} r="4"/>:<polygon points={[[x,y-4],[x+4,y+3],[x-4,y+3]].join(' ')}/>}</g>;
      })}
    </g>)}
  </svg>;
}

function Verdict({data,apply}){
  const t=useText(), d=data.decision;
  const name=k=>t(variantName[k]);
  const tie=d.winners.length>1;
  const eligible=data.plans.filter(p=>p.feasible);
  const alternatives=axes.filter(k=>eligible.every(p=>p.scores[k]!=null)&&
    !d.winners.every(kind=>fixed(eligible.find(p=>p.kind===kind).scores[k])===fixed(Math.max(...eligible.map(p=>p.scores[k])))));
  const focus=alternatives.sort((a,b)=> (d.comparisons[0]?.differences[a]??0)-(d.comparisons[0]?.differences[b]??0))[0];
  return <div className="cmp-verdict" aria-live="polite">
    {d.reason?<><h3>{t(reasons[d.reason])}</h3>
      {d.missing.map(k=><p key={k}><strong>{t(metrics[k])}</strong> · {t(reasons[eligible.find(p=>p.missing[k]).missing[k]])}</p>)}
      {!!d.missing.length&&<button className="quiet" onClick={()=>apply(Object.fromEntries(axes.map(k=>[k,d.missing.includes(k)?0:data.weights[k]])))}>{t('Set missing weights to zero')}</button>}</>:
    <><h3>{t(tie?'Joint leaders':'Best choice')} · {d.winners.map(name).join(' / ')}</h3>
      <p>{t('Lead in points')} <bdi>{fixed(d.margin)}</bdi> · {t(data.confidence==='low'?'Low confidence':'Moderate confidence')}{data.weights.erosion>0&&data.soil_basis==='unknown'&&<> · {t('Unknown soil texture')}</>}{data.weights.income>0&&<> · {t('Manual estimate')}</>}</p>
      {d.comparisons.map(({against,differences})=>{
        const sorted=Object.entries(differences).sort((a,b)=>b[1]-a[1]);
        return <div key={against}>
          <strong>{name(d.winners[0])} / {name(against)} · {t('Weighted points')}</strong>
          {[1,-1].map(sign=>{
            const terms=sorted.filter(([,v])=>sign*v>0);
            return terms.length?<p key={sign}>{t(sign>0?'Advantages':'Trade-offs')} · {terms.map(([k,v])=><span key={k}>{t(metrics[k])} <bdi>{v>0?'+':''}{Math.abs(v)<.01?v:fixed(v)}</bdi> </span>)}</p>:null;
          })}
          {sorted.every(([,v])=>!v)&&<p>{t('Equal contributions')}</p>}
        </div>;
      })}
      {focus?<button className="quiet" onClick={()=>apply(Object.fromEntries(axes.map(k=>[k,k===focus?5:0])))}>{t('Try one priority')} · {t(metrics[focus])} → {eligible.filter(p=>fixed(p.scores[focus])===fixed(Math.max(...eligible.map(q=>q.scores[focus])))).map(p=>name(p.kind)).join(' / ')}</button>:
        <p>{t('No single better alternative on available scores')}</p>}</>}
    <small>{t('Expert guidance')}</small>
  </div>;
}

function Column({p,index,data}){
  const t=useText(), ev=p.evidence, net=p.net_pkr;
  const active=data.plans.filter(q=>q.feasible);
  const winner=data.decision.winners.includes(p.kind);
  return <article className={'cmp-plan cmp-tone-'+index+(winner?' cmp-winner':'')}>
    <div className="cmp-top"><h3><span aria-hidden="true">{['■','●','▲'][index]}</span> {t(variantName[p.kind])}</h3>
      {p.overall!=null?<bdi dir="ltr"><Count value={p.overall} format={fixed}/> / 100</bdi>:<small>{t(p.feasible?'Insufficient data':p.crops.length?'Constraints exceeded':'Missing rotation')}</small>}</div>
    {axes.map(k=>{
      const v=p.scores[k];
      const best=p.feasible&&v!=null&&active.length>1&&active.every(q=>q.scores[k]!=null&&+fixed(q.scores[k])<=+fixed(v));
      return <div className={'cmp-row'+(best?' cmp-best':'')} key={k}>
        <span>{t(metrics[k])}</span>
        {v==null?<small title={t(reasons[p.missing[k]])}>{t('Insufficient data')}</small>:<>
          <bdi>{best&&<span aria-label={t('Highest score')} role="img">★ </span>}<Count value={v} format={fixed}/></bdi>
          <div className="cmp-bar"><div style={{width:v+'%'}}/></div></>}
      </div>;
    })}
    {net!=null&&<strong>{net<0?t('Loss'):t('Expected net')} · <bdi>PKR {fmt(net,2)}</bdi></strong>}
    {!!p.crops.length&&<details><summary>{t('Score evidence')}</summary>
      {axes.map(k=>p.missing[k]&&<p key={k}>{t(metrics[k])} · {t(reasons[p.missing[k]])}</p>)}
      <p>{t('Water fit')} · {ev.demand_mm} mm · {t('Budget fit')} {fmt(ev.budget_fit*100)}% · {t('Supply')} {ev.supply==null?'—':fmt(ev.supply*100)+'%'}</p>
      <p>{t('Sowing year proxy')} · {ev.complete_years} · KNN <bdi>{ev.neighbors.join(', ')||'—'}</bdi> · {ev.analog_stress==null?'—':fmt(ev.analog_stress*100)+'%'}</p>
      <p>K-Means · {ev.cluster_stress==null?'—':fmt(ev.cluster_stress*100)+'%'} {Object.entries(ev.groups).map(([label,g])=><span key={label}> · {t(label)} ({g.n}) {fmt(g.stress*100)}%</span>)}</p>
      <p>{t('Sequence soil score')} · {fmt(ev.sequence_soil)} · SoilGrids SOC —</p>
      <p>{t('Land protection')} · {fmt(ev.erosion)} · {t('Covered months')} <bdi>{ev.covered_months}/48</bdi> · {t(human(data.soil_basis))}</p>
      <p>{t('Pest break')} · {fmt(ev.diversity)} · {t('Family gaps')} <bdi>{ev.gaps?.join(', ')||'—'}</bdi></p>
    </details>}
    {[...new Set(p.violations.flatMap(v=>v.codes))].map(code=><small key={code}>{t(({cycle_water_cap:'Cycle water limit exceeded',soil_builder_four_slot_window:'No soil-builder in four seasons'})[code]||human(code))}</small>)}
  </article>;
}

export default function Comparison({run}){
  const t=useText();
  const saved=useResource('/fields/'+run.field_id+'/estimates');
  const options=(saved.data||[]).filter(e=>e.version==='profit-1'&&e.assumptions.run===run.id);
  const [weights,apply]=useState(null), [estimate,choose]=useState('');
  const [response,set]=useState(null);
  const body=JSON.stringify({weights:weights??undefined,estimate_id:estimate||undefined});
  useEffect(()=>{
    const controller=new AbortController();
    const timer=setTimeout(()=>api('/rotation-runs/'+run.id+'/comparison',{method:'POST',body:JSON.parse(body),signal:controller.signal})
      .then(data=>{if(!controller.signal.aborted)set({body,data})})
      .catch(error=>{if(!controller.signal.aborted)set(old=>({body,error:error.message,data:old?.data}))}),180);
    return ()=>{clearTimeout(timer);controller.abort()};
  },[run.id,body]);
  const data=response?.data, busy=response?.body!==body, error=response?.error;
  const values=weights||data?.weights;
  const source=run.results.provenance;
  return <LiquidGlass as="section" level={2} className="panel cmp" aria-busy={busy}>
    <div className="cmp-head"><div><small className="eyebrow">NASA POWER · {source.date_start.slice(0,4)}–{source.date_end.slice(0,4)} · {t(human(source.confidence)+' coverage')}</small>
      <h2>{t('Compare priorities')}</h2></div>
      <button className="quiet" onClick={()=>{apply(null);choose('');if(error)set(null)}}>{t('Reset priorities')}</button></div>
    {error&&!busy&&<p role="alert">{error}</p>}
    {!data&&busy&&<p role="status">{t('Loading…')}</p>}
    {data&&<>
      <div className="cmp-layout">
        <div className="cmp-controls">
          {axes.map((k,i)=><label key={k}><span><span>{i+1} · {t(metrics[k])}</span><bdi>{values[k]}</bdi></span>
            <input type="range" data-axis={k} min="0" max="5" step=".5" value={values[k]} onChange={e=>apply({...values,[k]:Number(e.target.value)})}/></label>)}
          <label>{t('Income potential')} · {t('Expected net')} · PKR
            <select value={estimate} onChange={e=>choose(e.target.value)}><option value="">{t(options.length?'Select a saved estimate':'No matching estimate')}</option>
              {options.map(e=><option key={e.id} value={e.id}>{e.assumptions.date} · {e.assumptions.area} ac · {e.id.slice(0,6)}</option>)}</select></label>
          {saved.error&&<small role="alert">{saved.error}</small>}
          {estimate&&<small>{t('Manual estimate')}</small>}
        </div>
        <div style={{visibility:busy||error?'hidden':'visible',display:'grid'}}><Radar plans={data.plans}/></div>
        <div className="cmp-response">{busy?<p role="status">{t('Loading…')}</p>:!error&&<Verdict data={data} apply={apply}/>}</div>
      </div>
      <div className="cmp-columns" style={{visibility:busy||error?'hidden':'visible'}}>{data.plans.map((p,i)=><Column key={p.kind} index={i} p={p} data={data}/>)}</div>
      <small>★ {t('Highest score')} · {t('Weighted average')} / 100 · {t('Original search scores stay unchanged')}</small>
    </>}
  </LiquidGlass>;
}
