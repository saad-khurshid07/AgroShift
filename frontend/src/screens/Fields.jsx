import LiquidGlass from '../LiquidGlass.jsx';
import PlaceSearch from '../PlaceSearch.jsx';
import { Crosshair, MapPin, Plus } from 'lucide-react';
import { lazy, Suspense, useCallback, useEffect, useState } from 'react';
import { api } from '../api.js';
import { Header, Loading, Notice, useResource, useText, useWork } from '../shared.jsx';

const Map = lazy(() => import('../FieldMap.jsx'));
const blank = { name: '', latitude: '', longitude: '', area_acres: '', water_access: 'rainfed' };
const access = { rainfed: 'Rainfed', canal: 'Canal', tubewell: 'Tube well', both: 'Canal and tube well' };

export default function Fields({query}) {
  const t = useText();
  const { farm, field, farms, fields, selectFarm, selectField, toast } = useWork();
  const [name, setName] = useState('');
  const [adding, setAdding] = useState(!field);
  const [form, setForm] = useState(field ? { ...field, area_acres: field.area_acres ?? '' } : blank);
  const [satellite, setSatellite] = useState(false);

  const [error, setError] = useState('');
  const [pending, setPending] = useState(false);
  const config = useResource('/map-config');
  useEffect(() => {
    if (field) { setAdding(false); setForm({ ...field, area_acres: field.area_acres ?? '' }); }
  }, [field?.id]);
  const move = useCallback(([latitude, longitude]) => setForm((value) => ({
    ...value, latitude: Number(latitude).toFixed(5), longitude: Number(longitude).toFixed(5),
  })), []);
  const change = (event) => setForm((value) => ({ ...value, [event.target.name]: event.target.value }));
  async function act(task) {
    setError(''); setPending(true);
    try { await task(); } catch (err) { setError(err.message); } finally { setPending(false); }
  }
  function createFarm(event) {
    event.preventDefault();
    act(async () => {
      const saved = await api('/farms', { method: 'POST', body: { name } });
      farms.reload(); selectFarm(saved.id); setName(''); setAdding(true); setForm(blank); toast(t('Saved'));
    });
  }
  function save(event) {
    event.preventDefault();
    act(async () => {
      const saved = await api(adding ? '/farms/' + farm.id + '/fields' : '/fields/' + field.id, {
        method: adding ? 'POST' : 'PATCH', body: { ...form, area_acres: form.area_acres || null },
      });
      fields.reload(); selectField(saved.id); setAdding(false);
      setForm({ ...saved, area_acres: saved.area_acres ?? '' }); toast(t('Saved'));
      if (adding || Number(saved.latitude) !== Number(field.latitude) || Number(saved.longitude) !== Number(field.longitude)) {
        await api('/fields/' + saved.id + '/data-jobs', { method: 'POST', body: { sources: ['nasa_power', 'open_meteo'] } });
        toast(t('Saved') + ' · ' + t('Climate refresh queued'));
      }
    });
  }
  useEffect(()=>{
    if(!query.get('lat')||!query.get('lng'))return;
    const lat=Number(query.get('lat')),lng=Number(query.get('lng'));
    if(Math.abs(lat)<=90&&Math.abs(lng)<=180){
      setAdding(true);setForm({...blank,latitude:lat.toFixed(5),longitude:lng.toFixed(5)});
    }
  },[query.toString()]);
  function locate() {
    if (!navigator.geolocation) { setError('GPS is not available in this browser.'); return; }
    navigator.geolocation.getCurrentPosition(({ coords }) => move([coords.latitude, coords.longitude]),
      () => setError('Location access failed. Use the map or enter coordinates.'), { timeout: 10000 });
  }
  return <div className="stack">
    <Header title={t('Field setup')} subtitle={farm?.name} action={farm && <button className="quiet" onClick={() => {
      setAdding(true); setForm(blank);
    }}><Plus size={18} aria-hidden="true" />{t('New field')}</button>} />
    <Notice tone="error">{error || config.error}</Notice>
    {field && !adding && (Number(form.latitude)!==Number(field.latitude)||Number(form.longitude)!==Number(field.longitude)) && <Notice>{t('Saving this pin starts a new climate history. Earlier comparisons remain archived.')}</Notice>}
    <div className="field-grid">
      <LiquidGlass as="section" level={2} className="panel stack">
        <form className="inline" onSubmit={createFarm}>
          <label className="grow">{t('Farm name')}<input value={name} maxLength={120}
            onChange={(event) => setName(event.target.value)} required /></label>
          <button aria-busy={pending} disabled={pending}><Plus size={17} aria-hidden="true" />{t('Add farm')}</button>
        </form>
        {farm && <form className="stack" onSubmit={save}>
          <h2>{t(adding ? 'New field' : 'Field')}</h2>
          <label>{t('Field name')}<input name="name" value={form.name} onChange={change} maxLength={120} required /></label>
          <div className="form-pair">
            <label>{t('Latitude')}<input id="field-latitude" name="latitude" type="number" min="-90" max="90" step=".00001" value={form.latitude} onChange={change} required /></label>
            <label>{t('Longitude')}<input name="longitude" type="number" min="-180" max="180" step=".00001" value={form.longitude} onChange={change} required /></label>
          </div>
          <div className="form-pair">
            <label>{t('Area (acres)')}<input name="area_acres" type="number" min=".01" step=".01" value={form.area_acres} onChange={change} /></label>
            <label>{t('Water access')}<select name="water_access" value={form.water_access} onChange={change}>
              {Object.entries(access).map(([key, text]) => <option key={key} value={key}>{t(text)}</option>)}
            </select></label>
          </div>
          <button aria-busy={pending} disabled={pending}><MapPin size={17} aria-hidden="true" />{t('Save field')}</button>
        </form>}
      </LiquidGlass>
      <LiquidGlass as="section" level={2} className="panel stack">
        <div className="map-lead"><h2>{t("Field location")}</h2><bdi dir="ltr">{[form.latitude,form.longitude].filter(v=>v!==""&&v!=null).join(", ")}</bdi></div><div className="inline map-tools">
          <PlaceSearch key={field?.id} enabled={config.data?.place_search} onSelect={move}/>
          <button className="quiet" onClick={locate}><Crosshair size={17} aria-hidden="true" />{t('GPS')}</button>
        </div>
        {config.data?.esri_imagery && <label className="check"><input type="checkbox" checked={satellite}
          onChange={(event) => setSatellite(event.target.checked)} />{t('Satellite imagery')}</label>}
        <Suspense fallback={<Loading />}><Map location={[form.latitude, form.longitude]} satellite={satellite} onSelect={move} /></Suspense>
      </LiquidGlass>
    </div>
  </div>;
}
