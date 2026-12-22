import pandas as pd
from django.core.management.base import BaseCommand, CommandError

from ai_services import sentiment


class Command(BaseCommand):
    help = "Train and evaluate the review sentiment classifier from a CSV."

    def add_arguments(self, parser):
        parser.add_argument("--csv", required=True)
        parser.add_argument("--text-col", default="text")
        parser.add_argument("--label-col", default="label", help="Column with POSITIVE/NEGATIVE/NEUTRAL.")
        parser.add_argument("--rating-col", default=None,
                            help="Use star ratings instead of labels: 1-2 negative, 3 neutral, 4-5 positive "
                                 "(a weak labelling rule - document it in your report).")
        parser.add_argument("--data-source", choices=["real", "synthetic"], required=True)

    def handle(self, *args, **o):
        try:
            df = pd.read_csv(o["csv"])
            df = df.dropna(subset=[o["text_col"]])
            if o["rating_col"]:
                df = df.dropna(subset=[o["rating_col"]])
                labels = df[o["rating_col"]].astype(float).apply(
                    lambda r: "NEGATIVE" if r <= 2 else ("NEUTRAL" if r < 4 else "POSITIVE"))
            else:
                labels = df[o["label_col"]]
            texts = df[o["text_col"]].astype(str).tolist()
            model, metrics = sentiment.train_and_evaluate(texts, labels.tolist(), data_source=o["data_source"])
        except (OSError, KeyError, ValueError) as exc:
            raise CommandError(str(exc))
        sentiment.save(model, metrics)
        self.stdout.write(self.style.SUCCESS("Sentiment model trained and saved."))
        self.stdout.write(f"  accuracy={metrics['accuracy']} macro_f1={metrics['macro_f1']} "
                          f"baseline_accuracy={metrics['baseline_majority_accuracy']}")
        if "warning" in metrics:
            self.stdout.write(self.style.WARNING(metrics["warning"]))
