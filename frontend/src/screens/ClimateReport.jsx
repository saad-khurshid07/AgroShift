import LiquidGlass from '../LiquidGlass.jsx';
import { useState } from 'react';
import { Download } from 'lucide-react';
import { Expert, Source, useText } from '../shared.jsx';
import './ledger.css';

const metrics = { heat_days: 'Heat days above 35°C', severe_heat_days: 'Heat days above 40°C',
  frost_days: 'Frost days at or below 0°C', dry_spell_probability: 'Dry spell present (1 = yes, 0 = no)' };

export default function ClimateReport({ run }) {
  const t = useText();
  const [metric, choose] = useState('heat_days');
  const { historical_months: data, trace, provenance } = run.results;
  if (!data?.length || !trace?.knn) return null;
  const months = Array.from({length:12}, (_, i) => i + 1);
  const years = [...new Set(data.map(r => r.year))].sort();
  const rows = new Map(data.map(row => [row.year * 100 + row.month, row]));
  const dry = metric === 'dry_spell_probability';
  return <LiquidGlass as="section" level={2} className="panel climate-grid">
    <div className="section-head"><h2>{t('Climate-risk heatmap')}</h2>
      <a className="button" href={'/api/v1/rotation-runs/' + run.id + '/report.pdf'} download>
        <Download size={16}/>{t('Rotation PDF (English)')}</a></div>
    <label>{t('Historical measure')}<select value={metric} onChange={e => choose(e.target.value)}>
      {Object.entries(metrics).map(([key, label]) => <option key={key} value={key}>{t(label)}</option>)}</select></label>
    <p>{t(dry ? 'A dry spell touches this month for at least one day of a run of 10 or more days below 1 mm of daily rain.' :
      'Darker cells show more observed days. Counts may be low where days are missing.')}</p>
    <small>{t('Historical only. A dash means insufficient data. Monthly coverage must reach 90%.')}</small>
    <div className="risk-scroll" tabIndex={0} role="region" aria-label={t('Climate-risk heatmap')}>
      <table><caption>{t(metrics[metric])} · NASA POWER</caption>
        <thead><tr><th scope="col">{t('Year')}</th>{months.map(m => <th scope="col" key={m}>{m}</th>)}
          <th scope="col">K-Means</th><th scope="col">{t('KNN distance')}</th></tr></thead>
        <tbody>{years.map(year => {
          const group = trace.kmeans?.groups?.find(g => g.years.includes(year));
          const neighbor = trace.knn.neighbors?.find(n => n.season_start_year === year);
          return <tr key={year}><th scope="row">{year}</th>{months.map(m => {
            const value = rows.get(year * 100 + m)?.[metric];
            const level = value == null ? 'missing' : value === 0 ? 0 : dry || value >= 16 ? 3 : value >= 6 ? 2 : 1;
            return <td className={'risk-' + level} key={m}>{value ?? '—'}</td>;
          })}<td>{t(group?.label || '—')}</td><td>{neighbor?.distance.toFixed(2) ?? '—'}</td></tr>;
        })}</tbody>
      </table>
    </div>
    <p>{t('K-Means labels describe whole years. KNN distances appear only for matched season start years.')}</p>
    <Source value={provenance} name="NASA POWER"/><Expert/>
  </LiquidGlass>;
}
