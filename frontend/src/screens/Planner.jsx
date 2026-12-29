import LiquidGlass from '../LiquidGlass.jsx';
import {CropBrief} from './Intelligence.jsx';
import ClimateGrid from './ClimateReport.jsx';
import { lazy, memo, Suspense, useEffect, useState } from 'react';
import { ArrowRight, Sprout } from 'lucide-react';
import { api } from '../api.js';
import { Comparison, Explanation, RotationCard } from '../Insights.jsx';
import { EmptyField, Header, fmt, human, Loading, Notice, Source, Status, terminal, usePolling,
  useResource, useText, useWork } from '../shared.jsx';

const ClimateReport = memo(ClimateGrid);
const TimelinePhotos = lazy(() => import('../CropTimeline.jsx'));
function CropTimeline({crop}) {
  return <Suspense fallback={<Loading/>}><TimelinePhotos crop={crop}/></Suspense>;
}
const SavedComparison = memo(Comparison);
const SavedExplanation = memo(Explanation);
const goals = ['water', 'soil', 'erosion', 'pest', 'income'];
const tiers = ['low', 'medium', 'high'];
const fixedSlots = (start) => Array.from({ length: 8 }, (_, index) =>
  index % 2 ? start === 'rabi' ? 'kharif' : 'rabi' : start);

