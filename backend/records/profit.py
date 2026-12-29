"""Transparent, conditional stress scenarios. No inferred prices or measured yields."""
from statistics import mean
from rotation.algorithms.catalog import crops
from rotation.algorithms.features import frame, monthly_profile, scenario, MIN_YEARS
from rotation.algorithms.scoring import Scorer
from rotation.algorithms.search import enumerate_rotations, rank
from rotation.algorithms.genetic import refine
from rotation.engine import budget_for

SUPPORTED = ('wheat','cotton','rice','maize','chickpea','sorghum','mungbean','mustard','berseem')
DISCLAIMER = "This is an estimate, not a guarantee. Actual prices, yields and costs vary. Confirm with a local expert."
CASES = ('pessimistic','expected','optimistic')


def economics(y, p, c, area):
    """Round only at the display boundary."""
    return dict(yield_kg=y, revenue=y*p, net=y*p-c, field=(y*p-c)*area,
                break_price=c/y if y else None, break_yield=c/p if p else None)


def stress(rows, inputs, slugs):
    """Use the existing monthly stage model on complete sow-to-harvest windows."""
    by_month = {}
    for row in rows:
        d = dict(row)
        if d.get('et0_mm') is None or d.get('rain_mm') is None:
            continue
        d['deficit_mm'] = max(0, d['et0_mm']-d['rain_mm'])
        by_month[row['year']*12+row['month']-1] = d
    budget = budget_for(inputs)
    out = {slug:{} for slug in slugs}
    for year in sorted({i//12 for i in by_month}):
        for slug in slugs:
            start,end = budget.span(0,slug)
            indexes = [year*12+m for m in range(start,end)]
            if any(i not in by_month for i in indexes):
                continue
            profile = {i%12+1:by_month[i] for i in indexes}
            model = Scorer(profile,inputs['water_access'],inputs['soil'],budget)
            risks = [v for _,active,v in model.evidence[slug] if active]
            if risks and None not in risks:
                out[slug][year] = mean(risks)
    return out


def bands(base, changed, trace, sensitivity):
    """Condition crop seasons on historical sowing years, never partial yields."""
    years = base.keys() & changed.keys()
    if len(years)<MIN_YEARS:
        return {'reason':'Insufficient complete crop seasons'}
    reference = mean(base[y] for y in years)
    factors = {y:max(0,1-sensitivity*(changed[y]-reference)) for y in sorted(years)}
    groups = []
    for g in trace['kmeans'].get('groups',[]):
        values = [factors[y] for y in g['years'] if y in factors]
        if values and g['label']:
            groups.append(dict(label=g['label'], n=len(values), low=min(values), high=max(values), factor=mean(values)))
    neighbors = [dict(year=n['season_start_year'],distance=n['distance'],factor=factors[n['season_start_year']])
                 for n in trace['knn'].get('neighbors',[]) if n['season_start_year'] in factors]
    if not neighbors or len(groups)!=3:
        return dict(reason='Missing aligned neighbors or climate groups',neighbors=neighbors,groups=groups)
    expected = mean(n['factor'] for n in neighbors)
    outcomes = [g['factor'] for g in groups]+[expected]
    return dict(groups=groups,neighbors=neighbors,reference=reference,seasons=len(years),
                factors=[min(outcomes),expected,max(outcomes)])


def rank_plans(inputs, profile, results, weights):
    """Re-rank only feasible, completely costed plans on a common eight-slot horizon."""
    budget = budget_for(inputs)
    feasible, search = enumerate_rotations(budget)
    model = Scorer(profile,inputs['water_access'],inputs['soil'],budget)
    eligible = {}
    for seq in feasible:
        if any('cases' not in results.get(slug,{}) for slug in seq):
            continue
        subs = model.components(seq)['subscores']
        if subs['water'] is None or subs['soil'] is None:
            continue
        totals = {k:sum(results[s]['cases'][k]['field'] for s in seq) for k in CASES}
        eligible[seq] = dict(totals=totals,water=subs['water'],soil=subs['soil'])
    total = sum(weights.values())
    normalized = {k:v/total for k,v in weights.items()}
    scores = {}
    if eligible:
        profits = [v['totals']['expected'] for v in eligible.values()]
        lo,hi = min(profits),max(profits)
        for seq,row in eligible.items():
            row['profit'] = 50 if hi==lo else 100*(row['totals']['expected']-lo)/(hi-lo)
            scores[seq] = sum(normalized[k]*row[k] for k in normalized)
    top = rank(scores,3)
    ga = refine(scores,top)
    for item in top:
        item.update(eligible[tuple(item['crops'])])
    return dict(top=top,weights=normalized,valid=search['valid'],eligible=len(scores),
                excluded=search['valid']-len(scores),genetic=ga)


def calculate(run, args):
    """Apply manual assumptions and optional What-If changes against the pinned archive."""
    rows = run.results['historical_months']
    profile = {int(k):v for k,v in run.results['monthly_profile'].items()}
    slugs = [v['crop'] for v in args['items']]
    baseline = stress(rows,run.inputs,slugs)
    changed = baseline
    if args['hot'] or args['dry']:
        lat = float(run.inputs['location'][0])
        original = frame(run.historical_snapshot.payload['daily'],lat)
        modified = scenario(original,lat,2 if args['hot'] else 0,-30 if args['dry'] else 0)
        profile, months = monthly_profile(modified,reference=original)
        changed = stress(months,run.inputs,slugs)
    results = {}
    for item in args['items']:
        slug=item['crop']
        band=bands(baseline[slug],changed[slug],run.results['trace'],item['sensitivity'])
        results[slug]=band
        if 'reason' in band:
            continue
        price=item['price']/item['kg_per_unit']*(1+args['price_pct']/100)
        cost=item['cost']*(1+args['cost_pct']/100)
        y=item['yield_kg']*(1+args['yield_pct']/100)
        band.update(price=price,cost=cost,season=crops()[slug]['season'],
                    cases={k:economics(y*f,price,cost,args['area']) for k,f in zip(CASES,band['factors'])})
    plans=rank_plans(run.inputs,profile,results,args['weights']) if args['rank'] else None
    h=run.historical_snapshot.payload
    return dict(version='profit-1',results=results,ranking=plans,disclaimer=DISCLAIMER,
                climate=dict(source='NASA POWER',start=h['date_start'],end=h['date_end'],coverage=h['confidence'],
                             through=run.results['trace']['knn'].get('observed_through')),
                confidence='Manual economics · modeled climate', assumptions=args)
