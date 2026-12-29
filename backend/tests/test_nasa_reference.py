"""Offline POWER contracts and opt-in replay of the verified local weather snapshots."""
from datetime import date, timedelta
import hashlib
import json
import os
from pathlib import Path
from unittest.mock import Mock

import psycopg
import pytest
from django.utils import timezone

from climate import providers
from climate.jobs import field_location, local_end_year, snapshot_key
from climate.models import DatasetLink, Snapshot
from coreui.models import WaterEvent
from rotation import jobs
from rotation.models import RotationRun
from rotation.algorithms.alert_tree import forecast_alerts
from rotation.algorithms.features import frame
from rotation.algorithms.knn import analogs, observation_quality
from rotation.algorithms.periods import for_archive
from tests.test_phase5 import book


DIRECTORY = Path(__file__).parent / 'fixtures/reference'
CITIES = {
    'Faisalabad': ('31.42000', '73.08000', 8, 13, 14),
    'Karachi': ('24.86070', '67.00110', 9, 15, 16),
    'Multan': ('30.15750', '71.52490', 10, 17, 18),
}


def capture(name, status=200):
    meta = json.loads((DIRECTORY / (name+'.json')).read_bytes())
    raw = (DIRECTORY / (name+'.raw')).read_bytes()
    ledger = (DIRECTORY.parents[3]/'docs/DATA_RECONCILIATION.md').read_text(encoding='utf8')
    assert meta['status'] == status and hashlib.sha256(raw).hexdigest() == meta['sha256']
    assert all(meta[key] in ledger for key in ('sha256','url','utc'))
    return json.loads(raw) if status != 502 else raw


def test_render_captures_are_failure_evidence_only():
    assert b'502' in capture('health', 502)
    for name in ('openapi','swagger'):
        assert capture(name, 404)['status'] == 404


@pytest.mark.parametrize('name', CITIES)
def test_power_daily_contract(monkeypatch, name):
    raw = capture(name)
    point = CITIES[name][:2]
    mobile = capture('mobile-'+name)
    monkeypatch.setattr(providers, 'request', lambda *args: Mock(json=lambda: raw))
    data = providers.nasa_windows(point, [('20060101','20091231')])
    assert data['confidence'] == 'complete' and len(data['daily']) == 1461
    assert mobile['header']['time_standard'] == raw['header']['time_standard'] == 'LST'
    assert len(mobile['properties']['parameter']) == 5
    for key, series in mobile['properties']['parameter'].items():
        assert raw['properties']['parameter'][key] == series
    for row in data['daily']:
        for field in providers.NASA_FIELDS:
            assert row[field] == raw['properties']['parameter'][field][row['date'].replace('-','')]
    raw['header']['time_standard'] = 'UTC'
    with pytest.raises(providers.ProviderError, match='nasa_time_standard_mismatch'):
        providers.nasa_windows(point, [('20060101','20091231')])
    raw['header']['time_standard'] = 'LST'
    raw['geometry']['coordinates'][0] += 1
    with pytest.raises(providers.ProviderError, match='nasa_point_mismatch'):
        providers.nasa_windows(point, [('20060101','20091231')])


def test_calendar_coverage_and_read_only_fallback(monkeypatch):
    point = CITIES['Faisalabad'][:2]
    raw = capture('Faisalabad')
    monkeypatch.setattr(providers, 'request', lambda *args: Mock(json=lambda: raw))
    data = providers.nasa_windows(point, [('20060101','20091231')])
    assert for_archive(data, point)['years']['2008']['annual']['status'] == 'complete'
    assert 'feature_table' not in data
    assert not for_archive(data, CITIES['Karachi'][:2])
    history = frame(data['daily'], float(point[0]))
    recent = history.loc['2009-11-01':'2009-12-21'].copy()
    recent.loc['2009-12-17':,'ALLSKY_SFC_SW_DWN'] = None
    trace = analogs(history, recent, date(2009,12,21))
    assert trace['usable_days'] == 46 and trace['requested_days'] == 51
    assert trace['requested_day_coverage'] == pytest.approx(46/51)
    assert observation_quality(trace) == 'unavailable'  # fewer than five historical neighbors
    assert observation_quality(dict(trace, neighbors=[{}])) == 'partial'


