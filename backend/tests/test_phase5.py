from datetime import timedelta
from io import BytesIO

import pytest
from django.utils import timezone
from pypdf import PdfReader
from rest_framework.test import APIClient

from accounts.models import User
from climate.models import Snapshot
from farms.models import Farm, Field
from rotation.models import RotationRun

pytestmark = pytest.mark.django_db


@pytest.fixture
def book():
    owner = User.objects.create_user("ledger@example.org", "disposable-ledger-password")
    farm = Farm.objects.create(owner=owner, name="Test", timezone="UTC")
    field = Field.objects.create(farm=farm, name="Test", latitude=31, longitude=73)
    client = APIClient()
    client.force_login(owner)
    return client, field, f"/api/v1/fields/{field.pk}"


def add(book, kind, **values):
    client, _, base = book
    payload = {"type": kind, "date": timezone.now().date().isoformat(), "description": "Test", **values}
    return client.post(base + "/records", payload, format="json")


def test_reconcile_and_isolate_market(book):
    client, _, base = book
    today = timezone.now().date()
    add(book, "sale", amount="100.10")
    add(book, "sale", amount="0.20")
    add(book, "cost", amount="105.40")
    add(book, "sale", amount="55.00", date=(today - timedelta(days=260)).isoformat())
    quote = add(book, "price", amount="701.00", unit="40 kg")
    assert quote.status_code == 201 and quote.data["currency"] == "PKR"
    query = f"?start={today}&end={today}"
    assert len(client.get(base + "/records" + query).data) == 3
    assert client.get(base + "/record-summary" + query).data == {
        "currency": "PKR", "sales": "100.30", "costs": "105.40", "profit": "-5.10"}
    market = client.get(base + "/market").data
    assert len(market["own_sales"]) == 6 and market["own_sales"][-1]["amount"] == "100.30"
    assert market["prices"][0]["origin"] == "manual" and market["prices"][0]["unit"] == "40 kg"
    assert client.get(base + "/record-summary").data["profit"] == "49.90"


def test_validation_and_edit(book):
    client, _, base = book
    assert add(book, "note").status_code == 201
    for kind, data in [("price", {"amount": "12"}), ("cost", {"amount": "-1"}),
                       ("sale", {"amount": "0.001"}), ("note", {"amount": "3"}),
                       ("sale", {"amount": "10", "currency": "USD"}), ("task", {"unit": "kg"})]:
        assert add(book, kind, **data).status_code == 400
    assert client.get(base + "/records?start=2026-12-12&end=2026-01-01").status_code == 400
    url = "/api/v1/records/" + add(book, "task").data["id"]
    assert client.patch(url, {"done": True}, format="json").data["done"]
    assert client.patch(url, {"type": "sale"}, format="json").status_code == 400
    assert client.get(url).data["done"]
    assert client.delete(url).status_code == 204
    assert client.get(url).status_code == 404


def test_pdf_and_ownership(book):
    client, field, base = book
    snap = Snapshot.objects.create(key="test", provider="nasa_power", payload={}, expires_at=timezone.now())
    run = RotationRun.objects.create(field=field, historical_snapshot=snap, inputs={}, results={})
    url = f"/api/v1/rotation-runs/{run.pk}/report.pdf"
    assert client.get(url).status_code == 409
    run.state = "partial"
    run.results = {"variants": [{"kind": "current", "status": "insufficient_evidence"}],
                   "provenance": {"confidence": "partial", "date_start": "2006-01-01"}}
    run.save()
    response = client.get(url)
    assert response["Content-Type"] == "application/pdf" and "attachment" in response["Content-Disposition"]
    document = PdfReader(BytesIO(response.content))
    assert len(document.pages) == 1
    text = document.pages[0].extract_text()
    for fact in (str(run.pk), "NASA POWER", "2006-01-01", "partial", "Unavailable", "local agricultural expert"):
        assert fact in text
    row = "/api/v1/records/" + add(book, "cost", amount="1.00").data["id"]
    client.force_login(User.objects.create_user("stranger@example.org", "disposable-foreign-password"))
    for path in (url, row, base + "/market", base + "/records", base + "/record-summary"):
        assert client.get(path).status_code == 404
    assert client.delete(row).status_code == 404
    assert client.patch(row, {"amount": "4.00"}, format="json").status_code == 404
    assert add(book, "note").status_code == 404
