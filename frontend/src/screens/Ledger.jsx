import LiquidGlass from '../LiquidGlass.jsx';
import Profit,{SavedEstimates} from './Profit.jsx';
import {Confirm,Count,Handle} from '../Feedback.jsx';
import { useRef, useState } from 'react';
import { ExternalLink, Plus } from 'lucide-react';
import { api } from '../api.js';
import { EmptyField, Expert, Header, Notice, Loading, human, useResource, useText, useWork } from '../shared.jsx';
import './ledger.css';

const money = value => 'PKR ' + String(value).replace(/\B(?=(\d{3})+(?!\d))/g, ',');
function localDay(zone) {
  return new Intl.DateTimeFormat('sv-SE', { timeZone: zone || 'Asia/Karachi' }).format(new Date());
}

export default function Ledger({ screen, query }) {
  const { field, farm } = useWork();
  return field ? <Book key={screen + field.id + query.toString()} query={query} field={field} farm={farm} market={screen === 'market'} /> : <EmptyField />;
}

function Book({ field, farm, market, query }) {
  const t = useText();
  const base = '/fields/' + field.id;
  const blank = () => ({ type: market ? 'price' : 'task', date: localDay(farm?.timezone), description: '', amount: '', unit: '' });
  const [draft, setDraft] = useState(blank);
  const [start, changeStart] = useState('');
  const [end, changeEnd] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [saved, setSaved] = useState(false);
  const dialog = useRef(null);
  const dates = '?' + new URLSearchParams({ ...(start && { start }), ...(end && { end }) });
  const entries = useResource(base + (market ? '/market' : '/records' + dates));
  const summary = useResource(market ? null : base + '/record-summary' + dates);
  const rows = market ? entries.data?.prices : entries.data;
  const sales = entries.data?.own_sales || [];
  const peak = Math.max(1, ...sales.map(x => Number(x.amount)));
  const financial = ['price','sale','cost'].includes(draft.type);
  function open(row) {
    setError(''); setSaved(false); setDraft(row || blank()); dialog.current.showModal();
  }
  async function save(row, method, body) {
    setBusy(true); setError(''); setSaved(false);
    try {
      await api(row.id ? '/records/' + row.id : base + '/records', { method, body });
      dialog.current.close(); entries.reload(); summary.reload(); setSaved(true);
    } catch (e) { setError(e.message); }
    finally { setBusy(false); }
  }
  function submit(e) {
    e.preventDefault();
    const { type, date, description, amount, unit } = draft;
    save(draft, draft.id ? 'PATCH' : 'POST', { type, date, description,
      amount: financial ? amount : null, unit: market ? unit : '' });
  }
  const input = name => ({ value: draft[name] ?? '', onChange: e => setDraft({ ...draft, [name]: e.target.value }) });
  return <div className="journal">
    <Header title={t(market ? 'Market' : 'Records')} subtitle={field.name}
      action={<button disabled={busy} onClick={() => open()}><Plus size={16}/>{t(market ? 'Add manual price' : 'Add record')}</button>} />
    <Notice tone="error">{entries.error || summary.error || (!dialog.current?.open && error)}</Notice>
    <p role="status">{saved && <Confirm>{t('Changes saved')}</Confirm>}</p>
    {market ? <Profit field={field} prices={rows} today={localDay(farm?.timezone)} query={query}/> : <SavedEstimates base={base}/>}
    {market ? <LiquidGlass as="section" level={2} className="panel">
      <div className="section-head"><h2>{t('Recorded sales')}</h2>
        {entries.data && <a href={entries.data.official_url} target="_blank" rel="noreferrer">AMIS Punjab <ExternalLink size={15}/></a>}
      </div>
      <p>{t('Your field sales through')} {entries.data?.as_of} · {t('Manual prices are unverified. No live AMIS feed.')}</p>
      {sales.map(row => <div key={row.month} className="sale-bar">
        <time>{row.month}</time><span><i style={{width: 100 * Number(row.amount) / peak + '%'}}/></span>
        <bdi>{money(row.amount)}</bdi></div>)}
    </LiquidGlass> : <LiquidGlass as="section" level={2} className="panel">
      <div className="inline">
        <label>{t('From')}<input type="date" value={start} max={end} onChange={e => changeStart(e.target.value)}/></label>
        <label>{t('Through')}<input type="date" value={end} min={start} onChange={e => changeEnd(e.target.value)}/></label>
        <button className="quiet" onClick={() => { changeStart(''); changeEnd(''); }}>{t('All dates')}</button>
      </div>
      <LiquidGlass as="dl" level={2} className="ledger-totals">{['sales','costs','profit'].map(k =>
        <div key={k}><dt>{t(human(k))}</dt><dd><bdi>{summary.data ? <Count value={Number(summary.data[k])} format={n=>money(n===Number(summary.data[k])?summary.data[k]:n.toFixed(2))}/> : '—'}</bdi></dd></div>)}</LiquidGlass>
      <small>{t('Profit uses only recorded sales minus costs for these dates. Entries are self-reported.')}</small>
    </LiquidGlass>}
    <LiquidGlass as="section" level={2} className="panel">
      <h2>{t(market ? 'Manual prices' : 'Field journal')}</h2>
      {entries.loading && <Loading/>}
      {rows?.length === 0 && <LiquidGlass as="div" level={1} className="empty-book"><h3>{t('No entries yet')}</h3><p>{t(market?'Record a local quote with its date and unit.':'Start with a task, cost, sale or note for this field.')}</p><button className="quiet" disabled={busy} onClick={()=>open()}>{t(market?'Add manual price':'Add record')}</button></LiquidGlass>}
      {rows?.map(row => <LiquidGlass as="article" level={1} className="entry" key={row.id}>
        <div><small>{row.date} · {t(market ? 'Manual' : human(row.type))}</small>
          <p dir="auto">{row.description}</p>
          {row.type === 'task' && <label className="inline"><input type="checkbox" checked={row.done} disabled={busy}
            onChange={() => save(row,'PATCH',{done: !row.done})}/>{t('Completed')}</label>}
        </div>
        {row.amount && <strong><bdi>{money(row.amount)}</bdi> {market && <> / <bdi>{row.unit}</bdi></>}</strong>}
        <div className="inline">
          <button className="quiet" disabled={busy} onClick={() => open(row)}>{t('Edit')}</button>
          <button className="quiet" disabled={busy} onClick={() => window.confirm(t('Delete this entry?')) && save(row,'DELETE')}>{t('Delete')}</button>
        </div>
      </LiquidGlass>)}
    </LiquidGlass>
    <LiquidGlass as="dialog" level={3} className="panel entry-dialog" ref={dialog} aria-labelledby="entry-title" onCancel={event => busy && event.preventDefault()}><Handle close={()=>{if(!busy) dialog.current.close()}}/>
      <form onSubmit={submit}>
        <h2 id="entry-title">{t(draft.id ? 'Edit' : market ? 'Add manual price' : 'Add record')}</h2>
        {!market && <label>{t('Type')}<select {...input('type')} disabled={!!draft.id}>
          {['task','note','sale','cost'].map(k => <option key={k} value={k}>{t(human(k))}</option>)}</select></label>}
        <label>{t('Date')}<input type="date" {...input('date')} required/></label>
        <label>{t(market ? 'Crop and market' : 'Description')}<input dir="auto" {...input('description')} maxLength={300} required/></label>
        {financial && <label>{t('Amount (PKR)')}<input type="number" min="0.01" max="99999999999.99" step="0.01" {...input('amount')} required/></label>}
        {market && <label>{t('Unit')}<input {...input('unit')} maxLength={30} required/></label>}
        <Notice tone="error">{error}</Notice>
        <div className="inline"><button aria-busy={busy} disabled={busy}>{t('Save')}</button>
          <button type="button" className="quiet" disabled={busy} onClick={() => { setError(''); dialog.current.close(); }}>{t('Cancel')}</button>
        </div>
      </form>
    </LiquidGlass>
    <Expert/>
  </div>;
}
