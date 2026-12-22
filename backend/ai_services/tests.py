import tempfile
from types import SimpleNamespace
from unittest import mock

import pandas as pd
from django.test import TestCase, override_settings

from accounts.models import User
from ai_services import chatbot, recommender, revenue, sentiment, synthetic
from core.testing import client_for, days, make_hotel, make_user
from reservations import services as rs
from reservations.models import Reservation


class RecommenderTests(TestCase):
    def setUp(self):
        self.h = make_hotel()
        self.user = make_user("alice")

    def test_unavailable_rooms_never_recommended(self):  # AC-009
        for room in (self.h["r101"], self.h["r102"]):  # both Standard rooms booked
            rs.create_reservation(user=self.user, room=room, check_in=days(5), check_out=days(7), guests=1)
        out = recommender.recommend(check_in=days(5), check_out=days(7), guests=2)
        self.assertEqual({r["category"] for r in out}, {"Deluxe"})

    def test_budget_and_facility_ranking(self):
        out = recommender.recommend(check_in=days(5), check_out=days(7), guests=2, budget=3500,
                                    facilities=["wifi", "ac"], user=self.user)
        self.assertEqual(out[0]["category"], "Standard")
        self.assertGreater(out[0]["score"], out[1]["score"])

    def test_room_type_match_wins(self):
        out = recommender.recommend(check_in=days(5), check_out=days(7), guests=2, room_type="Deluxe")
        self.assertEqual(out[0]["category"], "Deluxe")

    def test_capacity_filter(self):
        out = recommender.recommend(check_in=days(5), check_out=days(7), guests=3)
        self.assertEqual({r["category"] for r in out}, {"Deluxe"})

    def test_one_result_per_category_with_explanations(self):  # AI-012
        out = recommender.recommend(check_in=days(5), check_out=days(7), guests=1, budget=4000)
        self.assertEqual(len(out), 2)
        self.assertTrue(all(r["reasons"] and r["availability_verified"] for r in out))

    def test_history_preference_boosts_category(self):
        rs.create_reservation(user=self.user, room=self.h["r201"], check_in=days(30), check_out=days(31), guests=1)
        out = recommender.recommend(check_in=days(5), check_out=days(7), guests=1, user=self.user)
        self.assertEqual(out[0]["category"], "Deluxe")

    def test_recommend_endpoint(self):
        res = client_for(self.user).post("/api/ai/recommend/", {
            "check_in": str(days(5)), "check_out": str(days(7)), "guests": 2, "budget": 4000}, format="json")
        self.assertEqual(res.status_code, 200)
        self.assertTrue(res.data["results"])
        bad = client_for(self.user).post("/api/ai/recommend/", {"check_in": "x", "check_out": "y"}, format="json")
        self.assertEqual(bad.status_code, 400)
        zero_budget = client_for(self.user).post("/api/ai/recommend/", {
            "check_in": str(days(5)), "check_out": str(days(7)), "guests": 2, "budget": 0}, format="json")
        self.assertEqual(zero_budget.status_code, 400)

    def test_non_positive_budget_score_does_not_crash(self):
        self.assertEqual(recommender._budget_score(3000, 0), 0.0)
        self.assertEqual(recommender._budget_score(3000, -100), 0.0)


