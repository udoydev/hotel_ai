import tempfile

from django.test import TestCase, override_settings

from core.testing import client_for, make_user
from reviews.models import Review


@override_settings(ML_MODELS_DIR=tempfile.mkdtemp())
class ReviewTests(TestCase):
    def test_empty_review_rejected(self):  # SRS: sentiment handles empty text safely
        c = client_for(make_user("alice"))
        for text in ("", "   "):
            self.assertEqual(c.post("/api/reviews/", {"rating": 4, "text": text}, format="json").status_code, 400)

    def test_review_saved_unclassified_when_no_model(self):  # AC-013: core works without AI
        res = client_for(make_user("alice")).post("/api/reviews/", {"rating": 5, "text": "Lovely stay"}, format="json")
        self.assertEqual(res.status_code, 201)
        self.assertEqual(res.data["sentiment"], "UNCLASSIFIED")

    def test_rating_range_enforced(self):
        c = client_for(make_user("alice"))
        self.assertEqual(c.post("/api/reviews/", {"rating": 9, "text": "x"}, format="json").status_code, 400)

    def test_customer_sees_only_own_reviews(self):
        a, b = make_user("alice"), make_user("bob")
        Review.objects.create(user=a, rating=5, text="a")
        Review.objects.create(user=b, rating=1, text="b")
        self.assertEqual(len(client_for(a).get("/api/reviews/").data), 1)
