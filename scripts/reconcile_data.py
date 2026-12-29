"""Step 0 only. Read local PostgreSQL and pinned files, report Markdown to stdout.
Run from project root with --source <Android checkout> --captures <GET evidence>.
No network provider requests, no ORM, no remote database configuration or writes.
"""
from pathlib import Path
import argparse
import os
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path('backend').resolve()))
from rotation.algorithms.periods import build
from collections import Counter
from datetime import date, timedelta
import hashlib
import json
import math

import re
import xml.etree.ElementTree as ET

import psycopg

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--source', required=True, type=Path)
parser.add_argument('--captures', required=True, type=Path)
args = parser.parse_args()
root = args.source
seed = Path('data/seeds/v1')
engine = root/'core-domain/src/main/java/com/agroshift/core/domain/engine'
eps = 1e-6
diffs = []
checks = []
missing = '<absent>'


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError('Duplicate JSON keys: '+str([k for k,n in Counter(k for k,v in pairs).items() if n>1]))
    return obj


def read(path):
    return json.loads(path.read_text('utf-8-sig'), object_pairs_hook=unique)


def compare(key, ref, local):
    if isinstance(ref, dict) and isinstance(local, dict):
        for k in sorted(ref.keys() | local.keys()):
            compare(key+'.'+k, ref.get(k,missing), local.get(k,missing))
    elif isinstance(ref, list) and isinstance(local, list):
        for i in range(max(len(ref),len(local))):
            compare(f'{key}[{i}]',ref[i] if i<len(ref) else missing,local[i] if i<len(local) else missing)
    elif type(ref) in (int,float) and type(local) in (int,float):
        if not math.isclose(ref,local,abs_tol=eps,rel_tol=0):
            diffs.append((key,ref,local))
    elif type(ref)!=type(local) or ref!=local:
        diffs.append((key,ref,local))


def check(name, ref, local):
    before = len(diffs)
    compare(name,ref,local)
    checks.append((name,len(ref),len(local),len(diffs)-before))


def java(name):
    return (engine/(name+'.java')).read_text('utf8')


def find(pattern, text):
    return re.search(pattern,text,re.S).group(1)


def constants(text):
    return {k:float(v) for k,v in re.findall(r'(\w+) = ([0-9.]+);',text)}


