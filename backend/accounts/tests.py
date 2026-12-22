from django.test import TestCase
from rest_framework.test import APIClient

from accounts.models import User
from core.testing import PASSWORD, client_for, make_user


class AuthTests(TestCase):
    def test_register_forces_customer_role(self):  # FR-001, NFR-003
        res = APIClient().post("/api/auth/register/", {
            "username": "eve", "password": PASSWORD, "email": "e@example.test", "role": "ADMIN"}, format="json")
        self.assertEqual(res.status_code, 201)
        self.assertEqual(User.objects.get(username="eve").role, User.Role.CUSTOMER)

    def test_weak_password_rejected(self):  # NFR-001
        res = APIClient().post("/api/auth/register/", {"username": "bob", "password": "12345678"}, format="json")
        self.assertEqual(res.status_code, 400)

    def test_password_is_hashed(self):
        u = make_user("alice")
        self.assertNotEqual(u.password, PASSWORD)
        self.assertTrue(u.password.startswith(("pbkdf2_", "argon2", "bcrypt")))

    def test_login_returns_tokens(self):  # AC-001
        make_user("alice")
        res = APIClient().post("/api/auth/login/", {"username": "alice", "password": PASSWORD}, format="json")
        self.assertEqual(res.status_code, 200)
        self.assertIn("access", res.data)

    def test_wrong_password_rejected(self):
        make_user("alice")
        res = APIClient().post("/api/auth/login/", {"username": "alice", "password": "nope"}, format="json")
        self.assertEqual(res.status_code, 401)

    def test_protected_endpoint_requires_token(self):  # AC-002
        for url in ("/api/reservations/", "/api/rooms/", "/api/auth/me/", "/api/analytics/dashboard/"):
            self.assertEqual(APIClient().get(url).status_code, 401, url)

    def test_only_admin_manages_users(self):
        cust, admin = make_user("c1"), make_user("a1", User.Role.ADMIN)
        self.assertEqual(client_for(cust).get("/api/users/").status_code, 403)
        self.assertEqual(client_for(admin).get("/api/users/").status_code, 200)

    def test_admin_user_create_rejects_weak_password_with_400(self):
        admin = make_user("a1", User.Role.ADMIN)
        res = client_for(admin).post("/api/users/", {
            "username": "staff1", "email": "s@example.test", "password": "12345678", "role": "RECEPTIONIST"},
            format="json")
        self.assertEqual(res.status_code, 400)
        res = client_for(admin).post("/api/users/", {
            "username": "uniqueuser", "email": "u@example.test", "password": "uniqueuser", "role": "RECEPTIONIST"},
            format="json")
        self.assertEqual(res.status_code, 400)

    def test_preferences_must_be_object(self):
        cust = make_user("c1")
        self.assertEqual(client_for(cust).patch("/api/auth/me/", {"preferences": ["Deluxe"]}, format="json").status_code, 400)
        self.assertEqual(client_for(cust).patch("/api/auth/me/", {"preferences": {"room_type": "Deluxe"}}, format="json").status_code, 200)

    def test_customer_cannot_escalate_role_via_profile(self):
        cust = make_user("c1")
        client_for(cust).patch("/api/auth/me/", {"role": "ADMIN"}, format="json")
        cust.refresh_from_db()
        self.assertEqual(cust.role, User.Role.CUSTOMER)

    def test_customer_cannot_open_dashboard(self):
        self.assertEqual(client_for(make_user("c1")).get("/api/analytics/dashboard/").status_code, 403)


class CustomerLookupTests(TestCase):
    def test_staff_can_search_customers_but_customers_cannot(self):
        make_user("alice")
        rec = make_user("rita", User.Role.RECEPTIONIST)
        res = client_for(rec).get("/api/customers/?search=ali")
        self.assertEqual([c["username"] for c in res.data], ["alice"])
        self.assertNotIn("email", res.data[0])
        self.assertEqual(client_for(make_user("bob")).get("/api/customers/").status_code, 403)
