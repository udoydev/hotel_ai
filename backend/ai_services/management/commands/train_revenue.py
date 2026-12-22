import pandas as pd
from django.core.management.base import BaseCommand, CommandError

from ai_services import revenue


class Command(BaseCommand):
    help = "Train and evaluate the daily-revenue forecasting models from a bookings CSV."

    def add_arguments(self, parser):
        parser.add_argument("--csv", required=True, help="Bookings CSV (Hotel Booking Demand layout).")
        parser.add_argument("--hotel", default=None, help='Optional filter, e.g. "City Hotel" or "Resort Hotel".')
        parser.add_argument("--data-source", choices=["real", "synthetic"], required=True,
                            help="Be honest: 'real' only for genuine hotel data.")

    def handle(self, *args, **o):
        try:
            df = pd.read_csv(o["csv"])
            series = revenue.daily_revenue_from_bookings(df, hotel=o["hotel"])
            artifact, metrics = revenue.train_and_evaluate(series, data_source=o["data_source"],
                                                           source_name=str(o["csv"]))
        except (OSError, ValueError) as exc:
            raise CommandError(str(exc))
        revenue.save(artifact, metrics)
        self.stdout.write(self.style.SUCCESS("Model trained and saved."))
        for name, scores in metrics["test_results"].items():
            self.stdout.write(f"  {name}: {scores}")
        self.stdout.write(f"Selected: {metrics['selected_model']} "
                          f"(beats baseline on RMSE: {metrics['selected_beats_baseline_on_RMSE']})")
        if "warning" in metrics:
            self.stdout.write(self.style.WARNING(metrics["warning"]))