@override_settings(OPENAI_API_KEY="")
class ChatbotRuleBasedTests(TestCase):
    def setUp(self):
        self.h = make_hotel()
        self.user = make_user("alice")

    def ask(self, text):
        return chatbot.handle_message(self.user, text)

    def test_availability_answer_comes_from_server(self):
        out = self.ask(f"Is a room available from {days(5)} to {days(7)} for 2 guests?")
        self.assertEqual(out["mode"], "rule_based")
        self.assertIn("Standard", out["reply"])
        self.assertIn("Deluxe", out["reply"])

    def test_chatbot_cannot_invent_availability(self):  # SRS test: chatbot cannot invent room availability
        for room in (self.h["r101"], self.h["r102"]):
            rs.create_reservation(user=self.user, room=room, check_in=days(5), check_out=days(7), guests=1)
        out = self.ask(f"Is a standard room available from {days(5)} to {days(7)} for 2 guests?")
        self.assertNotIn("Standard", out["reply"])
        self.assertIn("Deluxe", out["reply"])

    def test_proposal_matches_requested_room_type(self):
        out = self.ask(f"Is a deluxe room free from {days(5)} to {days(7)} for 2 guests?")
        self.assertEqual(out["proposal"]["category"], "Deluxe")
        self.assertIn("Deluxe room", out["reply"])

    def test_no_proposal_when_requested_room_type_is_full(self):
        for room in (self.h["r101"], self.h["r102"]):
            rs.create_reservation(user=self.user, room=room, check_in=days(5), check_out=days(7), guests=1)
        out = self.ask(f"Is a standard room available from {days(5)} to {days(7)} for 2 guests?")
        self.assertIsNone(out["proposal"])  # must not silently offer a Deluxe instead
        self.assertIn("not free", out["reply"])

    def test_chatbot_never_creates_reservation(self):  # AI-005
        before = Reservation.objects.count()
        out = self.ask(f"Please book a room from {days(5)} to {days(7)} for 2 guests")
        self.assertEqual(Reservation.objects.count(), before)
        self.assertEqual(out["proposal"]["status"], "needs_customer_confirmation")

    def test_proposal_for_unavailable_room_is_refused(self):
        rs.create_reservation(user=self.user, room=self.h["r101"], check_in=days(5), check_out=days(7), guests=1)
        res = chatbot.run_tool("propose_booking", self.user, {
            "room_id": self.h["r101"].id, "check_in": str(days(5)), "check_out": str(days(7)), "guests": 1})
        self.assertFalse(res["ok"])

    def test_missing_dates_prompts_user(self):
        self.assertIn("dates", self.ask("do you have a room available?")["reply"].lower())

    def test_invalid_dates_handled(self):
        out = self.ask("rooms available from 2020-01-05 to 2020-01-02 for 2 guests")
        self.assertIn("couldn't", out["reply"])

    def test_hotel_info_and_categories(self):
        self.assertIn("14:00", self.ask("What is the check-in time?")["reply"])
        self.assertIn("Deluxe", self.ask("What room categories and prices do you have?")["reply"])

    def test_unknown_tool_and_bad_args(self):  # NFR-006
        self.assertIn("error", chatbot.run_tool("run_sql", self.user, {"query": "DROP TABLE x"}))
        self.assertIn("error", chatbot.run_tool("propose_booking", self.user, {"room_id": "abc"}))

    def test_empty_message(self):
        self.assertEqual(chatbot.handle_message(self.user, "   ")["mode"], "none")
        self.assertEqual(chatbot.handle_message(self.user, 12345)["mode"], "none")

    def test_propose_booking_rejects_zero_guests(self):
        res = chatbot.run_tool("propose_booking", self.user, {
            "room_id": self.h["r101"].id, "check_in": str(days(5)), "check_out": str(days(7)), "guests": 0})
        self.assertFalse(res["ok"])
        self.assertIn("error", chatbot.run_tool("search_available_rooms", self.user, {
            "check_in": str(days(5)), "check_out": str(days(7)), "guests": 0}))
        self.assertIn("error", chatbot.run_tool("recommend_rooms", self.user, {
            "check_in": str(days(5)), "check_out": str(days(7)), "guests": 0}))

    def test_word_containing_pay_does_not_trigger_payment_policy(self):
        out = self.ask("Can you display room categories?")
        self.assertIn("Standard", out["reply"])
        self.assertNotIn("front desk", out["reply"])

    def test_chat_endpoint_requires_login_and_works(self):
        from rest_framework.test import APIClient
        self.assertEqual(APIClient().post("/api/ai/chat/", {"message": "hi"}, format="json").status_code, 401)
        res = client_for(self.user).post("/api/ai/chat/", {"message": "hi"}, format="json")
        self.assertEqual(res.status_code, 200)
        self.assertIn("reply", res.data)


