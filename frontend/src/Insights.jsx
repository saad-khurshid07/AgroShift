import {Count,DetailLabel} from './Feedback.jsx';
import {useCounter} from './motion.ts';
import LiquidGlass from './LiquidGlass.jsx';
import { lazy, Suspense, useState } from 'react';
import { Droplets, Sprout, BookOpen, Check, ChevronDown, CircleHelp, FlaskConical, Layers3, Route } from 'lucide-react';
import { Expert, fmt, human, Source, Table, useResource, useText, variantName } from './shared.jsx';

export {default as Comparison} from './Comparison.jsx';
const ConvergencePlot = lazy(() => import('./ConvergencePlot.jsx'));

export const TREE_VERSION = 'android-alert-rules-v1';
export const monthLabel = (value) => value > 0 ? new Intl.DateTimeFormat(['skr','bal'].includes(document.documentElement.lang)?'ur':document.documentElement.lang, { month: 'short' })
  .format(new Date(2024, value - 1, 1)) : '—';

export function MotionScore({ value }) {
  const {ref,current:number}=useCounter(value);
  return <span ref={ref} className="score-ring" role="img" style={{ '--score': (number ?? 0) + '%' }} aria-label={value == null ? 'Score unavailable' : 'Score ' + fmt(value)}>
    <b aria-hidden="true">{fmt(value == null ? null : number)}</b><small aria-hidden="true">/ 100</small>
  </span>;
}

export function Timeline({ option }) {
  const t = useText();
  if (!option?.steps?.length) return null;
  return <ol className="crop-timeline" aria-label={t('Season timeline')}>
    {option.steps.map((step, index) => <LiquidGlass as="li" level={1} key={index} className={step.season}>
      <span>{t("Year")} {Math.floor(index / 2) + 1} · {t(human(step.season))}</span>
      <b>{t(human(step.crop))}</b><small>{monthLabel(step.sow_month)}–{monthLabel(step.harvest_month)}</small>
    </LiquidGlass>)}
  </ol>;
}

export function DecisionPath({ row }) {
  const t = useText();
  return <LiquidGlass as="details" level={1} className="trace-detail"><summary>{t('Why was I warned?')}</summary>
    <ol className="path-list">{(row.path || []).map((step, index) => <li key={step.node}>
      <b>{step.label || human(step.field)}</b>
      <span>{row.reasons?.[index] || [fmt(step.observed), step.operator, fmt(step.threshold),
        step.matched ? '· true' : '· false'].join(' ')}</span>
    </li>)}</ol>
    {row.action && <p>{row.action}</p>}
  </LiquidGlass>;
}

function TreeNode({ id, nodes, depth = 0 }) {
  const node = nodes.get(id);
  if (!node) return null;
  if (node.severity) return <span className={'pill ' + (node.severity === 'none' ? 'neutral' : 'amber')}>{human(node.severity)}</span>;
  return <details className="tree-node" open={depth === 0 || undefined}>
    <summary>{node.predicate.label || human(node.predicate.field)} {node.predicate.operator} {fmt(node.predicate.threshold)}</summary>
    <div className="tree-branches">
      <div><small>Yes</small><TreeNode id={node.if_true} nodes={nodes} depth={depth + 1} /></div>
      <div><small>No</small><TreeNode id={node.if_false} nodes={nodes} depth={depth + 1} /></div>
    </div>
  </details>;
}
export function TreeExplorer({ mode = 'forecast' }) {
  const trees = useResource('/alert-trees/' + TREE_VERSION);
  const [hazard, setHazard] = useState(mode === 'forecast' ? 'frost' : 'drought');
  const relevant = (trees.data?.trees || []).filter((tree) => tree.mode === mode);
  const selected = relevant.find((tree) => tree.hazard === hazard) || relevant[0];
  return <LiquidGlass as="details" level={1} className="trace-detail"><summary>Decision tree structure</summary>
    {trees.error && <p role="alert">{trees.error}</p>}
    {selected && <div className="stack detail-body">
      <label>Hazard<select value={selected.hazard} onChange={(event) => setHazard(event.target.value)}>
        {relevant.map((tree) => <option key={tree.hazard} value={tree.hazard}>{human(tree.hazard)}</option>)}</select></label>
      <p className="muted">{selected.rule_cases_verified} rule cases verified. The tree explains the rules.</p>
      <TreeNode key={selected.hazard} id={0} nodes={new Map(selected.nodes.map((node) => [node.id, node]))} />
    </div>}
  </LiquidGlass>;
}

