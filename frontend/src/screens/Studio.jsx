import LiquidGlass from '../LiquidGlass.jsx';
import {useEdgeMotion} from '../edgeMotion.js';
import { useState } from 'react';
import { Heart, Plus, Trash2 } from 'lucide-react';
import { api } from '../api.js';
import { Timeline } from '../Insights.jsx';
import { EmptyField, Expert, fmt, Header, human, Loading, Notice, Table,
  useResource, useText, useWork, variantName } from '../shared.jsx';

export default function Studio() {
  const t = useText();
  const rail = useEdgeMotion();
  const { field, toast } = useWork();
  const saved = useResource(field ? '/fields/' + field.id + '/saved-plans' : null);
  const templates = useResource('/plan-templates');
  const [kind, setKind] = useState('all');
  const [favoriteOnly, setFavoriteOnly] = useState(false);
  const [picked, setPicked] = useState([]);
  const [templateGoal, setTemplateGoal] = useState('all');
  const [pending, setPending] = useState('');
  const [error, setError] = useState('');
  const entries = saved.data?.items || [];
  const comparison = picked.map((id) => entries.find((item) => item.id === id)).filter(Boolean);
  const filtered = entries.filter((item) => (kind === 'all' || item.kind === kind) && (!favoriteOnly || item.favorite));
  const options = (templates.data?.items || []).filter((item) => templateGoal === 'all' ||
    (templateGoal === 'water' && item.key === 'water_saver') || (templateGoal === 'soil' && item.key === 'soil_builder'));
  async function update(row, remove = false) {
    setError(''); setPending(row.id);
    try {
      await api('/saved-plans/' + row.id, remove ? { method: 'DELETE' } : { method: 'PATCH', body: { favorite: !row.favorite } });
      if (remove) setPicked((ids) => ids.filter((id) => id !== row.id));
      saved.reload(); toast(t('Saved'));
    } catch (err) { setError(err.message); } finally { setPending(''); }
  }
  return <div className="stack">
    <Header title={t('Plan Studio')} subtitle={field?.name}
      action={<a className="button" href="#planner?builder=1"><Plus size={18} aria-hidden="true" />{t('Build a plan')}</a>} />
    <Notice tone="error">{error || saved.error || templates.error}</Notice>
    {saved.loading && <Loading />}
    {!field ? <EmptyField /> : <LiquidGlass as="section" level={2} className="panel stack">
      <div className="section-head"><h2>{t('Saved plans')}</h2><label className="check"><input type="checkbox" checked={favoriteOnly}
        onChange={(event) => setFavoriteOnly(event.target.checked)} />{t('Favorites')}</label></div>
      <label>{t("Goal")}<select value={kind} onChange={(event) => setKind(event.target.value)}>
        <option value="all">{t("All goals")}</option>{Object.entries(variantName).map(([id, name]) => <option key={id} value={id}>{t(name)}</option>)}</select></label>
      {!filtered.length && <p className="muted">{t('Save a comparison in the planner to see it here.')}</p>}
      <div className="saved-grid">{filtered.map((item) => <LiquidGlass as="article" level={1} className="saved-option stack" key={item.id}>
        <div className="section-head"><h3>{t(variantName[item.kind])}</h3><b>{fmt(item.option?.score)}</b></div>
        <ol className="year-strip">{item.option?.crops.map((crop,i)=><LiquidGlass as="li" level={1} key={i}><small>{t("Year")} {1+Math.floor(i/2)}</small>{t(human(crop))}</LiquidGlass>)}</ol>
        <div className="inline wrap">
          <button className="icon-button" aria-label={item.favorite ? 'Remove favorite' : 'Add favorite'}
            aria-pressed={item.favorite} aria-busy={pending === item.id} disabled={pending === item.id} onClick={() => update(item)}><Heart size={18} /></button>
          <button className="icon-button" aria-label={t('Remove')} aria-busy={pending === item.id} disabled={pending === item.id} onClick={() => update(item, true)}><Trash2 size={17} /></button>
          <a className="text-link" href={'#planner?run=' + item.run_id}>{t('Rotation planner')}</a>
          {item.archive_reason ? <strong>{t('Archived comparison')}</strong> :
            <a className="text-link" href={'#whatif?run=' + item.run_id}>Stress test</a>}
        </div>
        <label className="check"><input type="checkbox" checked={picked.includes(item.id)} aria-disabled={!!item.archive_reason}
          disabled={!!item.archive_reason || (!picked.includes(item.id) && picked.length === 2)}
          onChange={(event) => setPicked((ids) => event.target.checked ? [...ids, item.id] : ids.filter((id) => id !== item.id))} />
          {t('Compare')}</label>
      </LiquidGlass>)}</div>
      {comparison.length === 2 && <LiquidGlass as="div" level={1} className="stack compare-tray">
        <h3>{t('Compare')}</h3><Table headers={['Plan', 'Score', 'Four-year demand', 'Water fit', 'Soil health']}
          rows={comparison.map((item) => [t(variantName[item.kind]), fmt(item.option?.score),
            fmt(item.option?.cycle_water_demand_mm, 0) + ' mm', fmt(item.option?.subscores?.water), fmt(item.option?.subscores?.soil)])} />
        {comparison.map((item) => <Timeline key={item.id} option={item.option} />)}
      </LiquidGlass>}
    </LiquidGlass>}
    <LiquidGlass as="section" level={2} className="panel stack">
      <div className="section-head"><h2>{t("Reference templates")}</h2><label>{t("Goal")}<select value={templateGoal} onChange={(event) => setTemplateGoal(event.target.value)}>
        <option value="all">{t("All goals")}</option><option value="water">{t('Water-saving')}</option><option value="soil">{t('Soil-building')}</option>
      </select></label></div>
      <p className="muted">{t('Templates have not been evaluated for this field.')}</p>
      <div {...rail.strip} style={rail.style} tabIndex={0} role="group" aria-label={t("Reference templates")} className="template-grid edge-slide">{options.map((item) => <LiquidGlass as="article" level={1} key={item.key}>
        <strong>{item.steps.map((step) => t(human(step.crop_slug))).join(document.dir==='rtl'?' ← ':' → ')}</strong>
        <span>{item.cycle_years} {item.cycle_years === 1 ? 'year' : 'years'}</span>
        {item.steps.length > 1 ? <a href={'#planner?template=' + encodeURIComponent(item.key)} className="text-link">{t("Use template")}</a>
          : <a href={'#guide?crop=' + item.steps[0].crop_slug} className="text-link">{t('Crop guide')}</a>}
      </LiquidGlass>)}</div>
    </LiquidGlass><Expert />
  </div>;
}
