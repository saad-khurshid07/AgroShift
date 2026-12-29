"""Run real local DRF requests against three dedicated demo fields. Requires a running worker."""
import os
import sys
import time
from collections import Counter
from datetime import timedelta
from pathlib import Path
from statistics import mean

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
import django
django.setup()

from django.conf import settings
from rest_framework.test import APIClient
from accounts.models import User
from climate.models import Snapshot
from coreui.views import local_now
from farms.models import Farm, Field

# Annual sums of PMD monthly station normals (1981–2010), WMO city IDs 898, 892, 899.
CITIES = {"Faisalabad": ("31.42000", "73.08000", 381.2),
          "Karachi": ("24.86070", "67.00110", 176.0),
          "Multan": ("30.15750", "71.52490", 211.0)}


def request(client, path, body=None):
    url = "/api/v1/" + path
    response = client.get(url) if body is None else client.post(url, body, format="json")
    if response.status_code >= 400:
        raise RuntimeError((path, response.status_code, response.content[:300]))
    if path.endswith(".pdf"):
        assert response.content.startswith(b"%PDF")
        return len(response.content)
    return response.json()


def wait(client, path):
    for _ in range(240):
        row = request(client, path)
        if row["status"] in ("ready", "partial"):
            return row
        if row["status"] == "failed":
            raise RuntimeError(row["results"])
        time.sleep(2)
    raise TimeoutError("Check worker health for " + path)