def extract():
    source = java('Crop')
    seasons = {name:json.loads('['+find(name+r' = List.of\((.*?)\)',source)+']') for name in ('KHARIF','RABI')}
    keys = 'slug family role water_need_mm drought_tolerance heat_tolerance frost_tolerance nitrogen_fixing root_depth ground_cover residue erosion_protection income_level special_equipment'.split()
    crops = []
    for block in source.split('new Crop(')[1:]:
        traits, schedule = block.split('new CropCalendar(',1)
        crop = dict(zip(keys,json.loads('['+traits.strip().rstrip(',')+']'),strict=True))
        start,end = map(int,schedule.split(',')[:2])
        stages = [dict(key=k,start_month_offset=int(a),end_month_offset=int(b),
                       hazards=re.findall(r'Hazard\.(\w+)',h)) for k,a,b,h in
                  re.findall(r'GrowthStage.of\("(\w+)",\s*(\d+),\s*(\d+)([^)]*)\)',schedule)]
        for stage in stages:
            stage['hazards'] = [s.lower() for s in stage['hazards']]
        season = next((k.lower() for k,v in seasons.items() if crop['slug'] in v),'year_round')
        crops.append(dict(crop,sow_month=start,harvest_month=end,stages=stages,season=season))
    by = {v['slug']:v for v in crops}
    assert len(by)==len(crops)==11
    def step(y,s,a,b):
        return dict(year=int(y),crop_slug=s,sow_month=int(a),harvest_month=int(b))
    plans = {}
    for k,y,block in re.findall(r'new RotationPlan\(([A-Z_]+), (\d+), List.of\((.*?)\)\)\)',java('RotationPlan'),re.S):
        steps = [step(*m) for m in re.findall(r'new RotationStep\((\d+), "(\w+)", (\d+), (\d+)',block)]
        plans[k.lower()] = dict(key=k.lower(),cycle_years=int(y),steps=steps)
    def custom(a,b):
        key = a+'_'+b
        if key in plans:
            return plans[key]
        steps = [step(1,a,by[a]['sow_month'],by[a]['harvest_month'])]
        if a!=b:
            steps.append(step(1,b,max(by[b]['sow_month'],by[a]['harvest_month']),by[b]['harvest_month']))
        return dict(key='custom:'+a+':'+b,cycle_years=1,steps=steps)
    templates = [custom(k,r) for k in seasons['KHARIF'] for r in seasons['RABI']]
    templates.extend([custom('alfalfa','alfalfa'),plans['water_saver'],plans['soil_builder']])
    check('Crop.java → crops.json',crops,read(seed/'crops.json'))
    check('PlanStudio + RotationPlan → templates.json',templates,read(seed/'templates.json'))
    tiers = read(seed/'water-tiers.json')
    for s,limits in tiers['limits_mm'].items():
        for t,cap in limits.items():
            compare('water-tiers.json '+s+' '+t,sorted(c['slug'] for c in crops if c['season']==s and c['water_need_mm']<=cap),sorted(tiers['eligible_by_water_only'][s][t]))
    for lang in ['en','ur','pa','sd','ps','skr','bal']:
        frontend = Path('frontend/src/locales')
        bundle = read(frontend/(lang+'.json'))
        bundle['glossary'] = read(frontend/'glossary'/(lang+'.json'))
        print('-',lang,sum(map(len,bundle.values())),'interface entries (separate keys)')
    print('\nGrowth stages',sum(len(c['stages']) for c in crops),'· template slots',sum(len(p['steps']) for p in templates))
    for lang,folder in [('en','values'),('ur','values-ur')]:
        xml = ET.parse(root/'core-i18n/src/main/res'/folder/'strings.xml').getroot()
        rows = {v.attrib['name']:''.join(v.itertext()) for v in xml.findall('string')}
        assert len(rows)==len(xml.findall('string'))
        local = read(seed/(lang+'.json'))
        check(folder+'/strings.xml → '+lang+'.json',rows,local)
        compare(lang+' XML order',list(rows),list(local))
    history = {k.lower():json.loads('['+v+']') for k,v in re.findall(r'double\[\] (\w+) = \{([^}]+)',java('AlertEngine'))}
    danger = java('../water/DangerAlert')
    d = constants(danger)
    def limits(metric):
        return list(map(int,re.findall(r'day\.'+metric+r'\(\) [<>]= (\d+)',danger)))
    forecast = dict(window_days=d['WINDOW_DAYS'],frost_min_c=limits('minC'),heat_max_c=limits('maxC'),
                    heavy_rain_mm=limits('rainMm'),min_rain_probability_pct=d['LIKELY_RAIN_PERCENT'],wind_kmh=limits('windKmh'))
    water = java('../water/IrrigationAdvisor')
    w = constants(water)
    irr = dict(effective_rain_fraction=w['EFFECTIVE_RAIN'],likely_rain_pct=w['LIKELY_RAIN_PERCENT'],
               rain_window_days=w['RAIN_WINDOW_DAYS'],soon_days=w['SOON_DAYS'],max_history_days=w['MAX_HISTORY_DAYS'],
               min_useful_rain_mm=w['MIN_USEFUL_RAIN_MM'],soil_limit_mm={k.lower():int(v) for k,v in re.findall(r'case (\w+) -> (\d+);',water)})
    check('AlertEngine + DangerAlert + IrrigationAdvisor → thresholds.json',
          dict(historical=history,forecast=forecast,irrigation=irr),read(seed/'thresholds.json'))
    scenarios = [dict(key=k.lower(),temperature_delta_c=int(a),rainfall_delta_pct=int(b))
                 for k,a,b in re.findall(r'([A-Z_]+)\((\d+), (-?\d+)\)',java('ClimateScenario'))]
    check('ClimateScenario → scenarios.json',scenarios,read(seed/'scenarios.json'))
    scorer = java('RotationScorer')
    def weights(names,token):
        line = next(line for line in scorer.splitlines() if token in line and 'return' in line)
        return dict(zip(names.split(),map(float,re.findall(r'\d+\.\d+',line)),strict=True))
    scores = dict(goal_weights={k.lower():v for k,v in constants(java('FarmGoal')).items()},
                  equipment_penalty_max=constants(scorer)['STANDARD_EQUIPMENT_PENALTY'],
                  climate_weight_rule='mean_water_and_soil_weights' if '(goal.water + goal.soil) / 2' in scorer else 'unknown',
                  water_fit_weights=weights('supply tolerance demand','* supply'),
                  erosion_weights=weights('protection cover bare_soil','average(protection)'),
                  family_fit_weights=weights('diversity transitions','* diversity'))
    check('FarmGoal + RotationScorer → scoring.json',scores,read(seed/'scoring.json'))
    fixture = read(Path('backend/farms/fixtures/agroshift_catalog_v1.json'))
    expected = [dict(model='farms.crop',pk=c['slug'],fields=dict(catalog=c)) for c in crops]
    expected += [dict(model='farms.plantemplate',pk=p['key'],fields={k:v for k,v in p.items() if k!='key'}) for p in templates]
    check('Java → agroshift_catalog_v1.json',expected,fixture)
    check('Java → farms_crop',{c['slug']:c for c in crops},dict(db.execute('select slug,catalog from farms_crop').fetchall()))
    check('Java → farms_plantemplate',{p['key']:p for p in templates},
          {k:dict(key=k,cycle_years=y,steps=s) for k,y,s in db.execute('select key,cycle_years,steps from farms_plantemplate')})