export default function Planner({ query }) {
  const t = useText();
  const { field, toast } = useWork();
  const catalogs = useResource('/crops');
  const templates = useResource(query.get('template') ? '/plan-templates' : null);
  const fieldData = useResource(field ? '/fields/' + field.id + '/data' : null);
  const dashboard = useResource(field ? '/fields/' + field.id + '/dashboard' : null);
  const [start, setStart] = useState('kharif');
  const [water, setWater] = useState(Array(8).fill('medium'));
  const [cap, setCap] = useState('');
  const [previous, setPrevious] = useState('');
  const [priorities, setPriorities] = useState([]);
  const [current, setCurrent] = useState(field?.current_crops || []);
  const [previewSlot, setPreviewSlot] = useState(null);
  const [custom, setCustom] = useState(query.has('builder') || (field?.current_crops || []).length === 8);
  const [selected, setSelected] = useState('water_saver');
  const [pending, setPending] = useState(false);
  const [error, setError] = useState('');
  const [runId, setRunId] = useState(query.get('run'));
  const [fresh, setFresh] = useState(query.has('builder') || query.has('template'));
  const routeRun = query.get('run');
  useEffect(() => {
    if (routeRun) { setRunId(routeRun); setFresh(false); }
    else { setRunId(null); setFresh(query.has('builder') || query.has('template')); }
  }, [routeRun, query.get('builder'), query.get('template')]);
  useEffect(() => {
    const requested = query.get('template');
    const template = templates.data?.items.find((item) => item.key === requested);
    if (!template) return;
    const values = template.steps.map((row) => row.crop_slug);
    if (values.length === 2 || values.length === 4) {
      setCustom(values.length > 2);
      setCurrent(values.length === 2 ? values : [...values, ...values]);
      setStart('kharif');
      setFresh(true);
    }
  }, [templates.data, query.get('template')]);
  const [refreshId, setRefreshId] = useState(null);
  const [waitingForHistory, setWaitingForHistory] = useState(null);
  const activeHistory = fieldData.data?.active_jobs?.find(j => j.sources.includes('nasa_power'));
  const historyId = refreshId || activeHistory?.id;
  const history = usePolling(historyId ? '/jobs/' + historyId : null);
  useEffect(() => {
    if (terminal.has(history.data?.status) || history.data?.results?.nasa_power?.status === 'ready') {
      fieldData.reload();
      dashboard.reload();
    }
  }, [history.data?.id, history.data?.status, history.data?.results?.nasa_power?.status]);
  useEffect(() => {
    if (!waitingForHistory || waitingForHistory.job !== history.data?.id) return;
    if (history.data.results?.nasa_power?.status === 'ready' || history.data.status === 'ready') {
      setWaitingForHistory(null);
      startRun(waitingForHistory.body);
    } else if (terminal.has(history.data.status)) {
      setWaitingForHistory(null);
      setError('Climate history could not be prepared. Refresh data and try again.');
    }
  }, [waitingForHistory, history.data]);
  async function refreshHistory() {
    setError(''); setPending(true);
    try {
      const job = await api('/fields/' + field.id + '/data-jobs', { method: 'POST', body: { sources: ['nasa_power'] } });
      setRefreshId(job.id);
    } catch (err) { setError(err.message); } finally { setPending(false); }
  }
  const shownId = runId || (!fresh && dashboard.data?.latest_rotation_run);
  const run = usePolling(shownId ? '/rotation-runs/' + shownId : null);
  const response = run.data?.field_id === field?.id ? run.data : null;
  const results = response?.results?.variants ? response.results : null;
  const archived = response?.archive_reason;
  useEffect(() => {
    if (!response || archived || fresh) return;
    const i = response.inputs;
    setStart(i.start_season); setWater(i.season_water_tiers); setCap(String(i.cycle_water_cap_mm));
    setCurrent(i.current || []); setCustom(i.current?.length === 8);
    setPrevious(i.previous_crop || ''); setPriorities(i.priorities || []);
  }, [response?.id, archived, fresh]);
  const staleSelection = run.data && run.data.field_id !== field?.id;
  const slots = fixedSlots(start);
  const crops = catalogs.data?.items || [];
  const config = catalogs.data?.water_tiers?.limits_mm;

  async function submit(event) {
    event.preventDefault();
    setError(''); setPending(true);
    try {
      const view = current.slice(0, custom ? 8 : 2);
      if (view.some(Boolean) && (view.length !== (custom ? 8 : 2) || view.some((item) => !item))) {
        throw new Error('Choose a crop for each current-rotation slot, or clear the current rotation.');
      }
      const body = { current: view.filter(Boolean), season_water_tiers: water, cycle_water_cap_mm: Number(cap),
        start_season: start, priorities, ...(previous ? { previous_crop: previous } : {}) };
      if (fieldData.data?.nasa_power?.status !== 'ready') {
        const job = await api('/fields/' + field.id + '/data-jobs', {method:'POST',body:{sources:['nasa_power']}});
        setRefreshId(job.id);
        setWaitingForHistory({job:job.id,body});
      } else {
        await startRun(body);
      }
    } catch (err) {
      setError(err.message === 'historical_climate_required' ? 'Fetch the NASA POWER history on the dashboard first.' : err.message);
    } finally { setPending(false); }
  }

  async function startRun(body) {
    setPending(true);
    try {
      const data = await api('/fields/' + field.id + '/rotation-runs', {method:'POST',body});
      setRunId(data.id); setFresh(false); location.hash = '#planner?run=' + data.id;
    } catch (err) {
      setError(err.message);
    } finally { setPending(false); }
  }

  async function save(kind) {
    try {
      await api('/fields/' + field.id + '/saved-plans', { method: 'POST', body: { run_id: response.id, kind } });
      toast(t('Saved'));
    } catch (err) { setError(err.message); }
  }

  if (!field) return <><Header title={t('Rotation planner')} /><EmptyField /></>;
  return <div className="stack">
    <Header title={t('Rotation planner')} subtitle={field.name} action={<a className="button quiet" href="#studio">{t('Plan Studio')}</a>} />
    <Notice tone="error">{error || run.error || catalogs.error || templates.error}</Notice>
    {archived && <Notice>{t('Archived comparison')} · {human(archived)} · {response.inputs.location?.join(', ')}.
      <a href="#planner?builder=1">{t('New comparison')}</a></Notice>}
    {staleSelection && <Notice>This comparison belongs to a different field. Run a comparison for the selected field.</Notice>}
    {shownId && !run.data && !run.error && <Loading shape="comparison" />}
    <Status job={response} />
    {results && <>
      {!archived && <button className="quiet start" onClick={()=>document.getElementById("rotation-draft")?.focus()}>{t("Editable inputs")}</button>}
      <LiquidGlass as="section" level={2} className="ledger" aria-labelledby="comparison-title">
        <div className="ledger-top"><span><Sprout size={18} aria-hidden="true"/> {t(archived ? 'Archived comparison' : 'Saved result')} · <bdi>{response.inputs.location?.join(', ')}</bdi></span>
        {!archived && <a className="button quiet" href={'#whatif?run=' + response.id}>{t('What-If')}<ArrowRight size={16} aria-hidden="true"/></a>}</div>
        <div className="ledger-title"><h2 id="comparison-title" tabIndex={-1}><bdi>{t(field.name)}</bdi> <span> / </span>{t('Rotation results')}</h2>
        <p>{t('Four-year limit')} <strong>{fmt(response.inputs.cycle_water_cap_mm,0)} {t('mm')}</strong></p></div>
        <p className="ledger-source"><bdi>{results.provenance?.source || '—'} · {results.provenance?.date_start?.slice(0,4)}–{results.provenance?.date_end?.slice(0,4)}</bdi> · {t(human(results.provenance?.confidence || 'unknown')+' coverage')}
        {results.provenance?.soil_basis === 'unknown' && <> · {t('Soil data unavailable')}</>}</p>
      {results.trace?.knn && <p className="ledger-source">
        {t('KNN · observed through')} <bdi>{results.trace.knn.observed_through || '—'}</bdi>
        {' · '}{t('KNN · requested through')} <bdi>{results.trace.knn.requested_through || '—'}</bdi>
        {' · '}{t(human(results.provenance?.analog_confidence || 'unknown'))}
      </p>}
      <div className="rotation-grid">{results.variants.map((option) => <RotationCard key={option.kind} option={option}
        selected={selected === option.kind} onSelect={() => setSelected(option.kind)} save={archived ? undefined : () => save(option.kind)} />)}</div>
        {!archived&&<CropBrief key={response.id} run={response} crops={crops} initial={query.get('crop')}>
          {crop=><CropTimeline key={crop.slug} crop={crop}/>}
        </CropBrief>}
        <small>{t('Expert guidance')}</small></LiquidGlass>
      {!archived && !results.scenario && <SavedComparison key={response.id} run={response}/>}
      <SavedExplanation result={results} selected={selected} />
    </>}
    {!archived && <LiquidGlass as="section" level={2} id="rotation-draft" tabIndex={-1} className="panel stack draft"><small className="eyebrow">{t("Editable inputs")}</small>{results && <a className="text-link" href="#comparison-title" onClick={e=>{e.preventDefault();document.getElementById("comparison-title")?.focus()}}>{t("View saved comparison")}</a>}
      <div className="section-head"><h2>{t('Compare rotations')}</h2>
        <Source value={fieldData.data?.nasa_power} name="NASA POWER" /></div>
      <Notice tone="error">{history.error || fieldData.error}</Notice>
      {fieldData.data && fieldData.data.nasa_power?.status !== 'ready' && <>
        <Notice>{t('Refresh climate history for this location.')}</Notice>
        <Status job={history.data} />
        <button type="button" className="quiet" onClick={refreshHistory}
          disabled={pending || Boolean(historyId && !history.error && !terminal.has(history.data?.status))}>{t('Refresh data')}</button>
      </>}
      <form className="stack" onSubmit={submit}>
        <div className="form-three">
          <label>{t('Start season')}<select value={start} onChange={(event) => setStart(event.target.value)}>
            <option value="kharif">{t('Kharif')}</option><option value="rabi">{t('Rabi')}</option></select></label>
          <label>{t('Whole-cycle water cap (mm)')}<input type="number" min="1" max="100000" step="any" required
            value={cap} onChange={(event) => setCap(event.target.value)} /></label>
          <label>{t('Last crop')}<select value={previous} onChange={(event) => setPrevious(event.target.value)}>
            <option value="">Unknown or none</option>{crops.map((crop) => <option key={crop.slug} value={crop.slug}>{human(crop.slug)}</option>)}</select></label>
        </div>
        <fieldset className="slot-fieldset"><legend>Seasonal water limits</legend>
          <div className="slot-grid">{slots.map((season, index) => <LiquidGlass as="label" level={1} key={index}>Y{Math.floor(index / 2) + 1} · {t(human(season))}
            <select aria-label={'Seasonal water tier ' + (index + 1)} value={water[index]} onChange={(event) =>
              setWater((old) => old.map((tier, position) => position === index ? event.target.value : tier))}>
              {tiers.map((tier) => <option key={tier} value={tier}>{t(human(tier))}{config?.[season]?.[tier] ? ' · ' + config[season][tier] + ' mm' : ''}</option>)}
            </select></LiquidGlass>)}</div>
        </fieldset>
        <LiquidGlass as="details" level={1} className="trace-detail" open={query.has('builder') || query.has('template') || undefined}><summary>{t('Current rotation')} and priorities</summary>
          <div className="stack detail-body">
            <label className="check"><input type="checkbox" checked={custom} onChange={(event) => {
              setCustom(event.target.checked); setCurrent(Array(event.target.checked ? 8 : 2).fill(''));
            }} /> Enter all eight crops</label>
            <div className="slot-grid">
              {slots.slice(0, custom ? 8 : 2).map((season, index) => <LiquidGlass as="label" level={1} key={index}>Y{Math.floor(index / 2) + 1} · {t(human(season))}
                <select aria-label={'Current crop ' + (index + 1)} value={current[index] || ''} onChange={(event) => {
                  const crop = event.target.value;
                  setPreviewSlot(index);
                  setCurrent((before) => Array.from({ length: custom ? 8 : 2 }, (_, slot) => slot === index ? crop : before[slot] || ''));
                }}>
                  <option value="">None selected</option>{crops.map((crop) => <option key={crop.slug} value={crop.slug}>{human(crop.slug)}</option>)}
                </select>
              </LiquidGlass>)}
            </div>
            {previewSlot!=null && previewSlot<(custom?8:2) && crops.filter(c=>c.slug===current[previewSlot]).map(c=>
              <CropTimeline key={c.slug} crop={c}/>)}
            <div className="inline wrap">{goals.map((goal) => <label className="check pill neutral" key={goal}>
              <input type="checkbox" checked={priorities.includes(goal)}
                onChange={(event) => setPriorities((values) => event.target.checked ? [...values, goal] : values.filter((value) => value !== goal))} />
              {t(human(goal))}
            </label>)}</div>
          </div>
        </LiquidGlass>
        <button className="start button" aria-busy={pending || !!waitingForHistory} disabled={!fieldData.data || pending || (!!waitingForHistory && !history.error) || (response && !terminal.has(response.status))}>{t('Run comparison')}<ArrowRight size={17} aria-hidden="true" /></button>
      </form>
    </LiquidGlass>}
    {results && <ClimateReport run={response} />}
  </div>;
}
