import pytest
from types import SimpleNamespace
from tests.test_phase5 import book
from climate import views

pytestmark=pytest.mark.django_db


def test_place_proxy(book,settings,monkeypatch):
    owner,_,_=book
    url='/api/v1/places'
    calls=[]
    def get(endpoint,params,**kwargs):
        calls.append((endpoint,params,kwargs))
        return SimpleNamespace(json=lambda:[dict(display_name='ملتان',lat='30.2',lon='71.5')])
    monkeypatch.setattr(views,'request',get)
    settings.CONTACT_EMAIL='admin@example.org'
    settings.PLACE_CONTACT=''
    params=dict(q='ملتان',lang='ur')
    assert owner.get(url,params).json()['results'][0]['label']=='ملتان'
    assert calls[0][1]['countrycodes']=='pk' and calls[0][1]['accept-language']=='ur,en'
    assert 'admin@example.org' in calls[0][2]['headers']['User-Agent']
    assert owner.get(url,params).status_code==200 and len(calls)==1
    monkeypatch.setattr(views,'reserve_provider',lambda *a:False)
    assert owner.get(url,dict(params,lang='en')).status_code==429
    assert owner.get(url,dict(params,scope='world')).status_code==429
    monkeypatch.setattr(views,'reserve_provider',lambda *a:True)
    assert owner.get(url,dict(q='Multan',scope='world')).status_code==200
    assert 'countrycodes' not in calls[-1][1]
    assert owner.get(url,dict(q=' Multan ',scope='world')).status_code==200 and len(calls)==2
    assert owner.get(url,dict(q='Multan',scope='bad')).status_code==400
    settings.CONTACT_EMAIL=''
    assert owner.get(url,dict(q='Lahore')).status_code==503
    assert len(calls)==2
