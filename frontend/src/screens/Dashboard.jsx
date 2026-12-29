import LiquidGlass from '../LiquidGlass.jsx';
import {useContext} from 'react';
import {Language} from '../shared.jsx';
import {Count} from '../Feedback.jsx';
import { CalendarDays, CloudSun, Droplets, MapPin, Sprout } from 'lucide-react';
import { useEffect, useState } from 'react';
import { api } from '../api.js';
import { useEdgeMotion } from '../edgeMotion.js';
import { dateLabel, EmptyField, Expert, fmt, Header, Loading, Notice, Source, Status, terminal,
  usePolling, useResource, useText, useWork } from '../shared.jsx';

const calendar = language => Array.from({ length: 12 }, (_, index) => new Intl.DateTimeFormat(language, { month: 'short' })
  .format(new Date(2024, index, 1)));

export default function Dashboard() {
  const t = useText();
  const edge = useEdgeMotion();
  const {locale}=useContext(Language);
  const months=calendar(locale);
  const rail=useEdgeMotion();
  const [chosenMonth,pickMonth]=useState(null);
  const { field, farm } = useWork();
  const dashboard = useResource(field ? '/fields/' + field.id + '/dashboard' : null);
  const sources = useResource(field ? '/fields/' + field.id + '/data' : null);
  const alerts = useResource(field ? '/fields/' + field.id + '/alerts' : null);
  const [queued, setQueued] = useState(null);
  const [completed, setCompleted] = useState(null);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState('');
  const resumed = sources.data?.active_jobs?.[0];
  const activeJob = queued || resumed;
  const job = usePolling(activeJob && '/jobs/' + activeJob.id);
  const jobStatus = job.data?.status;
  useEffect(() => {
    if (terminal.has(jobStatus) || job.data?.results?.nasa_power?.status === 'ready') {
      dashboard.reload(); sources.reload(); alerts.reload();
      if (terminal.has(jobStatus)) { setCompleted(job.data); setQueued(null); }
    }
  }, [jobStatus, job.data?.id, job.data?.results?.nasa_power?.status]);
  const refresh = async (weatherOnly) => {
    setError(''); setPending(true);
    try {
      const data = await api('/fields/' + field.id + '/data-jobs', { method: 'POST',
        body: { sources: weatherOnly ? ['open_meteo'] : ['nasa_power', 'soilgrids'] } });
      setQueued(data);
    } catch (err) { setError(err.message); } finally { setPending(false); }
  };
  if (!field) return <><Header title={t('Dashboard')} /><EmptyField /></>;
  const payload = dashboard.data;
  const weather = payload?.forecast;
  const current = weather?.current;
  const day = payload?.local_date;
  const activeMonth = day ? Number(day.slice(5, 7)) : null;
  const shownMonth=chosenMonth||activeMonth;
  const running = pending || Boolean(activeJob && !terminal.has(jobStatus) && !job.error);
  return <div className="stack">
    <section className="dashboard-hero">
      <div><div className="hero-place"><MapPin size={17} aria-hidden="true" /> <bdi>{farm?.name}</bdi> {payload?.season && <> · {t(payload.season==='rabi'?'Rabi':'Kharif')}</>}</div>
        <h1>{field.name}</h1><p>{day ? dateLabel(day) : t('Dashboard')}</p>
        {sources.data && sources.data.nasa_power?.status!=='ready' ? <button className="sand-button" disabled={running} onClick={()=>refresh(false)}>{t('Refresh data')}</button> : <a className="button sand-button" href={payload?.latest_rotation_run ? '#planner?run=' + payload.latest_rotation_run : '#planner'}>
          <Sprout size={18} aria-hidden="true" />{t('Rotation planner')}</a>}</div>
      <LiquidGlass className="hero-weather">
        <CloudSun size={40} strokeWidth={1.2} aria-hidden="true" />
        <strong><Count value={current?.temperature_c}/>{current?.temperature_c != null ? '°C' : ''}</strong>
        <span>{weather?.status === 'stale' ? t('Last cached weather') : t('Weather')}</span>
      <small>Open-Meteo</small></LiquidGlass>
    </section>
    {dashboard.loading && <Loading />}
    <Notice tone="error">{error || dashboard.error || sources.error || alerts.error || job.error}</Notice>
    <Status job={job.data || activeJob || completed} />
    {job.error && <Notice tone="error">{job.error}</Notice>}
    <div className="dash-grid">
      <LiquidGlass as="section" level={2} className="panel stack">
        <div className="section-head"><h2>{t('Seven-day forecast')}</h2>
          <button className="quiet compact" onClick={() => refresh(true)} disabled={running} aria-busy={running}>{t('Refresh forecast')}</button></div>
        {!!weather?.days.length ? <div {...edge.strip} className="forecast-strip edge-slide" style={edge.style} tabIndex={0} aria-label={t('Seven-day forecast')}>
          {weather.days.map((row) => <LiquidGlass as="article" level={1} key={row.date}>
            <b>{new Intl.DateTimeFormat(locale, { weekday: 'short' }).format(new Date(row.date + 'T12:00:00'))}</b>
            <span className="forecast-temps">{fmt(row.max_c, 0)}° <small>{fmt(row.min_c, 0)}°</small></span>
            <span><Droplets size={14} aria-hidden="true" /> <Count value={row.rain_probability_pct} digits={0}/>{row.rain_probability_pct == null ? '' : '%'}</span>
          </LiquidGlass>)}
        </div> : <p className="muted">{t('Refresh to retrieve the forecast for this field.')}</p>}
        <Source value={weather} name="Open-Meteo" />
      </LiquidGlass>
      <LiquidGlass as="section" level={2} className="panel stack">
        <div className="section-head"><h2>{t('Climate and soil')}</h2>
          <button className="quiet compact" onClick={() => refresh(false)} disabled={running} aria-busy={running}>{t('Refresh data')}</button></div>
        <Source value={sources.data?.nasa_power} name="NASA POWER" />
        <Source value={sources.data?.soilgrids} name="ISRIC SoilGrids" />
        <a className="text-link" href="#alerts">{t('Forecast alerts')}{alerts.data?.items.length ? ' · ' + alerts.data.items.filter((row) => !row.acknowledged).length : ''}</a>
      </LiquidGlass>
    </div>
    <LiquidGlass as="section" level={2} className="panel stack">
      <div className="section-head"><h2><CalendarDays size={20} aria-hidden="true" /> {t('Rabi and Kharif')}</h2>
        {payload?.season && <span className="pill green">{t(payload.season === 'rabi' ? 'Rabi' : 'Kharif')}</span>}</div>
      <div {...rail.strip} style={rail.style} className="calendar-months edge-slide" tabIndex={0} role="group" aria-label={t("Season timeline")}>{months.map((month, index) => <button type="button" key={month} aria-pressed={shownMonth===index+1} onClick={()=>pickMonth(index+1)}
        className={(index >= 4 && index <= 9 ? 'kharif' : 'rabi') + (index + 1 === shownMonth ? ' active' : '')}
        aria-current={index + 1 === activeMonth ? 'date' : undefined}>{month}</button>)}</div>
      {shownMonth && sources.data?.nasa_power?.status==='ready' && sources.data.nasa_power.monthly_profile?.[shownMonth] &&
        <LiquidGlass as="p" level={1} className="month-data"><strong>{months[shownMonth-1]}</strong> · NASA POWER · {t('Monthly reference only')} · {t('Rain')} {fmt(sources.data.nasa_power.monthly_profile[shownMonth].rain_mm)} mm
          {' · '}ET₀ {fmt(sources.data.nasa_power.monthly_profile[shownMonth].et0_mm)} mm · {sources.data.nasa_power.confidence}</LiquidGlass>}
      <p className="muted">{t('Rabi')} · {months[10]}–{months[3]} <span aria-hidden="true">/</span> {t('Kharif')} · {months[4]}–{months[9]}</p>
    </LiquidGlass>
    <Expert />
  </div>;
}
