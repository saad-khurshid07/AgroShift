"""Independent checks of comparison-1 and the owner boundary."""
from datetime import timedelta
from types import SimpleNamespace

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import User
from climate.jobs import field_location, local_end_year, snapshot_key
from climate.models import DatasetLink, Snapshot
from records.models import Estimate
from rotation.algorithms import comparison as c
from rotation.algorithms.search import Budget
from rotation.models import RotationRun
from tests.test_phase5 import book
from tests.test_profit import trace


def test_water():
    demand = c.crops()['wheat']['water_need_mm']
    model = SimpleNamespace(budget=Budget('rabi', ('high',), demand/2),
                            water_access='rainfed', evidence={'wheat': [(.2, True, .4)]})
    assert c.water_fit(['wheat'], model, {}) == pytest.approx(65)
    model.evidence['wheat'] = [(None, True, .4)]
    assert c.water_fit(['wheat'], model, {}) is None


def test_aligned_stress():
    seasons = {'wheat': dict(zip(range(2015,2020), [0, .2, .4, .6, 1]))}
    ev = {}
    assert c.climate_safety(['wheat']*8, seasons, trace(), ev) == pytest.approx(100*(1-(.4+1.1/3)/2))
    assert ev['neighbors'] == [2017]
    assert c.climate_safety(['wheat'], seasons, {}, {}) is None
    del seasons['wheat'][2015]
    assert c.climate_safety(['wheat'], seasons, trace(), {}) is None


def test_soil_without_anchors():
    ev = {}
    assert c.soil_health({'soil': 87}, ev) is None
    assert ev == dict(sequence_soil=87, soc=None)


def test_clipped_land():
    spans = [(8, 16), (13, 20), (54, 62)]
    budget = SimpleNamespace(span=lambda i, s: spans[i])
    assert c.land_protection('abc', budget, {'erosion': 80}, {}) == pytest.approx(40+700/48)


def test_family_gaps():
    assert c.pest_break('abcdefgh', 100, {}) == 100
    assert c.pest_break('abcdefga', 80, {}) == 90
    assert c.pest_break('abababab', 80, {}) == pytest.approx(40+50/6)
    assert c.pest_break(['a', None], 80, {}) is None


def plan(kind, water=80, pest=50):
    return dict(kind=kind, feasible=True, scores=dict(water=water, pest=pest, income=None),
                crops=[kind]*8, overall=None)


def test_losses_and_incomplete_income():
    a, b = plan('a'), plan('b')
    def net(v):
        return dict(cases=dict(expected=dict(field=v)))
    c.income([a, b], {'a': net(-1)})
    assert a['scores']['income'] is None
    c.income([a, b], {'a': net(-1), 'b': net(-2)})
    assert a['net_pkr'] == -8 and a['scores']['income'] == 100 and b['scores']['income'] == 0
    c.income([a, b], {'a': net(-2), 'b': net(-2)})
    assert a['scores']['income'] == b['scores']['income'] == 50


def test_ties_tradeoffs_and_priority_changes():
    a, b = plan('a'), plan('b', 70, 60)
    assert c.decision([a,b], dict(water=1, pest=1))['winners'] == ['a','b']
    d = c.decision([a,b], dict(water=3, pest=1))
    assert d['winners'] == ['a'] and d['margin'] == 5
    assert d['comparisons'][0]['differences'] == dict(water=7.5, pest=-2.5)
    assert c.decision([a,b], dict(water=1, pest=3))['winners'] == ['b']
    assert c.decision([a,plan('c',80.004)], dict(water=1))['margin'] == 0
    assert c.decision([a,b], dict(income=1))['missing'] == ['income']
    assert c.decision([a,b], dict(water=0))['reason'] == 'zero_weights'
    a['feasible'] = False
    assert c.decision([a,b], dict(water=1))['winners'] == []


@pytest.mark.django_db
def test_endpoint(book):
    owner, field, _ = book
    field.refresh_from_db()
    snapshot = Snapshot.objects.create(provider='nasa_power',
        key=snapshot_key('nasa_power', field_location(field), local_end_year(field)),
        expires_at=timezone.now()+timedelta(hours=2), payload={})
    DatasetLink.objects.create(snapshot=snapshot, source='nasa_power', field=field)
    inputs = dict(location=field_location(field), start_season='kharif', season_water_tiers=['high']*8,
                  cycle_water_cap_mm=8000, water_access='canal', soil='unknown', priorities=['water'])
    result = dict(monthly_profile={}, variants=[dict(kind='current', crops=['cotton','wheat']*4),
        dict(kind='water_saver', crops=['sorghum','berseem']*4),
        dict(kind='soil_builder', crops=['sorghum','berseem','sorghum','mustard']*2)])
    run = RotationRun.objects.create(field=field, historical_snapshot=snapshot, state='partial',
                                      inputs=inputs, results=result)
    url = f'/api/v1/rotation-runs/{run.pk}/comparison'
    other = APIClient()
    other.force_login(User.objects.create_user('comparison@example.org', 'test-pass-2'))
    assert other.post(url, {}, format='json').status_code == 404
    def post(**kwargs):
        return owner.post(url, kwargs, format='json')
    data = post().json()
    assert data['weights']['climate'] == 3.5 and data['weights']['income'] == 0
    assert not data['plans'][0]['feasible'] and data['plans'][0]['violations']
    assert data['decision']['missing'] == ['water','climate','soil']
    assert post(weights={'water': 2}).status_code == 400
    assert post(weights=dict(data['weights'], soil=6)).status_code == 400
    est = Estimate.objects.create(run=run, payload={'version':'old'})
    assert post(estimate_id=str(est.pk)).status_code == 409
    est.payload = dict(version='profit-1', assumptions=dict(run=str(run.pk), area=1),
                       results={s:dict(cases=dict(expected=dict(field=-5))) for s in ['sorghum','berseem','mustard']})
    est.save()
    d = post(estimate_id=str(est.pk), weights=dict(dict.fromkeys(c.KEYS, 0), income=1)).json()
    assert d['confidence']=='low' and len(d['decision']['winners']) == 2
    assert d['plans'][1]['net_pkr'] == -40
    run.refresh_from_db()
    assert run.results == result
    snapshot.expires_at = timezone.now()
    snapshot.save()
    assert post().status_code == 409
