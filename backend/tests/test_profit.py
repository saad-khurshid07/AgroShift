from datetime import timedelta
import pytest
from django.utils import timezone
from rest_framework.test import APIClient
from accounts.models import User
from climate.jobs import field_location, local_end_year, snapshot_key
from climate.models import DatasetLink, Snapshot
from rotation.models import RotationRun
from tests.test_phase5 import book
from tests.test_ai_algorithms import rows
from rotation.algorithms.features import frame, monthly_profile
from records.models import Estimate, FarmRecord
from records.profit import bands, economics, SUPPORTED


def test_money():
    loss=economics(10,2,30,3)
    assert loss==dict(yield_kg=10,revenue=20,net=-10,field=-30,break_price=3,break_yield=15)
    zero=economics(0,0,10,1)
    assert zero['break_price'] is zero['break_yield'] is None


def trace():
    groups=[dict(label=k,years=ys) for k,ys in zip(('dry','normal','wet'),([2015],[2016,2017],[2018,2019]))]
    return dict(kmeans=dict(groups=groups),knn=dict(neighbors=[dict(season_start_year=2017,distance=.5)]))


def test_proxy():
    base=dict.fromkeys(range(2015,2020),.4)
    shifted=dict(zip(base,[.8,.6,.4,.2,0]))
    b=bands(base,shifted,trace(),.5)
    assert b['factors']==pytest.approx([.8,1,1.15])
    assert b['groups'][0]['n']==1
    assert bands(base,shifted,trace(),0)['factors']==[1]*3
    missing=trace()
    missing['knn']['neighbors']=[]
    assert 'reason' in bands(base,shifted,missing,.5)
    assert 'reason' in bands({},shifted,trace(),1)


@pytest.mark.django_db
def test_estimates(book):
    owner,field,base=book
    field.refresh_from_db()
    daily=list(rows('2015-01-01','2025-12-31'))
    profile,months=monthly_profile(frame(daily,31))
    snapshot=Snapshot.objects.create(provider='nasa_power',
        key=snapshot_key('nasa_power',field_location(field),local_end_year(field)),
        expires_at=timezone.now()+timedelta(hours=2),
        payload=dict(date_start='2015-01-01',date_end='2025-12-31',confidence='partial',daily=daily))
    DatasetLink.objects.create(snapshot=snapshot,source='nasa_power',field=field)
    run=RotationRun.objects.create(field=field,historical_snapshot=snapshot,state='partial',
        inputs=dict(location=field_location(field),start_season='rabi',season_water_tiers=['high']*8,
                    cycle_water_cap_mm=8000,water_access='canal',soil='unknown'),
        results=dict(monthly_profile=profile,historical_months=months,trace=trace()))
    url=base+'/estimates'
    day='2026-01-01'
    items=[dict(crop=s,yield_kg=10,sensitivity=0,price=40,kg_per_unit=20,cost=30) for s in SUPPORTED]
    args=dict(date=day,run=str(run.id),items=items,area=2)
    def post(**kw):
        return owner.post(url,{**args,**kw},format='json')
    other=APIClient()
    other.force_login(User.objects.create_user('visitor@example.org','test-pass-2'))
    assert other.get(url).status_code==other.post(url,args,format='json').status_code==404
    assert post(rank=True).status_code==400
    assert post(items=[dict(items[0],kg_per_unit=0)]).status_code==400
    assert post().json()['ranking'] is None and not Estimate.objects.exists()
    cost=FarmRecord.objects.create(field=field,type='cost',amount=60,date=day)
    price=FarmRecord.objects.create(field=field,type='price',amount=40,date=day,unit='bag')
    items[0].update(cost_id=str(cost.id),quote_id=str(price.id),cost=1,price=1)
    assert post(items=[items[0],dict(items[1],cost_id=str(cost.id))]).status_code==400
    before=owner.get(base+'/record-summary').json()
    opts=dict(rank=True,weights=dict(profit=3,water=0,soil=0),hot=True,dry=True)
    saved=post(**opts,save=True)
    assert saved.status_code==201,saved.content[:300]
    data=owner.get(url).json()[0]
    assert data['results']['wheat']['cases']['expected']['field']==-20
    rank=data['ranking']
    assert rank['eligible'] and rank['top'][0]['score']==50
    assert rank['top'][0]['totals']['expected']==-160
    assert post(**opts).json()['ranking']==rank
    assert owner.get(base+'/record-summary').json()==before