function RiskList({ option }) {
  const t = useText();
  const [limit, setLimit] = useState(6);
  const risks = option?.historical_risks;
  return <div className="stack">
    {risks?.missing_inputs?.length > 0 && <p>Missing evidence · {risks.missing_inputs.map(human).join(', ')}</p>}
    {(risks?.items || []).slice(0, limit).map((row, index) => <LiquidGlass as="article" level={1} className="risk-card" key={index}>
      <div className="section-head"><strong>{human(row.hazard)} · {human(row.crop)}</strong><span className="pill amber">{human(row.severity)}</span></div>
      <p>{row.period === 'scenario' ? 'Scenario risk' : t('Historical risk')} · {monthLabel(row.month)} · {human(row.stage)}</p>
      <DecisionPath row={row} />
    </LiquidGlass>)}
    {!!risks && !risks.items.length && <p>No supported historical warnings exceeded the rules for this option.</p>}
    {risks?.items?.length > limit && <button className="quiet" onClick={() => setLimit(limit + 12)}>Show more risks</button>}
  </div>;
}

export function RotationCard({ option, save, selected, onSelect }) {
  const t = useText();
  const ready = option?.crops?.length > 0;
  const Icon = {current: Route, water_saver: Droplets, soil_builder: Sprout}[option.kind] || Route;
  const warning = !!option.constraint_violations?.length;
  return <LiquidGlass as="article" edge={selected ? 'active' : warning ? 'alert' : 'subtle'}
    className={'rotation-card ledger-row ' + (selected ? 'selected-card' : '')}>
    <div className="plan-name"><Icon aria-hidden="true"/><div>
      <h3>{t(variantName[option.kind])}</h3>
      {!selected && <DetailLabel kind={option.kind}/>}
      {warning ? <details><summary>{t('Constraints exceeded')}</summary><ul>
        {option.constraint_violations.map((v,i) => <li key={i}>{t('Season')} {v.slot || '—'} · {v.codes.map(c=>t(human(c))).join(' · ')}</li>)}
      </ul></details> : option.fit && <small>{t('Fit')} · {t(human(option.fit))}</small>}
    </div></div>
    {ready ? <>
      <div><small>{t('Original search score')}</small><div className="metric" dir="ltr"><Count value={option.score} digits={2}/> <small>/ 100</small></div>
        {option.score != null && <div className="gauge"><div style={{width: Math.min(100,Math.max(0,option.score))+'%'}} /></div>}</div>
      <div><small>{t('Water demand')}</small>
        <div className="metric"><Count value={option.cycle_water_demand_mm} digits={0}/> <small>{t('mm')}</small></div>
        {option.delta_from_current_water_mm != null && <small className="difference"><bdi dir="ltr">{fmt(option.delta_from_current_water_mm,0)}</bdi> {t('mm vs current')}</small>}
      </div>
      <div className="card-actions">
        {onSelect && <button className="compact" aria-pressed={selected} onClick={onSelect}>
          {selected && <Check size={15} />}{t('How this works')}</button>}
        {save && <button className="quiet compact" onClick={save}>{t('Save plan')}</button>}
      </div>
      {!!option.missing_evidence?.length && <p>{t('Missing evidence')} · {option.missing_evidence.map(c=>t(human(c))).join(', ')}</p>}
    </> : <p>{t(human(option.reason || 'Unavailable'))}</p>}
  </LiquidGlass>;
}

function Fold({ title, icon: Icon = BookOpen, children, defer = true }) {
  const [open, setOpen] = useState(false);
  return <LiquidGlass as="details" level={1} className="algorithm" onToggle={(event) => { if (event.currentTarget.open) setOpen(true); }}><summary><Icon size={19} aria-hidden="true" />{title}<ChevronDown size={18} aria-hidden="true" /></summary>
    {(!defer || open) && <div className="stack detail-body">{children}</div>}</LiquidGlass>;
}
function Curve({ curve }) {
  return <>
    <Suspense fallback={<p role="status">Loading chart…</p>}><ConvergencePlot curve={curve} /></Suspense>
    <LiquidGlass as="details" level={1} className="trace-detail"><summary>Convergence data</summary><Table headers={['Generation', 'Best', 'Mean', 'Distinct']}
      rows={curve.map((row) => [row.generation, fmt(row.best, 2), fmt(row.mean, 2), row.distinct])} /></LiquidGlass>
  </>;
}

