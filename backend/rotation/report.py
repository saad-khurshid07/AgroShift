"""A fixed A4 English comparison drawn only from the requested saved baseline."""
from io import BytesIO

from django.http import HttpResponse
from drf_spectacular.utils import extend_schema
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen.canvas import Canvas
from rest_framework.response import Response
from rest_framework.views import APIView

from .views import owned_run

GREEN, SAND, INK = "#1F3D2B", "#E8DCC4", "#25382E"
NAMES = {"current": "Current", "water_saver": "Water-saving", "soil_builder": "Soil-building"}


def number(value):
    return "Unavailable" if value is None else f"{value:,.1f}"


def generate(run):
    """Use bounded, catalog-based strings and include missing-evidence states."""
    out = BytesIO()
    pdf = Canvas(out, pagesize=A4)
    pdf.setTitle("AgroShift | Four-year rotation comparison")
    width, height = A4

    def band(top, size, color, inset=0):
        pdf.setFillColor(HexColor(color))
        pdf.rect(inset, height - top - size, width - 2 * inset, size, stroke=0, fill=1)

    def line(top, text, size=10, font="Helvetica", color=INK, x=36, available=523):
        size = min(size, size * available / max(1, pdf.stringWidth(text, font, size)))
        pdf.setFillColor(HexColor(color))
        pdf.setFont(font, size)
        pdf.drawString(x, height - top, text)

    result = run.results
    source = result.get("provenance", {})
    trace = result.get("trace", {})
    band(0, 107, GREEN)
    from .views import archive_reason
    if archive_reason(run):
        line(28, 'ARCHIVED BASELINE', 10, 'Helvetica-Bold', SAND, x=420, available=140)
    line(28, "AGROSHIFT    /    FIELD " + str(run.field_id)[:8].upper(), 10, "Helvetica-Bold", SAND)
    line(64, "Four-year rotation comparison", 27, "Times-Roman", "#FFFFFF")
    line(88, f"Run {run.pk}    /    {run.created_at:%Y-%m-%d}    /    {run.engine_version}", 9, color=SAND)
    line(132, f"NASA POWER    {source.get('date_start', '?')} to {source.get('date_end', '?')}    |    "
         f"Coverage: {source.get('confidence', 'unknown')}    |    Cycle cap: {number(run.inputs.get('cycle_water_cap_mm'))} mm",
         10, "Helvetica-Bold")
    line(150, "Scores use common priorities. Demand is catalog crop water demand, not an irrigation instruction.")
    line(168, "Priorities: " + (", ".join(run.inputs.get("priorities", [])) or "default") +
         "    |    Starting season: " + run.inputs.get("start_season", "unknown").title() + "    |    Alternating Rabi and Kharif")
    for index, variant in enumerate(result.get("variants", [])[:3]):
        y = 189 + index * 127
        band(y, 115, "#F7F2E7" if index != 1 else "#E6EDDF", 24)
        line(y+23, NAMES[variant["kind"]], 16, "Times-Bold", GREEN)
        if variant.get("status") != "ready":
            line(y+52, "Unavailable - " + (variant.get("reason") or "insufficient evidence").replace("_", " "))
            continue
        line(y+22, f"Score {number(variant.get('score'))} / 100     |     Demand {number(variant.get('cycle_water_demand_mm'))} mm",
             10, "Helvetica-Bold", x=284, available=270)
        sequence = [slug.replace("_", " ").title() for slug in variant["crops"]]
        line(y+45, "     /     ".join(" + ".join(sequence[i:i+2]) for i in range(0, len(sequence), 2)), 11, "Helvetica-Bold")
        line(y+65, "Points    " + "     ".join(f"{key} {number(val)}" for key, val in variant["contributions"].items()), 9)
        issues = sorted({code.replace("_", " ") for row in variant["constraint_violations"] for code in row["codes"]})
        line(y+84, "Constraints: " + (", ".join(issues) if issues else "passed"), 10, "Helvetica-Bold",
             "#803D1D" if issues else GREEN)
        risks = variant.get("historical_risks", {})
        hazards = sorted({row["hazard"].replace("_", " ") for row in risks.get("items", [])})
        line(y+102, "Historical tree flags: " + (", ".join(hazards) or "none recorded") +
             (" (partial evidence)" if risks.get("missing_inputs") else ""), 9)

    line(599, "Evidence behind the comparison", 17, "Times-Bold", GREEN)
    neighbors = trace.get("knn", {}).get("neighbors", [])
    line(621, "Nearest seasons (year / distance)    " + ("     ".join(
        f"{n['season_start_year']} / {n['distance']:.2f}" for n in neighbors) or "Unavailable"))
    groups = trace.get("kmeans", {}).get("groups", [])
    line(641, "K-Means rainfall centroids    " + ("     ".join(
        f"{g.get('label') or 'ambiguous'} {number(g['centroid']['rain_mm'])} mm" for g in groups) or "Unavailable"))
    line(661, f"Breadth-first search found {trace.get('bfs', {}).get('valid', 'unknown')} valid sequences. "
         "Heap ranking uses goal-specific scores.")
    for i, key in enumerate(("water_saver", "soil_builder")):
        ga = trace.get("genetic", {}).get(key, {})
        line(681 + i*18, f"{NAMES[key]}    |    Best ranked: {number(ga.get('exhaustive_best'))}    |    "
             f"Genetic search gap: {number(ga.get('gap_to_exhaustive'))}")
    line(727, "Historical risk describes past exposure. It cannot predict future yield or guarantee a safe season.")
    line(746, f"NASA data retrieved {source.get('fetched_at', 'unknown')}    |    Soil basis: {result.get('soil_basis', 'unknown')}", 9)
    band(772, 70, SAND)
    line(802, "Check these results with a local agricultural expert.", 13, "Times-Bold")
    line(820, "AgroShift    /    Historical baseline    /    1 of 1", 9)
    pdf.showPage()
    pdf.save()
    return out.getvalue()


class Report(APIView):
    @extend_schema(responses={(200, "application/pdf"): bytes})
    def get(self, request, pk):
        run = owned_run(request.user, pk)
        if run.baseline_id or run.state not in ("ready", "partial") or not run.results.get("variants"):
            return Response({"code": "completed_baseline_required"}, status=409)
        return HttpResponse(generate(run), content_type="application/pdf", headers={
            "Content-Disposition": f'attachment; filename="AgroShift-{run.pk}.pdf"', "Cache-Control": "private, no-store"})