def _fake_openai(responses):
    """Build a fake client whose chat.completions.create returns the queued messages in order."""
    queue = list(responses)

    def create(**kwargs):
        return SimpleNamespace(choices=[SimpleNamespace(message=queue.pop(0))])
    return SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))


@override_settings(OPENAI_API_KEY="test-key")
class ChatbotLLMPathTests(TestCase):
    """The OpenAI path is tested with a FAKE client. It has not been run against the real API."""

    def setUp(self):
        self.h = make_hotel()
        self.user = make_user("alice")

    def test_llm_tool_loop_returns_proposal(self):
        tc = SimpleNamespace(id="1", function=SimpleNamespace(
            name="propose_booking",
            arguments=f'{{"room_id": {self.h["r101"].id}, "check_in": "{days(5)}", "check_out": "{days(6)}", "guests": 1}}'))
        fake = _fake_openai([SimpleNamespace(content=None, tool_calls=[tc]),
                             SimpleNamespace(content="Press Confirm to book.", tool_calls=None)])
        with mock.patch.object(chatbot, "get_client", return_value=fake):
            out = chatbot.handle_message(self.user, "book 101 please")
        self.assertEqual(out["mode"], "llm")
        self.assertEqual(out["proposal"]["room_id"], self.h["r101"].id)
        self.assertEqual(Reservation.objects.count(), 0)

    def test_hallucinated_tool_is_blocked(self):
        tc = SimpleNamespace(id="1", function=SimpleNamespace(name="delete_all", arguments="{}"))
        fake = _fake_openai([SimpleNamespace(content=None, tool_calls=[tc]),
                             SimpleNamespace(content="Sorry.", tool_calls=None)])
        with mock.patch.object(chatbot, "get_client", return_value=fake):
            out = chatbot.handle_message(self.user, "x")
        self.assertEqual(out["mode"], "llm")

    def test_provider_failure_falls_back(self):  # AI-006, AC-013
        with mock.patch.object(chatbot, "get_client", side_effect=RuntimeError("network down")):
            out = chatbot.handle_message(self.user, "What is the check-in time?")
        self.assertEqual(out["mode"], "fallback")
        self.assertIn("14:00", out["reply"])


@override_settings(ML_MODELS_DIR=tempfile.mkdtemp())
class SentimentTests(TestCase):
    def test_empty_text_safe(self):
        for t in ("", "   ", None):
            self.assertEqual(sentiment.classify_text(t)["label"], "UNCLASSIFIED")

    def test_missing_model_safe(self):
        self.assertEqual(sentiment.classify_text("great hotel")["label"], "UNCLASSIFIED")

    def test_train_save_load_predict_on_synthetic(self):  # AC-011 (pipeline check only)
        df = synthetic.synthetic_reviews(n=450, seed=1)
        model, metrics = sentiment.train_and_evaluate(df["text"].tolist(), df["label"].tolist(),
                                                      data_source="synthetic")
        sentiment.save(model, metrics)
        self.assertIn("warning", metrics)
        self.assertEqual(set(metrics["per_class"]), {"NEGATIVE", "NEUTRAL", "POSITIVE"})
        self.assertIn(sentiment.classify_text("The staff were rude and the room was dirty")["label"],
                      {"NEGATIVE", "NEUTRAL", "POSITIVE"})
        self.assertEqual(sentiment.classify_text("The staff were rude and the room was dirty")["label"], "NEGATIVE")
        self.assertIsNotNone(sentiment.load_metrics())

    def test_unknown_labels_rejected(self):
        with self.assertRaises(ValueError):
            sentiment.train_and_evaluate(["a", "b", "c", "d"], ["good", "bad", "good", "bad"], data_source="real")

    def test_summary_endpoint_permissions(self):
        self.assertEqual(client_for(make_user("c1")).get("/api/ai/sentiment/summary/").status_code, 403)
        self.assertEqual(client_for(make_user("m1", User.Role.MANAGER)).get("/api/ai/sentiment/summary/").status_code, 200)


