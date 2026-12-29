import LiquidGlass from '../LiquidGlass.jsx';
import {GuideReport} from './Intelligence.jsx';
import {GuideMap} from '../PlaceSearch.jsx';
import {Language} from "../shared.jsx";
import { useContext, useEffect, useState } from 'react';
import CropTimeline,{monthLabels} from '../CropTimeline.jsx';
import {calendarAt} from '../cropCalendar.mjs';
import { Droplets, Leaf, Thermometer } from 'lucide-react';
import { Expert, fmt, Header, human, Loading, Notice, useResource, useText, useWork, Source } from '../shared.jsx';

export default function Guide({ query }) {
  const t = useText();
  const monthNames=monthLabels(useContext(Language).locale);
  const { field } = useWork();
  const data = useResource(field ? '/fields/' + field.id + '/data' : null);
  const climate = data.data?.nasa_power;
  const config=useResource('/map-config');
  const choose=slug=>{
    setSeason('all');setPicked(slug);
    setMonth(crops.data.items.find(c=>c.slug===slug).sow_month);
  };
  const crops = useResource('/crops');
  const [season, setSeason] = useState('all');
  const [picked, setPicked] = useState(query.get('crop') || '');
  const [month, setMonth] = useState(new Date().getMonth() + 1);
  
  const fromSearch = query.get('crop');
  useEffect(() => {
    if (fromSearch) { setPicked(fromSearch); setSeason('all'); }
  }, [fromSearch]);
  const rows = (crops.data?.items || []).filter((crop) => season === 'all' || crop.season === season);
  const active = rows.find((crop) => crop.slug === picked) || rows[0];
  useEffect(()=>{if(active)setMonth(active.sow_month)},[active?.slug]);
  const stage = active?.stages.find(item=>item.key===calendarAt(active,month).key);
  const visible=!!stage;
  const exposure = climate?.status === 'ready' && climate.crop_months?.[active?.slug]?.[month];
  const profile = climate?.monthly_profile?.[month];
  const report=field&&active&&<GuideReport field={field} crop={active.slug} crops={crops.data.items} pick={choose} query={query}/>;
  const direct=query.has('run');
  return <div className="stack">
    <Header title={t('Crop guide')} subtitle={crops.data?.source} />
    <Notice tone="error">{crops.error}</Notice>
    <Notice tone="error">{config.error}</Notice>
    {direct&&report}
    <GuideMap key={field?.id} field={field} enabled={config.data?.place_search}/>
    {crops.loading && <Loading />}
    {crops.data && !crops.data.items.length && <Notice>Crop data is unavailable. Load the versioned crop fixture.</Notice>}
    {!!rows.length && <div className="guide-grid">
      <LiquidGlass as="section" level={2} className="panel stack">
        <label>{t('Season')}<select value={season} onChange={(event) => setSeason(event.target.value)}>
          <option value="all">{t("All seasons")}</option><option value="rabi">{t('Rabi')}</option>
          <option value="kharif">{t('Kharif')}</option><option value="year_round">{t("Year-round")}</option>
        </select></label>
        <div className="guide-list">{rows.map((crop) => <button key={crop.slug} className="quiet"
          aria-pressed={active?.slug === crop.slug} onClick={() => { setPicked(crop.slug); setMonth(crop.sow_month); }}>
          <Leaf size={17} aria-hidden="true" /> {t(human(crop.slug))}
        </button>)}</div>
      </LiquidGlass>
      <LiquidGlass as="section" level={2} className="panel stack">
        <div className="section-head"><h2>{t(human(active.slug))}</h2><span className="pill green">{human(active.family)}</span></div>
        <CropTimeline key={active.slug} crop={active} month={month} onMonth={setMonth}/>
        <LiquidGlass as="dl" level={1} className="facts crop-facts">
          <div><dt><Droplets size={16} aria-hidden="true" /> {t('Water demand')}</dt><dd>{fmt(active.water_need_mm, 0)} mm</dd></div>
          <div><dt>{t('Sowing')}</dt><dd>{monthNames[active.sow_month - 1]}</dd></div>
          <div><dt>{t('Harvest')}</dt><dd>{monthNames[active.harvest_month - 1]}</dd></div>
          <div><dt><Thermometer size={16} aria-hidden="true" /> {t("Tolerance")}</dt>
            <dd>{t("Heat")} {active.heat_tolerance}/5 · {t("Frost")} {active.frost_tolerance}/5</dd></div>
        </LiquidGlass>
        {field && <div className="stack">
          <h3>{t('Historical exposure')} · <bdi>{field.name}</bdi></h3>
          {exposure && profile ? <>
            <p>{t(human(exposure.stage))} · {t('Rain')} {fmt(profile.rain_mm)} mm · ET₀ {fmt(profile.et0_mm)} mm</p>
            <p>{t('Stage stress')} · {exposure.stress != null ? fmt(exposure.stress * 100) + ' / 100' :
              exposure.sensitive ? t('Unavailable') : t('No sensitive hazards recorded')}</p>
          </> : visible ? <a href="#dashboard">{t('Refresh data')}</a> : <span>—</span>}
          <Source value={climate} name="NASA POWER" />
        </div>}
        <h3>{t('Growth stages')}</h3>
        <ol className="stage-list">{active.stages.map((item) => <li key={item.key} className={stage?.key === item.key ? 'stage-active' : ''}>
          <strong>{t(human(item.key))}</strong><span>{item.hazards.map(h=>t(human(h))).join(' · ') || t('No sensitive hazards recorded')}</span>
        </li>)}</ol>
        <p className="muted">{t("Water demand is an estimate for the growing season.")}</p>
      </LiquidGlass>
    </div>}
    {!direct&&report}
    {!field&&<a href="#fields">{t('Set up new field')}</a>}
    <Expert />
  </div>;
}