units = dict(zip('T2M T2M_MAX T2M_MIN PRECTOTCORR GWETROOT RH2M ALLSKY_SFC_SW_DWN WS2M PS'.split(),
                 ['C','C','C','mm/day','1','%','MJ/m^2/day','m/s','kPa']))
bounds = [(-100,75)]*3+[(0,None),(0,1),(0,100),(0,None),(0,None),(.01,None)]
dates = [(date(2006,1,1)+timedelta(days=i)).strftime('%Y%m%d') for i in range(1461)]
city = {'Faisalabad':('31.42000','73.08000'),'Karachi':('24.86070','67.00110'),'Multan':('30.15750','71.52490')}


def parse(bodies,label,order=False):
    series = {f:{} for f in units}
    for b in bodies:
        compare(label+' standard','LST',b['header'].get('time_standard'))
        compare(label+' metadata',units,{k:v['units'] for k,v in b['parameters'].items()})
        data = b['properties']['parameter']
        compare(label+' parameters',sorted(units),sorted(data))
        for f in units:
            values = data.get(f,{})
            if order and list(values)!=sorted(values):
                diffs.append((label+'/'+f,'ascending','unordered'))
            for k,v in values.items():
                if k in series[f]:
                    diffs.append((label+'/'+f+'/'+k,'unique','duplicate'))
                series[f][k] = v
    return series