def verify(client, field, normal):
    base = f"fields/{field.pk}/"
    day = local_now(field).date()
    data = request(client, base + "data")["nasa_power"]
    assert data["status"] == "ready" and "raw_windows" not in data
    payload = Snapshot.objects.get(pk=data["snapshot_id"]).payload
    assert payload["location"] == [str(field.latitude), str(field.longitude)]
    rows, years = payload["daily"], data["periods"]
    assert len(years) == 20 and len(payload["raw_windows"]) == 5
    assert len(rows) == (day.replace(year=day.year, month=1, day=1) -
                         day.replace(year=day.year-20, month=1, day=1)).days
    gaps = Counter()
    for year, totals in data["missing_by_year"].items():
        subset = [r for r in rows if r["date"].startswith(year)]
        assert all(sum(r[k] is None for r in subset) == n for k, n in totals.items())
        gaps.update(totals)
    assert all(r["T2M_MIN"] <= r["T2M"] <= r["T2M_MAX"] and r["PRECTOTCORR"] >= 0 for r in rows)
    rain = mean(v["annual"]["rain_mm"] for v in years.values())
    temp = mean(r["T2M"] for r in rows)
    assert data["crop_months"]["wheat"] and len(data["crop_months"]) == 11
    assert any(m["stress"] is not None for m in data["crop_months"]["wheat"].values())
    assert len(data["monthly_profile"]) == 12 and sum("means" in y["rabi"] for y in years.values()) == 19
    print(field.name, data["date_start"], data["date_end"], len(rows), data["confidence"], dict(gaps))
    print(f"mean {temp:.2f} C, range {min(r['T2M_MIN'] for r in rows)} to {max(r['T2M_MAX'] for r in rows)} C, "
          f"rain {rain:.1f} mm/yr vs station {normal} ({rain/normal-1:+.1%})")
    print("last annual", {k:v for k,v in years[str(day.year-1)]["annual"].items() if k not in ("means","coverage")})
    body = {"current":["cotton","wheat"], "season_water_tiers":["high"]*8, "cycle_water_cap_mm":4800,
            "previous_crop":"mustard", "start_season":"kharif", "priorities":["water"]}
    job = request(client, base+"rotation-runs", body)
    route = "rotation-runs/" + job["id"]
    run = wait(client, route)
    assert not run["archive_reason"]
    r = run["results"]
    assert r["provenance"]["historical_snapshot"] == data["snapshot_id"]
    trace = r["trace"]
    knn = trace["knn"]
    print("KNN through", knn.get("observed_through"), knn.get("reason"),
          [n["season_start_year"] for n in knn["neighbors"]])
    assert len(knn["neighbors"]) == 5
    groups = trace["kmeans"]["groups"]
    assert len(groups)==3 and len(r["historical_months"])==240
    assert r["monthly_profile"] == data["monthly_profile"]
    assert len(r["variants"])==3 and all(len(v["steps"])==8 and v["score"] is not None for v in r["variants"])
    risks = [a for v in r["variants"] for a in v["historical_risks"]["items"]]
    assert risks and all(a["path"] for a in risks)
    for kind in ("water_saver","soil_builder"):
        assert trace["heap"][kind]["top"] and trace["genetic"][kind]["curve"]
    print("dry/normal/wet", [len(g["years"]) for g in groups], "valid", trace["bfs"]["valid"],
          "scores", [round(v["score"],2) for v in r["variants"]], "risk paths",len(risks))
    saved = request(client,base+"saved-plans",{"run_id":run["id"],"kind":"water_saver"})
    assert not saved["archive_reason"] and saved["option"]["crops"]==r["variants"][1]["crops"]
    assert request(client,base+"dashboard")["latest_rotation_run"] == run["id"]
    assert request(client,route+"/report.pdf") > 1000
    shift = request(client,route+"/what-if",{"temperature_delta_c":2,"rainfall_delta_pct":-30})
    stress = wait(client,"rotation-runs/"+shift["id"])["results"]
    assert [v["crops"] for v in stress["variants"]]==[v["crops"] for v in r["variants"]]
    assert len(stress["rain_chart"])==12 and all(abs(x["scenario_mm"]-.7*x["baseline_mm"])<1e-5 for x in stress["rain_chart"])
    assert any(stress["monthly_profile"][m]["et0_mm"]!=v["et0_mm"] for m,v in r["monthly_profile"].items())
    print("What-If deltas", [round(v["delta_score"],2) for v in stress["variants"]])
    forecast = request(client,base+"data-jobs",{"sources":["open_meteo"]})
    wait(client,"jobs/"+forecast["id"])
    days = request(client,base+"dashboard")["forecast"]["days"]
    alerts = request(client,base+"alerts")
    request(client, base+"watering-events", {"watered_on":(day-timedelta(days=3)).isoformat()})
    water = request(client,base+"irrigation")
    print("forecast",len(days),"alerts",alerts["status"],len(alerts["items"]),"irrigation",water["status"],water.get("used_mm"))
    assert water["historical_context"]["rain_mm"] == data["monthly_profile"][str(day.month)]["rain_mm"]
    assert len(days)==7 and alerts["status"]=="ready" and water.get("used_mm") is not None
    print("PASS",route,flush=True)


def main():
    if not settings.DEBUG or settings.DATABASES["default"]["HOST"] not in ("localhost","127.0.0.1"):
        raise SystemExit("Local development database only")
    user = User.objects.get(email="provider-smoke@example.invalid")
    client = APIClient(HTTP_HOST="127.0.0.1")
    client.force_authenticate(user=user)
    farm,_ = Farm.objects.get_or_create(owner=user,name="NASA verification")
    pending = []
    for name,(lat,lon,normal) in CITIES.items():
        field,_ = Field.objects.get_or_create(farm=farm,name=name,latitude=lat,longitude=lon,
            defaults={"water_access":"canal","current_crops":["cotton","wheat"]})
        job = request(client,f"fields/{field.pk}/data-jobs",{"sources":["nasa_power"]})
        pending.append((field,normal,job["id"]))
    failures = []
    for field,normal,job in pending:
        try:
            wait(client,"jobs/"+job)
            verify(client,field,normal)
        except Exception:
            import traceback
            traceback.print_exc()
            failures.append(field.name)
    if failures:
        raise SystemExit("Incomplete: "+", ".join(failures))


if __name__ == "__main__":
    main()