def local_weather(name):
    """Only read pinned public weather payloads from loopback, outside the test database."""
    lat, lon, archive, recent, forecast = CITIES[name]
    with psycopg.connect(hostaddr='127.0.0.1', host='localhost', port=55437,
                         user=os.environ['POSTGRES_USER'], dbname=os.environ['POSTGRES_DB'],
                         options='-c default_transaction_read_only=on') as conn:
        assert conn.execute('show transaction_read_only').fetchone()[0] == 'on'
        records = {i:(source,key,p) for i,source,key,p in conn.execute(
            'select id,provider,key,payload from climate_snapshot where id in (%s,%s,%s)',
            [archive,recent,forecast])}
    assert records[archive][0] == 'nasa_power' and records[recent][0] == 'nasa_recent'
    assert records[forecast][:2] == ('open_meteo',snapshot_key('open_meteo',[lat,lon],2025))
    h,r,w = [records[i][2] for i in (archive,recent,forecast)]
    assert h['location'] == r['location'] == [lat,lon]
    assert len(h['daily']) == 7305 and r['date_end']=='2026-12-21'
    official = capture(name)['properties']['parameter']
    for row in h['daily'][:1461]:
        for k in providers.NASA_FIELDS:
            assert row[k] == official[k][row['date'].replace('-','')]
    return h,r,w