@override_settings(ML_MODELS_DIR=tempfile.mkdtemp())
class RevenueTests(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        df = synthetic.synthetic_bookings(seed=3, start="2016-01-01", end="2016-12-31")
        cls.series = revenue.daily_revenue_from_bookings(df)

    def test_daily_series_is_continuous_and_excludes_cancellations(self):
        df = pd.DataFrame({"hotel": ["A", "A"], "is_canceled": [0, 1], "arrival_date_year": [2016, 2016],
                           "arrival_date_month": ["March", "March"], "arrival_date_day_of_month": [1, 1],
                           "stays_in_weekend_nights": [1, 1], "stays_in_week_nights": [1, 1], "adr": [100.0, 999.0]})
        s = revenue.daily_revenue_from_bookings(df)
        self.assertEqual(float(s.iloc[0]), 200.0)

    def test_missing_columns_rejected(self):
        with self.assertRaises(ValueError):
            revenue.daily_revenue_from_bookings(pd.DataFrame({"adr": [1]}))

    def test_train_evaluate_save_forecast(self):  # AC-010 (pipeline check only)
        artifact, metrics = revenue.train_and_evaluate(self.series, data_source="synthetic")
        revenue.save(artifact, metrics)
        for key in ("baseline_same_weekday_last_week", "linear_regression", "random_forest"):
            self.assertEqual(set(metrics["test_results"][key]) - {"MAPE_percent_nonzero_days"}, {"MAE", "RMSE", "R2"})
        self.assertIn("warning", metrics)
        loaded = revenue.load_artifact()  # "Revenue model can load its saved model"
        out = revenue.forecast(loaded, 14)
        self.assertEqual(len(out), 14)
        self.assertTrue(all(p["predicted_revenue"] >= 0 for p in out))
        self.assertEqual(out[0]["date"], str(pd.Timestamp(loaded["last_date"]).date() + pd.Timedelta(days=1)))

    def test_chronological_split_has_no_overlap(self):
        X, y = revenue.make_feature_frame(self.series)
        cut = int(len(X) * 0.8)
        self.assertLess(X.index[:cut].max(), X.index[cut:].min())

    def test_features_use_only_past_data(self):
        X, y = revenue.make_feature_frame(self.series)
        d = X.index[40]
        self.assertAlmostEqual(X.loc[d, "lag_7"], self.series.loc[d - pd.Timedelta(days=7)])

    def test_too_little_data_rejected(self):
        with self.assertRaises(ValueError):
            revenue.train_and_evaluate(self.series.iloc[:50], data_source="synthetic")

    def test_endpoint_permissions_and_missing_model(self):
        self.assertEqual(client_for(make_user("c1")).get("/api/ai/revenue/forecast/").status_code, 403)
        mgr = client_for(make_user("m1", User.Role.MANAGER))
        with override_settings(ML_MODELS_DIR=tempfile.mkdtemp()):
            self.assertEqual(mgr.get("/api/ai/revenue/forecast/").status_code, 503)

    def test_endpoint_with_model(self):
        artifact, metrics = revenue.train_and_evaluate(self.series, data_source="synthetic")
        revenue.save(artifact, metrics)
        mgr = client_for(make_user("m1", User.Role.MANAGER))
        res = mgr.get("/api/ai/revenue/forecast/?days=7")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(len(res.data["forecast"]), 7)
        self.assertEqual(res.data["data_source"], "synthetic")
        self.assertEqual(mgr.get("/api/ai/revenue/forecast/?days=99").status_code, 400)
