from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand

from ai_services import synthetic


class Command(BaseCommand):
    help = "Create SYNTHETIC datasets (for pipeline testing / demos only) in the datasets/ folder."

    def add_arguments(self, parser):
        parser.add_argument("--out", default=str(Path(settings.PROJECT_ROOT) / "datasets"))
        parser.add_argument("--seed", type=int, default=42)

    def handle(self, *args, **opts):
        out = Path(opts["out"])
        (out / "bookings").mkdir(parents=True, exist_ok=True)
        (out / "reviews").mkdir(parents=True, exist_ok=True)
        b = synthetic.synthetic_bookings(seed=opts["seed"])
        b.to_csv(out / "bookings" / "synthetic_bookings.csv", index=False)
        r = synthetic.synthetic_reviews(seed=opts["seed"])
        r.to_csv(out / "reviews" / "synthetic_reviews.csv", index=False)
        self.stdout.write(self.style.SUCCESS(
            f"Wrote {len(b)} synthetic bookings and {len(r)} synthetic reviews to {out}. "
            "These are SYNTHETIC - do not report their metrics as real performance."))
