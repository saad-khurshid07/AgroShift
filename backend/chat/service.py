"""Project field evidence into bounded facts and render validated selections."""
import requests
from django.utils import timezone

from rotation.algorithms.catalog import crops
from rotation.models import RotationRun
from rotation.views import forecast_response, linked_snapshot

from . import provider
from .scope import classify, HELP, REDIRECT, BLOCK
from .language import phrase, restricted


def evidence(thread):
    field = thread.field
    facts = {}

    def add(key, value, source, confidence, period, ref=None):
        if value is not None and value != "":
            facts[key] = dict(value=str(value), source=source, confidence=confidence,
                              period=str(period), ref=str(ref or ""))

    add("area", field.area_acres, "Field", "user", "saved")
    add("water", field.water_access, "Field", "user", "saved")
    add("crops", ", ".join(x for x in field.current_crops if x in crops()), "Field", "user", "saved")
    now = timezone.now()
    soil = linked_snapshot(field, "soilgrids")
    if soil and soil.expires_at > now:
        values = [f"{v['property']} ({v['depth']}) {v['mean']} {v['unit']}"
                  for v in soil.payload["values"] if v["mean"] is not None]
        add("soil", ", ".join(values), "ISRIC SoilGrids", soil.payload["confidence"], soil.fetched_at, soil.pk)

    forecast = forecast_response(field)
    if forecast["status"] != "unavailable":
        summary = [f"{a['date']} · {a['hazard']} ({a['severity']}) · " + ", ".join(a["reasons"])
                   for a in forecast["items"]]
        if summary or forecast["status"] == "ready":
            add("alerts" if summary else "clear", "\n".join(summary) or "—", "Open-Meteo",
                forecast["status"], f"{forecast['start']} – {forecast['end']} · {forecast['fetched_at']}",
                forecast["snapshot_id"])

    history = linked_snapshot(field, "nasa_power")
    if not history or history.expires_at <= now:
        return facts
    data = history.payload
    period = f"{data['date_start']} – {data['date_end']} · {history.fetched_at}"
    add("coverage", ", ".join(f"{k} {v:.1%}" for k, v in data["coverage"].items()),
        "NASA POWER", data["confidence"], period, history.pk)
    run = RotationRun.objects.filter(field=field, historical_snapshot=history, baseline=None,
                                     state__in=["ready", "partial"]).order_by("-created_at").first()
    if not run:
        return facts
    rain = [f"{month} → {row['rain_mm']:.1f}" for month, row in
            sorted(run.results.get("monthly_profile", {}).items(), key=lambda item: int(item[0]))
            if row.get("rain_mm") is not None]
    add("rain", ", ".join(rain), "NASA POWER", data["confidence"], period, run.pk)
    for v in run.results.get("variants", []):
        if v["kind"] != thread.variant or v["status"] != "ready":
            continue
        values = {"rotation": " → ".join(v["crops"]), "score": round(v["score"], 2),
                  "demand": v.get("cycle_water_demand_mm"),
                  "drivers": ", ".join(f"{k} {p:.2f}" for k, p in v["contributions"].items() if p is not None),
                  "warnings": ", ".join(map(str, v["constraint_violations"]))}
        for key, value in values.items():
            add(key, value, "NASA POWER · " + thread.variant, data["confidence"], period, run.pk)
    return facts


def respond(thread, question, lang):
    def result(status, body=None, citations=None):
        return status, (body or phrase(status, lang)) + "\n\n" + phrase("expert", lang), citations or []

    if restricted(question):
        return result("refused")
    topic, allowed = classify(question)
    if topic == "off_topic":
        return result("refused", REDIRECT[lang])
    if topic == "app_help":
        return result("ready", HELP[lang])
    if not allowed:
        return result("missing")
    facts = evidence(thread)
    if any(restricted(f["value"]) or BLOCK.search(f["value"].casefold()) for f in facts.values()):
        return result("refused", REDIRECT[lang])
    recent = thread.messages.filter(status="ready").order_by("-id")[:4]
    context = {"language": lang, "question": question, "selected_plan": thread.variant,
               "history": list(reversed([{"question": m.question, "topics": [c["id"] for c in m.citations]}
                                          for m in recent if classify(m.question)[0] == "on_topic"])),
               "facts": {k: {"label": phrase(k, "en"), **{a: b for a, b in v.items() if a != "ref"}}
                         for k, v in facts.items() if k in allowed}}
    try:
        ids = provider.select_facts(context)
    except provider.ProviderFailure as exc:
        return result("error", phrase(str(exc), lang))
    except (requests.RequestException, ValueError, KeyError, IndexError, TypeError):
        return result("error")
    if ids is None:
        return result("offline")
    if (not isinstance(ids, list) or len(ids) > 4 or any(not isinstance(k, str) or k not in facts for k in ids)
            or len(set(ids)) != len(ids)):
        return result("error")
    if not ids:
        return result("missing")
    if not set(ids) <= allowed:
        return result('refused', REDIRECT[lang])
    if "warnings" in facts and "warnings" not in ids and set(ids) & {"rotation", "score", "drivers", "demand"}:
        ids.append("warnings")
    lines = [phrase(k, lang) + (" · " + facts[k]["value"] if k != "clear" else "") for k in ids]
    return result("ready", "\n".join(lines), [{"id": k, **facts[k]} for k in ids])