export function Explanation({ result, selected }) {
  const t = useText();
  const option = result.variants.find((row) => row.kind === selected) || result.variants[0];
  const { knn, kmeans, bfs, heap, genetic } = result.trace;
  const objective = option.kind === 'soil_builder' ? 'soil_builder' : 'water_saver';
  const ranking = heap?.[objective];
  const ga = genetic?.[objective];
  return <LiquidGlass as="section" level={2} className="panel stack explanation" aria-label={t('How this works')}>
    <div className="section-head"><h2>{t('How this works')}</h2><span className="pill green"><DetailLabel kind={option.kind}/>{t(variantName[option.kind])}</span></div>
    <Source value={{ ...result.provenance, status: 'ready' }} name={t('Data confidence')} />
    <Timeline option={option} />
    {option.subscores && <Table headers={['Score component', 'Subscore', 'Weight', 'Contribution']}
      rows={Object.entries(option.subscores).map(([key, value]) => [human(key), fmt(value), fmt(option.weights[key]),
        fmt(option.contributions[key])])} label="Rotation score components" />}
    {option.equipment_penalty > 0 && <p>Equipment penalty · {fmt(option.equipment_penalty)} points</p>}
    <Fold title="K-nearest neighbors" icon={Layers3}>
      <p>{knn?.explanation}</p>
      {knn?.neighbors?.length ? <>
        <p>{t('KNN · observed through')} <bdi>{knn.observed_through}</bdi> · {t('KNN · requested through')} <bdi>{knn.requested_through}</bdi></p>
        <p>{knn.requested_days > 0 && <>{t('Usable days')} <bdi>{knn.usable_days}/{knn.requested_days}</bdi> · </>}
          {t('Shared days through observation date')} <bdi>{fmt(knn.common_day_coverage * 100)}%</bdi></p>
        <Table headers={['Season start', 'Distance', 'Rain (mm)', 'ET₀ (mm)', 'Heat days', 'Frost days']}
          rows={knn.neighbors.map((row) => [row.season_start_year, fmt(row.distance, 3), fmt(row.features.rain_mm),
            fmt(row.features.et0_mm), row.observations.heat_days_over_35_c,
            row.observations.frost_days_at_or_below_zero_c])} />
        <LiquidGlass as="details" level={1} className="trace-detail"><summary>Climate features and scaler</summary><Table
          headers={['Feature', 'This season', 'Historical mean', 'Scale']}
          rows={knn.features.map((key, index) => [human(key), fmt(knn.query.features[key], 2),
            fmt(knn.scaler.means[index], 2), fmt(knn.scaler.scales[index], 2)])} /></LiquidGlass>
      </> : <p>{human(knn?.reason || 'Unavailable')}</p>}
      {knn?.observation_warning && <p>{human(knn.observation_warning)}</p>}
    </Fold>
    <Fold title="K-Means climate patterns" icon={Layers3}>
      <p>{kmeans?.explanation}</p>
      {kmeans?.groups?.length ? <div className="cluster-list">{kmeans.groups.map((group, index) => <div key={index}>
        <b>{human(group.label || 'Ambiguous')}</b><strong>{fmt(group.centroid.rain_mm, 0)} mm</strong><span>{group.years.join(', ')}</span>
      </div>)}</div> : <p>{human(kmeans?.reason || 'Unavailable')}</p>}
      {!!kmeans?.warnings?.length && <p>{kmeans.warnings.map(human).join(' · ')}</p>}
      {kmeans?.diagnostics?.length > 0 && <Table headers={['k', 'Silhouette', 'Inertia', 'Stability', 'Sizes']}
        rows={kmeans.diagnostics.map((row) => [row.k, fmt(row.silhouette, 3), fmt(row.inertia, 2),
          fmt(row.mean_stability_ari, 3), row.sizes.join(', ')])} />}
    </Fold>
    <Fold title="Decision tree and historical risks" icon={Route}>
      <p>Historical crop risks use the source thresholds and growth stage rules. Drought is a historical risk.</p>
      <RiskList key={option.kind} option={option} /><TreeExplorer mode="historical" />
    </Fold>
    <Fold title="Breadth-first search and priority queue" icon={Route}>
      <p>{bfs?.explanation}</p>
      <dl className="facts">
        <div><dt>Visited</dt><dd>{fmt(bfs?.visited, 0)}</dd></div>
        <div><dt>Valid</dt><dd>{fmt(bfs?.valid, 0)}</dd></div>
        <div><dt>Unscored</dt><dd>{fmt(bfs?.unscored_leaves, 0)}</dd></div>
      </dl>
      {bfs?.pruned_by_rule && <Table headers={['Pruned rule', 'Count']}
        rows={Object.entries(bfs.pruned_by_rule).map(([key, value]) => [human(key), fmt(value, 0)])} />}
      {ranking?.top?.length > 0 && <Table headers={['Rank', 'Sequence', 'Priority score']}
        rows={ranking.top.map((row, index) => [index + 1, row.crops.map(human).join(' → '), fmt(row.score, 2)])} />}
    </Fold>
    <Fold title="Genetic algorithm convergence" icon={FlaskConical} defer>
      <p>{ga?.explanation}</p>
      {!!ga?.curve?.length ? <><p>Seed {ga.parameters.seed} · {ga.effective_population} candidates · gap to exhaustive best {fmt(ga.gap_to_exhaustive, 3)}</p>
        <Curve curve={ga.curve} /><dl className="facts">
          <div><dt>Crossover</dt><dd>{fmt(ga.parameters.crossover_probability * 100, 0)}%</dd></div>
          <div><dt>Mutation</dt><dd>{fmt(ga.parameters.mutation_probability * 100, 0)}%</dd></div>
          <div><dt>Elites</dt><dd>{ga.parameters.elites}</dd></div>
          <div><dt>Infeasible offspring</dt><dd>{fmt(ga.rejected_offspring, 0)}</dd></div>
        </dl></> : <p>{human(ga?.reason || 'Unavailable')}</p>}
    </Fold>
    <Expert />
  </LiquidGlass>;
}
