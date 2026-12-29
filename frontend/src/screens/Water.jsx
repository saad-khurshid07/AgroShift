import LiquidGlass from '../LiquidGlass.jsx';
import { useEffect, useState } from 'react';
import { Bell, Clock, Droplets } from 'lucide-react';
import { api } from '../api.js';
import { disablePush, enabledPush, enablePush } from '../push.js';
import { dateLabel, EmptyField, Expert, fmt, Header, human, Notice, Source, Status, terminal,
  Loading, usePolling, useResource, useText, useWork } from '../shared.jsx';

const weekdays = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'];
const soils = ['unknown', 'sandy', 'loam', 'silt', 'clay'];
const answers = {
  rainfed: 'This field is rainfed.',
  need_last_watering: 'Record a watering date within the last 30 days.',
  missing_weather: 'More contiguous rain and reference ET data are needed.',
  irrigate: 'Estimated depletion reaches the soil limit. Check the field before watering.',
  wait_for_rain: 'Likely rainfall may cover part of the estimated depletion. Check the field and local forecast.',
  soon: 'Estimated depletion may reach the soil limit in the next two days.',
  not_needed: 'Estimated depletion stays below the soil limit in the near-term check.',
};
function Countdown({ turn, zone }) {
  const [now, setNow] = useState(Date.now);
  useEffect(() => { const timer = setInterval(() => setNow(Date.now()), 1000); return () => clearInterval(timer); }, []);
  const active = turn.active_until && new Date(turn.active_until).getTime() > now;
  const end = new Date(active ? turn.active_until : turn.next_start);
  const seconds = Math.max(0, Math.floor((end.getTime() - now) / 1000));
  return <LiquidGlass as="div" level={1} className="countdown"><Clock size={28} strokeWidth={1.5} aria-hidden="true" />
    <div><span>{active ? 'Turn ends in' : seconds === 0 ? 'Turn starting' : 'Next turn in'}</span>
      <strong>{Math.floor(seconds / 86400)}d {Math.floor(seconds / 3600) % 24}h {Math.floor(seconds / 60) % 60}m</strong>
      <small>{new Intl.DateTimeFormat(undefined, { dateStyle: 'medium', timeStyle: 'short', timeZone: zone }).format(end)} · {zone}</small>
    </div>
  </LiquidGlass>;
}

