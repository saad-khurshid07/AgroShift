"""Generate Django fixtures from the versioned catalog."""
import json
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from farms.models import Crop, PlanTemplate

SEEDS = Path(__file__).resolve().parents[4] / "data" / "seeds" / "v1"


class Command(BaseCommand):
    help = "Serialize the canonical Phase 0 crop catalog and templates as a Django fixture."

    def handle(self, *args, **options):
        crops = json.loads((SEEDS / "crops.json").read_text(encoding="utf-8"))
        plans = json.loads((SEEDS / "templates.json").read_text(encoding="utf-8"))
        slugs = {crop["slug"] for crop in crops}
        keys = {plan["key"] for plan in plans}
        if len(slugs) != len(crops) or len(keys) != len(plans):
            raise CommandError("Duplicate canonical crop or template ID.")
        if any(step["crop_slug"] not in slugs for plan in plans for step in plan["steps"]):
            raise CommandError("Template references an unknown crop.")
        fixture = [{"model": Crop._meta.label_lower, "pk": crop["slug"],
                    "fields": {"catalog": crop}} for crop in crops]
        fixture.extend({"model": PlanTemplate._meta.label_lower, "pk": plan["key"],
                        "fields": {"cycle_years": plan["cycle_years"], "steps": plan["steps"]}}
                       for plan in plans)
        self.stdout.write(json.dumps(fixture, ensure_ascii=False, indent=2))
