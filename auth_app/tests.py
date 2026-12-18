"""Check account validation and the token API responses."""

from django.contrib.auth import get_user_model
from django.test import override_settings
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

User = get_user_model()
FAST_HASHER = ["django.contrib.auth.hashers.MD5PasswordHasher"]


@override_settings(PASSWORD_HASHERS=FAST_HASHER)
class AccountsTests(APITestCase):
    """Exercise registration, validation and token login."""

    password = "Learning-API-42"

    def registration(self, **changes):
        """Submit registration data with optional field changes."""
        data = {
            "fullname": "Example Tester",
            "email": "Tester@example.test",
            "password": self.password,
            "repeated_password": self.password,
        }
        data.update(changes)
        return self.client.post("/api/registration/", data, format="json")

    def login(self, email="tester@example.test", password=None):
        """Submit login credentials to the API."""
        data = {"email": email, "password": password or self.password}
        return self.client.post("/api/login/", data, format="json")

    def test_registration_creates_a_user_and_returns_a_token(self):
        """Check that registration stores a user and returns a token."""
        response = self.registration()
        self.assertEqual(response.status_code, 201)
        self.assertEqual(
            set(response.json()), {"token", "fullname", "email", "user_id"}
        )
        user = User.objects.get(email="tester@example.test")
        self.assertEqual(response.data["user_id"], user.pk)
        self.assertEqual(response.data["fullname"], "Example Tester")
        self.assertTrue(user.check_password(self.password))
        self.assertEqual(
            response.data["token"], Token.objects.get(user=user).key
        )

    def test_registration_checks_missing_and_invalid_fields(self):
        """Reject incomplete or invalid registration data."""
        response = self.client.post("/api/registration/", {}, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.registration(email="incorrect").status_code, 400)
        self.assertEqual(self.registration(fullname=" ").status_code, 400)
        self.assertFalse(User.objects.exists())

    def test_mismatched_passwords_do_not_create_a_user(self):
        """Reject mismatched passwords without creating an account."""
        response = self.registration(repeated_password="Different-42")
        self.assertEqual(response.status_code, 400)
        self.assertIn("repeated_password", response.data)
        self.assertFalse(User.objects.exists())

    def test_duplicate_email_is_case_insensitive(self):
        """Reject duplicate emails regardless of letter case."""
        self.assertEqual(self.registration().status_code, 201)
        self.assertEqual(
            self.registration(email="TESTER@EXAMPLE.TEST").status_code, 400
        )
        self.assertEqual(User.objects.count(), 1)

    def test_username_collision_is_handled_as_a_validation_error(self):
        """Return a validation error for an existing username."""
        User.objects.create_user(
            username="tester@example.test", email="other@example.test"
        )
        self.assertEqual(self.registration().status_code, 400)
        self.assertEqual(User.objects.count(), 1)

    def test_login_returns_the_existing_token(self):
        """Reuse the token issued at registration."""
        registered = self.registration()
        response = self.login(email="TESTER@EXAMPLE.TEST")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), registered.json())

    def test_login_also_accepts_an_account_created_in_admin(self):
        """Authenticate an admin-created user by email."""
        user = User.objects.create_user(
            username="staff-name",
            email="tester@example.test",
            password=self.password,
            first_name="Admin",
        )
        response = self.login()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["user_id"], user.pk)

    def test_bad_credentials_and_inactive_accounts_return_400(self):
        """Reject invalid credentials and inactive users."""
        self.assertEqual(self.login().status_code, 400)
        self.registration()
        self.assertEqual(self.login(password="incorrect").status_code, 400)
        User.objects.update(is_active=False)
        self.assertEqual(self.login().status_code, 400)
