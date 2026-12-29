import LiquidGlass from './LiquidGlass.jsx';
import { createContext, useContext, useEffect, useState } from 'react';
import { AlertCircle, Database, Leaf, ShieldCheck } from 'lucide-react';
import { api } from './api.js';
import { translateKey, numbering } from './i18n.js';
export const Language = createContext({ locale: 'en', setLocale: () => {} });
export const Work = createContext(null);
export const useWork = () => useContext(Work);
export function useText() {
  const { locale } = useContext(Language);
  return (key) => translateKey(locale,key);
}
export const human = (value) => {
  if (!value) return '';
  const words = String(value).replaceAll('_', ' ').replaceAll('-', ' ');
  return words[0].toUpperCase() + words.slice(1);
};
const formatters = new Map();
export const fmt = (value,digits=1) => {
  if (!Number.isFinite(value)) return '—';
  const lang = document.documentElement.lang;
  const key = lang + numbering() + ':' + digits;
  if (!formatters.has(key)) formatters.set(key,new Intl.NumberFormat(lang,{numberingSystem:numbering(),maximumFractionDigits:digits}));
  return formatters.get(key).format(value);
};
export const dateLabel = (value) => value ? new Intl.DateTimeFormat(document.documentElement.lang, { numberingSystem:numbering(), dateStyle: 'medium' })
  .format(new Date(value.length === 10 ? value + 'T12:00:00' : value)) : '—';
export const terminal = new Set(['ready', 'partial', 'failed']);
export const variantName = { current: 'Current', water_saver: 'Water-saving', soil_builder: 'Soil-building' };

export function useResource(path) {
  const [state, set] = useState({ path: null, data: null, error: '' });
  const [revision, bump] = useState(0);
  useEffect(() => {
    if (!path) return;
    const controller = new AbortController();
    api(path, { signal: controller.signal }).then((data) => set({ path, data, error: '' }))
      .catch((error) => { if (!controller.signal.aborted) set({ path, data: null, error: error.message }); });
    return () => controller.abort();
  }, [path, revision]);
  return { data: state.path === path ? state.data : null, error: state.path === path ? state.error : '',
    loading: Boolean(path && state.path !== path), reload: () => bump((previous) => previous + 1) };
}

export function usePolling(path) {
  const [state, set] = useState({ path: null, data: null, error: '' });
  useEffect(() => {
    if (!path) return;
    const controller = new AbortController();
    let timer;
    const started = Date.now();
    async function poll() {
      try {
        const data = await api(path, { signal: controller.signal });
        if (controller.signal.aborted) return;
        set({ path, data, error: '' });
        if (!terminal.has(data.status)) {
          if (Date.now() - started > 12 * 60 * 1000) {
            set({ path, data, error: 'Still pending. Reopen this page to check the worker and resume polling.' });
          } else timer = setTimeout(poll, data.worker_online === false ? 5000 : 1500);
        }
      } catch (error) {
        if (!controller.signal.aborted) set({ path, data: null, error: error.message });
      }
    }
    poll();
    return () => { clearTimeout(timer); controller.abort(); };
  }, [path]);
  return state.path === path ? state : { data: null, error: '' };
}