@pytest.mark.django_db
@pytest.mark.skipif(os.getenv('AGROSHIFT_REPLAY_LOCAL')!='1', reason='requires the original local weather cache')
@pytest.mark.parametrize('name', CITIES)
def test_full_city_replay(book, monkeypatch, name):
    """Replay observed weather as of 22 Dec in a disposable Django test transaction."""
    client,field,base = book
    field.latitude, field.longitude = CITIES[name][:2]
    field.name,field.water_access = name,'canal'
    field.save()
    field.refresh_from_db()
    h,r,w = local_weather(name)
    def link(source, payload):
        snap = Snapshot.objects.create(provider=source,
            key=snapshot_key(source,field_location(field),local_end_year(field)),
            expires_at=timezone.now()+timedelta(hours=1),payload=payload)
        DatasetLink.objects.create(field=field,source=source,snapshot=snap)
        return snap
    archive = link('nasa_power',h)
    link('open_meteo',w)
    def period(location,start,end):
        assert location==h['location'] and start.isoformat()==r['date_start'] and end.isoformat()==r['date_end']
        return r
    monkeypatch.setattr(jobs,'nasa_period',period)
    day = date(2026,12,22)
    monkeypatch.setattr('coreui.views.local_now',lambda f: timezone.datetime(2026,12,22,12,tzinfo=timezone.get_current_timezone()))
    WaterEvent.objects.create(field=field,watered_on=day-timedelta(days=5))
    def get(path):
        response=client.get(path)
        assert response.status_code==200
        return response.json()
    def post(path,body):
        response=client.post(path,body,format='json')
        assert response.status_code in (200,202),response.status_code
        return response.json()
    def process(path,body):
        job=post(path,body)
        jobs.process(jobs.claim())
        result=get(job['poll_url'])
        assert result['status']=='ready'
        return job['poll_url'], result['results']
    power=get(base+'/data')['nasa_power']
    assert len(power['crop_months'])==11 and len(power['periods'])==20
    assert sum(y['rabi']['status']=='complete' for y in power['periods'].values())==19
    assert any(m['stress'] is not None for m in power['crop_months']['wheat'].values())
    route,result=process(base+'/rotation-runs',dict(current=['cotton','wheat'],season_water_tiers=['high']*8,
        cycle_water_cap_mm=4800,previous_crop='mustard',priorities=['water'],analogs_through=r['date_end']))
    trace=result['trace']
    knn=trace['knn']
    assert len(knn['neighbors'])==5 and knn['observed_through']=='2026-12-16'
    missing_inside = [row['date'] for row in r['daily'] if row['date'] <= knn['observed_through']
                      and row['ALLSKY_SFC_SW_DWN'] is None]
    assert missing_inside == (['2026-11-06'] if name == 'Karachi' else [])
    assert result['provenance']['analog_confidence']=='partial'
    assert knn['usable_days']==46-len(missing_inside) and knn['requested_days']==51
    assert knn['common_day_coverage']==pytest.approx(knn['usable_days']/46)
    forecast = forecast_alerts(w['days'], day)
    assert all(a['status']=='ready' and a['path'] for a in forecast)
    assert len(trace['kmeans']['groups'])==3 and trace['bfs']['complete']
    assert all(trace['genetic'][k]['curve'] and trace['heap'][k]['top'] for k in ('water_saver','soil_builder'))
    scores=[round(p['score'],2) for p in result['variants']]
    alerts=[a for v in result['variants'] for a in v['historical_risks']['items']]
    assert alerts and all(a['path'] for a in alerts)
    _,shift=process(route+'/what-if',dict(temperature_delta_c=2,rainfall_delta_pct=-30))
    assert len(shift['rain_chart'])==12
    assert all(m['scenario_mm']==pytest.approx(.7*m['baseline_mm']) for m in shift['rain_chart'])
    assert [v['crops'] for v in shift['variants']]==[v['crops'] for v in result['variants']]
    assert any(v['delta_score'] for v in shift['variants'])
    estimate=post(base+'/estimates',dict(run=route.split('/')[-1],date=str(day),area=1,
        items=[dict(crop='wheat',price=70,kg_per_unit=1,cost=60000,yield_kg=1200,sensitivity=.5)]))
    cases=estimate['results']['wheat']['cases']
    money=[round(cases[k]['field'],2) for k in ('pessimistic','expected','optimistic')]
    assert money==sorted(money) and money[0]<money[-1]
    compare=post(route+'/comparison',dict(weights=dict(water=5,climate=3.5,soil=0,erosion=2,pest=2,income=0)))
    assert compare['decision']['winners']
    # Exercise a legacy read without altering the original cache.
    archive.payload.pop('feature_table')
    archive.save(update_fields=['payload'])
    assert get(base+'/data')['nasa_power']['crop_months']==power['crop_months']
    water=get(base+'/irrigation')
    assert water['historical_context']['month']=='12' and water['used_mm'] is not None
    assert water['status'] not in ('missing_weather','need_last_watering')
    report=get(route+'/field-report?crop=wheat')['sections'][1]
    assert report['confidence']=='partial'
    assert any(row['label'].startswith('Complete calendar') and row['value']==20 for row in report['rows'])
    archive.refresh_from_db()
    assert 'feature_table' not in archive.payload
    saved = RotationRun.objects.get(pk=route.split('/')[-1])
    saved.results['provenance'].pop('analog_confidence')
    for key in ('requested_day_coverage','requested_days','usable_days'):
        saved.results['trace']['knn'].pop(key)
    saved.save(update_fields=['results'])
    assert get(route)['results']['provenance']['analog_confidence']=='partial'
    saved.refresh_from_db()
    assert 'analog_confidence' not in saved.results['provenance']
    print(name,scores, [len(g['years']) for g in trace['kmeans']['groups']], len(alerts),
          [round(v['delta_score'],2) for v in shift['variants']], water['status'],round(water['used_mm'],2),money,
          'forecast warnings',len(forecast))
    archive.payload['location']=['0','0']
    archive.save(update_fields=['payload'])
    assert get(base+'/data')['nasa_power']['status']=='unavailable'
    assert get(route)['archive_reason']=='location_changed'
