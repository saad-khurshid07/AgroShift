import LiquidGlass from '../LiquidGlass.jsx';
import {ChartFrame} from '../Feedback.jsx';
import {timing} from '../motion.ts';
import { useState } from 'react';
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { api } from '../api.js';
import { monthLabel, MotionScore, Timeline } from '../Insights.jsx';
import { EmptyField, Expert, fmt, Header, human, Loading, Notice, Source, Status, Table, terminal, usePolling,
  useResource, useText, useWork, variantName } from '../shared.jsx';

export default function WhatIf({ query }) {
  const t = useText();
  const { field } = useWork();
  const dash = useResource(field ? '/fields/' + field.id + '/dashboard' : null);
  const id = query.get('run') || dash.data?.latest_rotation_run;
  const baseline = useResource(id ? '/rotation-runs/' + id : null);
  const shown = !baseline.data?.archive_reason && baseline.data?.field_id === field?.id ? baseline.data : null;
  const [warmer, setWarmer] = useState(query.get('hot')!=='0');
  const [drier, setDrier] = useState(query.get('dry')==='1');
  const [request, setRequest] = useState(null);

  const [pending, setPending] = useState(false);
  const [error, setError] = useState('');
  const job = usePolling(request ? '/rotation-runs/' + request.id : null);
  const result = shown && job.data?.results?.rain_chart && job.data.results.scenario?.baseline_run === shown.id ? job.data.results : null;
  async function apply(event) {
    event.preventDefault(); setError(''); setPending(true);
    try {
      setRequest(await api('/rotation-runs/' + shown.id + '/what-if', {
        method: 'POST', body: { temperature_delta_c: warmer ? 2 : 0, rainfall_delta_pct: drier ? -30 : 0 },
      }));
    } catch (err) { setError(err.message); } finally { setPending(false); }
  }
  if (!field) return <><Header title={t('What-If')} /><EmptyField /></>;
  return <div className="stack">
    <Header title={t('What-If')} subtitle={field.name} />
    <Notice tone="error">{error || baseline.error || dash.error || job.error}</Notice>
    {baseline.data?.archive_reason && <Notice>{t('Archived comparison')} · {human(baseline.data.archive_reason)}</Notice>}
    {dash.loading || baseline.loading ? <Loading /> : !shown || !['ready','partial'].includes(shown.status) ? <Notice>
      Run a rotation comparison for this field first. <a href="#planner">{t('Rotation planner')}</a>
    </Notice> : <LiquidGlass as="form" level={2} className="panel stack" onSubmit={apply}>
      <h2>{t('Scenario')}</h2>
      <p>Test the same crop sequences under hotter or drier conditions.</p>
      <div className="inline wrap">
        <label className="check pill neutral"><input type="checkbox" checked={warmer} onChange={(event) => setWarmer(event.target.checked)} />+2 °C</label>
        <label className="check pill neutral"><input type="checkbox" checked={drier} onChange={(event) => setDrier(event.target.checked)} />{t("30% less rain")}</label>
      </div>
      <button className="start" aria-busy={pending} disabled={pending || Boolean(request && !job.error && !terminal.has(job.data?.status))}>{t('Apply scenario')}</button>
    </LiquidGlass>}
    <Status job={job.data || request} />
    {result && <>
      <LiquidGlass as="section" level={2} className="panel stack">
        <div className="section-head"><h2>{t("Scenario scores")}</h2><span className="pill amber">{t('Scenario')}</span></div>
        <a href={"#market?run="+shown.id+"&hot="+Number(!!result.scenario.temperature_delta_c)+"&dry="+Number(!!result.scenario.rainfall_delta_pct)}>{t("Profit estimator")}</a>
        <Source value={{ ...result.provenance, status: 'ready' }} name="NASA POWER · transformed scenario" />
        <div className="rotation-grid">{result.variants.map((option) => <LiquidGlass as="article" level={1} className="scenario-option stack" key={option.kind}>
          <h3>{t(variantName[option.kind])}</h3><MotionScore value={option.score} />
          <p>{t("Baseline")} <bdi>{fmt(option.baseline_score,2)}</bdi> · Δ <bdi>{fmt(option.delta_score,2)}</bdi></p>
          <Timeline option={option} />
        </LiquidGlass>)}</div>
      </LiquidGlass>
      <LiquidGlass as="section" level={2} className="panel stack">
        <h2>{t("Monthly rainfall")} · {t("mm")}</h2>
        <ChartFrame>{play=> <ResponsiveContainer width="100%" height="100%" minWidth={0}>
          <BarChart accessibilityLayer={false} data={result.rain_chart} margin={{ top: 12, right: 18, left: 0, bottom: 0 }}>
            <CartesianGrid vertical={false} stroke="#dbd5c6" />
            <XAxis reversed={document.documentElement.dir==="rtl"} dataKey="month" tickFormatter={monthLabel} /><YAxis orientation={document.dir==='rtl'?'right':'left'} tickFormatter={v=>fmt(v,0)} width={38} />
            <Tooltip contentStyle={{background:'var(--cream)',borderRadius:16,boxShadow:'var(--lift)'}} isAnimationActive={false} labelFormatter={monthLabel} formatter={(value) => fmt(value) + ' mm'} /><Legend />
            <Bar radius={[4,4,0,0]} name={t("Baseline")} dataKey="baseline_mm" fill="#1f3d2b" isAnimationActive={play} animationDuration={timing.chart} animationBegin={0} />
            <Bar radius={[4,4,0,0]} name={t("Scenario")} dataKey="scenario_mm" fill="#91601c" isAnimationActive={play} animationDuration={timing.chart} animationBegin={70} />
          </BarChart>
        </ResponsiveContainer>}</ChartFrame>
        <LiquidGlass as="details" level={1} className="trace-detail"><summary>Rain data table</summary><Table
          headers={['Month', 'Baseline (mm)', 'Scenario (mm)']}
          rows={result.rain_chart.map((row) => [monthLabel(row.month), fmt(row.baseline_mm), fmt(row.scenario_mm)])} /></LiquidGlass>
      </LiquidGlass>
    </>}
    <Expert />
  </div>;
}