export function Brand() {
  const t = useText();
  return <span className="brand"><Leaf size={23} aria-hidden="true" /> {t('AgroShift')}</span>;
}
export function Notice({ children, tone = 'quiet' }) {
  if (!children) return null;
  return <LiquidGlass level={1} className={'notice ' + tone} role={tone === 'error' ? 'alert' : 'status'}>
    {tone === 'error' && <AlertCircle size={18} aria-hidden="true" />} <div>{children}</div>
  </LiquidGlass>;
}
export function Loading({shape='block'}) {
  const t = useText();
  return <div role="status" className={'loading loading-'+shape}>{Array.from({length:shape==='comparison'?3:2},(_,i)=><span key={i} className="skeleton" />)}{t('Loading…')}</div>;
}
export function Header({ title, subtitle, action }) {
  const t=useText();
  const {screen}=useWork()||{};
  const section=({fields:'Field management',alerts:'Field conditions',water:'Field conditions',planner:'Crop planning',guide:'Crop planning',studio:'Crop planning',whatif:'Crop planning',records:'Farm business',market:'Farm business',chat:'Support',help:'Support',settings:'Account'})[screen];
  return <header className="page-heading"><div>{section&&<small className="eyebrow">{t(section)}</small>}<h1>{title}</h1>{subtitle && <p dir="auto">{subtitle}</p>}</div>{action}</header>;
}
export function EmptyField() {
  const t = useText();
  return <LiquidGlass as="section" level={2} className="panel empty"><Leaf size={26} aria-hidden="true" /><h2>{t('No field selected')}</h2>
    <a href="#fields" className="button">{t('Field setup')}</a></LiquidGlass>;
}
export function Expert() {
  const t = useText();
  return <p className="expert"><ShieldCheck size={17} aria-hidden="true" /> {t('Expert guidance')}</p>;
}
export function Source({ value, name }) {
  const t = useText();
  const status = value?.status || (value?.confidence ? 'ready' : 'unavailable');
  const fields = value?.coverage && typeof value.coverage === 'object' ? Object.entries(value.coverage) : [];
  const quality = status === 'stale' ? 'Expired' : value?.confidence ? human(value.confidence) + ' coverage' : human(status);
  return <LiquidGlass as="details" level={1} className="source-badge">
    <summary><Database size={15} aria-hidden="true" /> {name || value?.source || t('Data confidence')}
      <span className={'pill ' + (status === 'ready' && (!value?.confidence || value.confidence === 'complete') ? 'green' : 'neutral')}>{t(quality)}</span>
      {value?.analog_confidence && <span className={'pill ' + (value.analog_confidence === 'complete' ? 'green' : 'neutral')}>
        KNN · {t(human(value.analog_confidence))}
      </span>}</summary>
    <div className="detail-body">
      {value?.date_start && <p>{dateLabel(value.date_start)} – {dateLabel(value.date_end)}</p>}
      {value?.fetched_at && <p>Retrieved {dateLabel(value.fetched_at)}</p>}
      {value?.reason && <p>{human(value.reason)}</p>}
      {value?.diagnostics?.map((d,i) => <p key={i}>{d.start} · {d.parameter} · {human(d.problem)} {d.unit}</p>)}
      {value?.missing_by_year && <details><summary>{t('Missing days by year')}</summary>
        {Object.entries(value.missing_by_year).map(([year, counts]) =>
          <p key={year}>{year} · {Object.entries(counts).filter(([,n]) => n>0).map(([key,n]) => key+' '+n).join(', ') || t('No missing days')}</p>)}
      </details>}
      {value?.access && <p>{value.access}</p>}
      {fields.length > 0 && <dl className="facts">{fields.map(([key, fraction]) => <div key={key}>
        <dt>{key}</dt><dd>{fmt(fraction * 100)}%</dd></div>)}</dl>}
      {typeof value?.coverage === 'number' && <p>{fmt(value.coverage * 100)}% field/property coverage</p>}
      {status === 'unavailable' && <p>{t('Unavailable')}</p>}
    </div>
  </LiquidGlass>;
}
export function Table({ headers, rows, label }) {
  return <div className="table-scroll" tabIndex={0} role="region" aria-label={label ?? headers.join(', ')}>
    <table><thead><tr>{headers.map((item, index) => <th key={index} scope="col">{item}</th>)}</tr></thead>
      <tbody>{rows.map((row, index) => <tr key={index}>{row.map((item, cell) => <td key={cell}>{item}</td>)}</tr>)}</tbody>
    </table>
  </div>;
}
export function Status({ job }) {
  const t = useText();
  if (!job) return null;
  return <p role="status" className="job-status">{t(human(job.status))}
    {!terminal.has(job.status) && job.worker_online === false && ' · Worker heartbeat delayed. Your job is saved.'}
    {job.sources?.map(s => job.results?.[s] && <span key={s}> · {human(s)} {human(job.results[s].code || job.results[s].status)}</span>)}
    {job.results?.code ? ' · ' + human(job.results.code) : ''}</p>;
}