export default function Water() {
  const t = useText();
  const { field, user, toast } = useWork();
  const data = useResource(field ? '/fields/' + field.id + '/water' : null);
  const estimate = useResource(field ? '/fields/' + field.id + '/irrigation' : null);
  const pushConfig = useResource('/push-subscriptions');
  const [subscribed, setSubscribed] = useState(() => enabledPush(user.id));
  const [pending, setPending] = useState('');
  const [error, setError] = useState('');
  const [queued, setQueued] = useState(null);
  const job = usePolling(queued ? '/jobs/' + queued.id : null);
  const state = job.data?.status;
  useEffect(() => { if (terminal.has(state)) estimate.reload(); }, [state]);
  async function action(key, run) {
    setError(''); setPending(key);
    try { await run(); } catch (err) { setError(err.message); } finally { setPending(''); }
  }
  const id = field?.id;
  const settings = data.data;
  const result = estimate.data;
  const canal = ['canal', 'both'].includes(field?.water_access);
  const refresh = () => action('weather', async () => setQueued(await api('/fields/' + id + '/data-jobs',
    { method: 'POST', body: { sources: ['open_meteo'] } })));
  function record(event) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    action('watered', async () => {
      await api('/fields/' + id + '/watering-events', { method: 'POST', body: { watered_on: form.get('watered_on') } });
      data.reload(); estimate.reload(); toast(t('Saved'));
    });
  }
  function save(event) {
    event.preventDefault();
    const values = Object.fromEntries(new FormData(event.currentTarget));
    const patch = event.currentTarget.elements.namedItem('soil') ? { soil: values.soil } : {
      weekday: values.weekday === '' ? null : Number(values.weekday), start: values.start || null,
      duration_min: Number(values.duration_min), reminder_min: Number(values.reminder_min),
    };
    action('schedule', async () => {
      await api('/fields/' + id + '/water', { method: 'PATCH', body: patch });
      data.reload(); estimate.reload(); toast(t('Saved'));
    });
  }
  if (!field) return <><Header title={t('Water and canal')} /><EmptyField /></>;
  return <div className="stack">
    <Header title={t('Water and canal')} subtitle={field.name} action={<button className="quiet" onClick={refresh}
      aria-busy={pending === 'weather'} disabled={pending === 'weather' || Boolean(queued && !job.error && !terminal.has(state))}>{t('Refresh forecast')}</button>} />
    {(data.loading || estimate.loading) && <Loading/>}
    <Notice tone="error">{error || data.error || estimate.error || pushConfig.error || job.error}</Notice><Status job={job.data || queued} />
    <div className="dash-grid">
      <LiquidGlass as="section" level={2} className="panel stack">
        <h2><Droplets size={20} aria-hidden="true" /> {t('Irrigation estimate')}</h2>
        {result && <><p role="status">{answers[result.status] || t('Unavailable')}</p>
          <dl className="facts"><div><dt>Estimated depletion</dt><dd>{fmt(result.used_mm)} mm</dd></div>
            <div><dt>Soil limit</dt><dd>{fmt(result.limit_mm)} mm</dd></div></dl>
          <p className="muted">{result.model_note}</p>
          <Source value={{ ...result, status: result.weather_status }} name="Open-Meteo" /></>}
          {result?.historical_context && <p className="muted">
            {t('Monthly reference only')} · NASA POWER · {result.historical_context.date_start} – {result.historical_context.date_end}
            {' · '}{result.historical_context.confidence} · {t('Rain')} {fmt(result.historical_context.rain_mm)} mm
            {' · '}ET₀ {fmt(result.historical_context.et0_mm)} mm
          </p>}
          {settings && <form key={'soil-' + settings.soil} className="inline" onSubmit={save}>
          <label className="grow">{t('Soil')}<select name="soil" defaultValue={settings.soil}>
            {soils.map((value) => <option key={value} value={value}>{human(value)}</option>)}</select></label>
          <button className="quiet" aria-busy={pending === 'schedule'} disabled={pending === 'schedule'}>{t('Save preferences')}</button>
        </form>}
        {settings && field.water_access !== 'rainfed' && <form key={settings.last_watered || 'none'} className="inline wrap" onSubmit={record}>
          <label className="grow">{t('Last watering')}<input type="date" name="watered_on" max={settings.today}
            defaultValue={settings.last_watered || ''} required /></label>
          <button aria-busy={pending === 'watered'} disabled={pending === 'watered'}>{t('Record watering')}</button>
        </form>}
      </LiquidGlass>
      <LiquidGlass as="section" level={2} className="panel stack">
        <h2>{t('Canal turn')}</h2>
        {settings?.turn && <Countdown turn={settings.turn} zone={settings.timezone} />}
        {!canal && <p>Choose canal or combined water access in field setup to schedule a canal turn.</p>}
        {canal && settings && <form key={[settings.weekday, settings.start, settings.duration_min, settings.reminder_min].join(':')} className="stack" onSubmit={save}>
          <div className="form-pair"><label>{t('Weekday')}<select name="weekday" defaultValue={settings.weekday ?? ''}>
            <option value="">No turn</option>{weekdays.map((day, index) => <option key={day} value={index}>{day}</option>)}</select></label>
            <label>{t('Start time')}<input type="time" name="start" defaultValue={settings.start?.slice(0, 5) || ''} /></label></div>
          <div className="form-pair"><label>{t('Duration (min)')}<input type="number" name="duration_min" min="1" max="1440"
            defaultValue={settings.duration_min} required /></label><label>{t('Reminder before (min)')}<input type="number" name="reminder_min"
            min="0" max="1440" defaultValue={settings.reminder_min} required /></label></div>
          <button className="start" aria-busy={pending === 'schedule'} disabled={pending === 'schedule'}>{t('Save schedule')}</button>
        </form>}
        <p className="muted">Browser reminders apply to your enabled canal schedules on this device.</p>
        <button className="quiet start" aria-busy={pending === 'push'} disabled={pending === 'push' || (!subscribed && !pushConfig.data?.available)}
          onClick={() => action('push', async () => {
            if (subscribed) await disablePush(user.id);
            else await enablePush(user.id, pushConfig.data.public_key);
            setSubscribed(enabledPush(user.id)); toast(t('Saved'));
          })}><Bell size={17} aria-hidden="true" />{t(subscribed ? 'Disable reminders' : 'Enable reminders')}</button>
        {pushConfig.data && !pushConfig.data.available && <small>Web push requires deployment configuration. The countdown is available here.</small>}
      </LiquidGlass>
    </div><Expert />
  </div>;
}
