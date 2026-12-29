import LiquidGlass from '../LiquidGlass.jsx';
import { Bell, Check, CloudSun } from 'lucide-react';
import { useEffect, useState } from 'react';
import { api } from '../api.js';
import { DecisionPath, TreeExplorer } from '../Insights.jsx';
import { dateLabel, EmptyField, Expert, Header, human, Loading, Notice, Source, Status, terminal,
  usePolling, useResource, useText, useWork } from '../shared.jsx';

export default function Alerts() {
  const t = useText();
  const { field, toast } = useWork();
  const data = useResource(field ? '/fields/' + field.id + '/alerts' : null);
  const [submitted, setSubmitted] = useState(null);
  const [error, setError] = useState('');
  const [pending, setPending] = useState('');
  const job = usePolling(submitted ? '/jobs/' + submitted.id : null);
  const status = job.data?.status;
  useEffect(() => { if (terminal.has(status)) data.reload(); }, [status]);
  async function refresh() {
    setError(''); setPending('forecast');
    try {
      setSubmitted(await api('/fields/' + field.id + '/data-jobs', { method: 'POST', body: { sources: ['open_meteo'] } }));
    } catch (err) { setError(err.message); } finally { setPending(''); }
  }
  async function ack(row) {
    setPending(row.id); setError('');
    try {
      await api('/fields/' + field.id + '/alerts/' + row.id + '/ack', { method: 'POST' });
      data.reload(); toast(t('Acknowledged'));
    } catch (err) { setError(err.message); } finally { setPending(''); }
  }
  if (!field) return <><Header title={t('Alerts')} /><EmptyField /></>;
  return <div className="stack">
    <Header title={t('Forecast alerts')} subtitle={field.name} action={<button className="quiet"
      aria-busy={pending === 'forecast'} disabled={pending === 'forecast' || Boolean(submitted && !job.error && !terminal.has(status))} onClick={refresh}>
      <CloudSun size={18} aria-hidden="true" />{t('Refresh forecast')}</button>} />
    <Notice tone="error">{error || data.error || job.error}</Notice><Status job={job.data || submitted} />
    <Source value={data.data} name="Open-Meteo" />
    {data.loading && <Loading />}
    {data.data && (
      <LiquidGlass as="section" level={2} className="panel stack">
        <div className="section-head"><h2><Bell size={18} aria-hidden="true" />{t('Forecast alerts')}</h2>
          {data.data.start && <span>{dateLabel(data.data.start)} – {dateLabel(data.data.end)}</span>}</div>
        {!data.data.items.length && <p>{data.data.status === 'ready' ? t('No forecast thresholds were exceeded.') :
          data.data.status === 'partial' ? t('No alerts were found in the available forecast fields. Some inputs are missing.') :
          t('A fresh forecast is needed to evaluate alerts.')}</p>}
        {data.data.items.map((row) => <LiquidGlass as="article" level={1} key={row.id} className="risk-card stack">
          <div className="section-head"><strong>{t(human(row.hazard))} · {dateLabel(row.date)}</strong><span className="pill amber">{t(human(row.severity))}</span></div>
          {row.action && <p>{row.action}</p>}<DecisionPath row={row} />
          <button className="quiet start" aria-busy={pending === row.id} disabled={row.acknowledged || pending === row.id} onClick={() => ack(row)}>
            {row.acknowledged && <Check size={16} aria-hidden="true" />}{t(row.acknowledged ? 'Acknowledged' : 'Acknowledge')}
          </button>
        </LiquidGlass>)}
        {data.data.missing?.length > 0 && <p className="muted">Some forecast inputs are unavailable for this window.</p>}
        <LiquidGlass as="details" level={1} className="trace-detail"><summary>{t("Alert decision tree")}</summary><TreeExplorer /></LiquidGlass>
      </LiquidGlass>
    )}
    <LiquidGlass as="section" level={2} className="panel stack"><h2>{t('Historical risk')}</h2>
      <p>{t('Check past drought exposure in the rotation planner.')}</p>
      <a className="text-link" href="#planner">{t('Rotation planner')}</a>
      <a className="text-link" href="#whatif">{t('What-If')}</a>
    </LiquidGlass><Expert />
  </div>;
}