def weather():
    live = {}
    print('\n### Captured public GET evidence\n')
    for meta in sorted(args.captures.glob('*.json')):
        m = read(meta)
        raw = meta.with_suffix('.raw')
        assert hashlib.sha256(raw.read_bytes()).hexdigest()==m['sha256']
        name = meta.stem
        print('-',name,m['utc'],m['status'],m['url'],m['sha256'])
        if name not in city:
            continue
        b = read(raw)
        assert m['status']==200
        pair = city[name]
        assert 'latitude='+pair[0]+'&longitude='+pair[1] in m['url']
        live[pair] = parse([b],name,True)
        for f,v in live[pair].items():
            compare(name+' '+f+' dates',dates,sorted(v))
    assert len(live)==3
    for name,pair in city.items():
        label = 'mobile-'+name
        metadata = read(args.captures/(label+'.json'))
        rounded = [math.floor(float(i)*2+.5)/2 for i in pair]
        assert f'latitude={rounded[0]}&longitude={rounded[1]}' in metadata['url']
        b = read(args.captures/(label+'.raw'))
        compare(label+' LST','LST',b['header']['time_standard'])
        keys = list(units)[:5]
        compare(label+' units',{k:units[k] for k in keys},{k:v['units'] for k,v in b['parameters'].items()})
        check(label+' POWER → exact point',{k:b['properties']['parameter'][k] for k in keys},
              {k:live[pair][k] for k in keys})
        print('-',name,'20060101',[(k,live[pair][k]['20060101']) for k in units])
    sample = read(Path('backend/tests/fixtures/power_faisalabad_20060101_03.json'))
    actual = parse([sample],'3-day fixture',True)
    for k in units:
        check('NASA Faisalabad → fixture '+k,{day:live[city['Faisalabad']][k][day] for day in dates[:3]},actual[k])
    print('\n### Local daily rows against stored windows and fresh POWER\n')
    print('\n### Repeated local captures and last usable days\n')
    for a,b,same in db.execute("""select a.id,b.id,a.payload->'daily'=b.payload->'daily'
        from climate_snapshot a join climate_snapshot b on a.id<b.id and a.provider=b.provider
        and a.payload->'location'=b.payload->'location' and a.payload->'date_start'=b.payload->'date_start'
        and a.payload->'date_end'=b.payload->'date_end' where a.provider like 'nasa%' order by a.id"""):
        print('-',a,b,'equal daily rows',same)
    for sid,solar,temp,end in db.execute("""select id,max(r->>'date') filter (where r->>'ALLSKY_SFC_SW_DWN' is not null),
        max(r->>'date') filter (where r->>'T2M' is not null),max(r->>'date')
        from climate_snapshot cross join lateral jsonb_array_elements(payload->'daily') r
        where provider='nasa_recent' group by id order by id"""):
        print('-',sid,'last solar',solar,'last T2M',temp,'requested end',end)
    print('\n### Snapshot results\n')
    print('Snapshot | Period | Days | Raw windows | Fresh cells | Differences | Range flags')
    print('---|---|---:|---:|---:|---:|---:')
    coverage = {}
    anomaly = []
    for sid,provider,p in db.execute("select id,provider,payload from climate_snapshot where provider in ('nasa_power','nasa_recent') order by id"):
        initial = len(diffs)
        flags = len(anomaly)
        loc = tuple(p.get('location') or [])
        label = f'climate_snapshot {sid}'
        rows = p['daily']
        if loc and provider=='nasa_power':
            if p.get('feature_table'):
                rebuilt = json.loads(json.dumps(build(rows,float(loc[0]))))
                check(label+' recomputed periods → feature_table',rebuilt,p['feature_table'])
            else:
                diffs.append((label+' feature_table','expected',missing))
        start,end = [date.fromisoformat(p[k]) for k in ('date_start','date_end')]
        calendar = [(start+timedelta(days=i)).isoformat() for i in range((end-start).days+1)]
        compare(label+' dates',calendar,[row['date'] for row in rows])
        compare(label+' normalized units',{k:v.replace('^2','²') for k,v in units.items()},p['units'])
        raw = p.get('raw_windows') or []
        if not loc:
            diffs.append((label+' location','coordinates required for provenance',missing))
        if not raw:
            diffs.append((label+' raw_windows','provider evidence required for verification',missing))
        for i,window in enumerate(raw):
            coordinates = window['geometry']['coordinates']
            if loc and any(abs(float(v)-float(c))>.000501 for v,c in zip(loc,coordinates[:2][::-1])):
                diffs.append((label+' geometry '+str(i),loc,coordinates[:2][::-1]))
        source = parse(raw,label) if raw else None
        official = live.get(loc,{}) if provider=='nasa_power' else {}
        checked = 0
        for f,(lo,hi) in zip(units,bounds):
            days = source[f] if source else {}
            expected = {d.replace('-','') for d in calendar}
            if source and set(days)-expected:
                diffs.append((label+f,'no extra dates',sorted(set(days)-expected)))
            ref = official.get(f,{})
            if ref:
                compare(label+' '+f+' official dates',dates,sorted(expected & ref.keys()))
            stats = coverage.setdefault((provider,f),Counter())
            stats['total']+=len(rows)
            stats['legacy']+=len(rows) if not source else 0
            nulls = 0
            for row in rows:
                key = row['date'].replace('-','')
                v = row.get(f,missing)
                path = label+'/'+key+'/'+f
                value = days.get(key)
                if source:
                    stats['absent']+=key not in days
                    stats['fill']+=value==-999
                    stats['rawnull']+=key in days and value is None
                    normalized = None if value is None or value<=-998.5 else value
                    compare(path+' raw → daily',normalized,v)
                if key in ref:
                    compare(path+' NASA → daily',ref[key] if ref[key] is not None and ref[key]>-998.5 else None,v)
                    if source:
                        compare(path+' NASA → raw',ref[key],days.get(key,missing))
                    checked+=1
                nulls+=v is None
                if v is not None and (not isinstance(v,(float,int)) or not math.isfinite(v) or v<lo or (hi is not None and v>hi)):
                    anomaly.append((path,v))
            stats['null']+=nulls
            if rows and 'coverage' in p:
                compare(label+' coverage '+f,1-nulls/len(rows),p['coverage'].get(f))
        for row in rows:
            t = [row.get(k) for k in ('T2M_MIN','T2M','T2M_MAX')]
            if None not in t and t!=sorted(t):
                anomaly.append((label+' '+row['date'],t))
        print(sid,'|',start,'–',end,'|',len(rows),'|',len(raw),'|',checked,'|',len(diffs)-initial,'|',len(anomaly)-flags)
    print('\nRows include repeated snapshots. Raw absent, fill and null counts exclude legacy rows lacking raw evidence.\n')
    print('Provider | Field | Unit | Total days | Legacy | Raw absent | Raw −999 | Raw null | Daily null')
    print('---|---|---|---:|---:|---:|---:|---:|---:')
    for (provider,f),c in coverage.items():
        print(provider,f,units[f],*(c[k] for k in ('total','legacy','absent','fill','rawnull','null')),sep=' | ')
    for a in anomaly:
        print('\nReview range',a)
    print('\n### Local link consistency\n')
    for sid,lat,lon,loc in db.execute("""select d.snapshot_id,f.latitude,f.longitude,s.payload->'location'
        from climate_datasetlink d join farms_field f on d.field_id=f.id
        join climate_snapshot s on s.id=d.snapshot_id where d.source='nasa_power' order by d.snapshot_id"""):
        if loc:
            compare('linked coordinates '+str(sid),list(map(float,loc)),[float(lat),float(lon)])
        print('-',sid,'linked' if loc else 'coordinates unavailable')


db=psycopg.connect(host="localhost",hostaddr="127.0.0.1",port=55437,user=os.environ['POSTGRES_USER'],dbname=os.environ['POSTGRES_DB'],options="-c default_transaction_read_only=on")

with db:
    assert db.execute("show transaction_read_only").fetchone()[0]=='on'
    extract()
    weather()
print('\n### Direct comparisons\n')
print('Reference → local | Reference count | Local count | Differences')
print('---|---:|---:|---:')
for row in checks:
    print(*row,sep=' | ')
print('\n### Field differences',len(diffs),'\n')
for k,a,b in diffs:
    print('-',k,'reference',repr(a),'local',repr(b))
