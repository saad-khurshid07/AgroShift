"""Read-only comparison of the displayed rotation-v1 alternatives."""
from math import isfinite
from statistics import mean

from records.profit import stress
from rotation.engine import budget_for
from .catalog import crops
from .features import MIN_YEARS
from .knn import observation_quality
from .scoring import Scorer, STRESS, goal_weights
from .search import violations

KEYS = ('water', 'climate', 'soil', 'erosion', 'pest', 'income')


def water_fit(sequence, model, evidence):
    """Compare drought-adjusted supply and the tightest seasonal or cycle cap."""
    needs = [crops()[s]['water_need_mm'] for s in sequence]
    ratios = [model.budget.season_cap(i)/v for i, v in enumerate(needs) if v]
    if sum(needs):
        ratios.append(model.budget.cycle_cap_mm/sum(needs))
    fit = min([1, *ratios])
    dry = [d for s in sequence for d, _, _ in model.evidence[s]]
    evidence.update(budget_fit=fit, demand_mm=sum(needs))
    if dry and None not in dry:
        supply = 1 - mean(dry)*STRESS[model.water_access]
        evidence['supply'] = supply
        return 50*(fit + supply)


def climate_safety(sequence, seasons, trace, evidence):
    """Weight aligned neighbors and the three pattern means equally as two sources."""
    aligned = set.intersection(*(set(seasons[s]) for s in sequence))
    values = {y: mean(seasons[s][y] for s in sequence) for y in aligned}
    years = [n['season_start_year'] for n in trace.get('knn', {}).get('neighbors', [])
             if n['season_start_year'] in aligned]
    groups = {}
    for g in trace.get('kmeans', {}).get('groups', []):
        sample = [values[y] for y in g['years'] if y in aligned]
        if sample and g['label']:
            groups[g['label']] = dict(n=len(sample), stress=mean(sample))
    evidence.update(complete_years=len(aligned), neighbors=years, groups=groups)
    if len(aligned) >= MIN_YEARS and years and len(groups) == 3:
        analog = mean(values[y] for y in years)
        cluster = mean(g['stress'] for g in groups.values())
        evidence.update(analog_stress=analog, cluster_stress=cluster)
        return 100*(1 - mean([analog, cluster]))


def soil_health(subscores, evidence):
    """Preserve the sequence component until comparable SOC anchors are validated."""
    evidence.update(sequence_soil=subscores['soil'], soc=None)
    return None


def land_protection(sequence, budget, subscores, evidence):
    """Clip the union of occupied months to 48 months from first sowing."""
    start = budget.span(0, sequence[0])[0]
    occupied = {m for i, s in enumerate(sequence) for m in range(*budget.span(i, s))
                if start <= m < start+48}
    evidence.update(covered_months=len(occupied), erosion=subscores['erosion'])
    return mean([subscores['erosion'], 100*len(occupied)/48])


def pest_break(families, diversity, evidence):
    """Count intervening seasons between consecutive occurrences of each family."""
    if not all(families):
        return None
    last, gaps = {}, []
    for i, family in enumerate(families):
        if family in last:
            gaps.append(i-last[family]-1)
        last[family] = i
    evidence.update(gaps=gaps, diversity=diversity)
    return mean([diversity, 100*mean(gaps)/6 if gaps else 100])


def income(plans, results):
    """Require every feasible sequence to share one complete expected field estimate."""
    eligible = [p for p in plans if p['feasible']]
    for plan in eligible:
        amounts = [results.get(s, {}).get('cases', {}).get('expected', {}).get('field')
                   for s in plan['crops']]
        if any(v is None or not isfinite(v) for v in amounts):
            return
        plan['net_pkr'] = sum(amounts)
    if not eligible:
        return
    totals = [p['net_pkr'] for p in eligible]
    lo, hi = min(totals), max(totals)
    for plan in eligible:
        plan['scores']['income'] = 50 if lo == hi else 100*(plan['net_pkr']-lo)/(hi-lo)


def decision(plans, weights):
    """Rank only when every active dimension has support. Preserve displayed ties."""
    eligible = [p for p in plans if p['feasible']]
    total = sum(weights.values())
    missing = [k for k, w in weights.items() if w and any(p['scores'][k] is None for p in eligible)]
    out = dict(winners=[], missing=missing, comparisons=[], margin=None)
    if len(eligible) < 2 or not total or missing:
        return dict(out, reason='insufficient_plans' if len(eligible)<2 else
                    'zero_weights' if not total else 'missing_scores')
    for p in eligible:
        p['points'] = {k: p['scores'][k]*w/total for k, w in weights.items() if w}
        p['overall'] = round(sum(p['points'].values()), 2)
    ranked = sorted(eligible, key=lambda p: -p['overall'])
    first = ranked[0]
    out['winners'] = [p['kind'] for p in ranked if p['overall'] == first['overall']]
    out['margin'] = round(first['overall'] - ranked[1]['overall'], 2)
    for p in ranked[1:]:
        deltas = {k: round(v-p['points'][k], 4) for k, v in first['points'].items()}
        out['comparisons'].append(dict(against=p['kind'], differences=deltas))
    return out


def compare(inputs, result, weights=None, estimate=None):
    """Compute a versioned comparison without mutating the original search."""
    budget = budget_for(inputs)
    model = Scorer({int(k): v for k, v in result['monthly_profile'].items()},
                   inputs['water_access'], inputs['soil'], budget)
    options = result['variants']
    slugs = {s for p in options for s in p.get('crops', [])}
    seasons = stress(result.get('historical_months', []), inputs, slugs)
    defaults = goal_weights(KEYS, inputs.get('priorities', []))
    defaults['income'] = 0
    weights = weights or defaults
    plans = []
    for option in options:
        seq = option.get('crops', [])
        issues = violations(seq, budget)
        ev = {}
        scores = dict.fromkeys(KEYS)
        p = dict(kind=option['kind'], crops=seq, feasible=not issues, violations=issues,
                 scores=scores, overall=None, evidence=ev)
        plans.append(p)
        if len(seq) != 8:
            continue
        subs = model.components(seq)['subscores']
        scores.update(water=water_fit(seq, model, ev),
                      climate=climate_safety(seq, seasons, result.get('trace', {}), ev),
                      soil=soil_health(subs, ev),
                      erosion=land_protection(seq, budget, subs, ev),
                      pest=pest_break([crops()[s].get('family') for s in seq], subs['pest'], ev))
    if estimate:
        income(plans, estimate['results'])
    reasons = dict(water='missing_drought', climate='missing_aligned_history', soil='soc_reference',
                   erosion='missing_calendar', pest='missing_family',
                   income='incomplete_estimate' if estimate else 'select_estimate')
    for p in plans:
        p['missing'] = {k: 'missing_sequence' if not p['crops'] else
                        'infeasible' if k == 'income' and not p['feasible'] else reasons[k]
                        for k, v in p['scores'].items() if v is None}
    verdict = decision(plans, weights)
    source = result.get('provenance', {})
    partial_analogs = weights['climate'] and observation_quality(result.get('trace', {}).get('knn', {})) != 'complete'
    confidence = 'low' if weights['income'] or partial_analogs or (weights['erosion'] and inputs['soil']=='unknown') else (
        'moderate' if source.get('confidence') == 'complete' else 'low')
    return dict(version='comparison-1', plans=plans, weights=weights, defaults=defaults,
                decision=verdict, confidence=confidence if verdict['winners'] else 'insufficient',
                coverage=source.get('coverage', {}), soil_basis=inputs['soil'])
