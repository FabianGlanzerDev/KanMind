"""Test anonymous access, frontend CORS, Django admin and demo fixtures."""

from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings
from rest_framework.test import APITestCase

from kanban_app.management.commands.seed_demo import (
    BOARD_TITLE,
    GUEST_EMAIL,
    GUEST_PASSWORD,
    REVIEWER_EMAIL,
)
from kanban_app.models import Board, Comment, Task

User = get_user_model()
FAST_HASHER = ["django.contrib.auth.hashers.MD5PasswordHasher"]
PROTECTED_ROUTES = {
    "get": [
        "boards/",
        "boards/1/",
        "email-check/",
        "tasks/assigned-to-me/",
        "tasks/reviewing/",
        "tasks/1/comments/",
    ],
    "post": ["boards/", "tasks/", "tasks/1/comments/"],
    "patch": ["boards/1/", "tasks/1/"],
    "delete": ["boards/1/", "tasks/1/", "tasks/1/comments/1/"],
}


class ApiAccessTests(APITestCase):
    """Verify token protection and allowed browser origins."""

    def test_all_kanban_operations_require_an_api_token(self):
        """Require authentication for each protected operation."""
        for method, paths in PROTECTED_ROUTES.items():
            for path in paths:
                with self.subTest(method=method, path=path):
                    response = getattr(self.client, method)(f"/api/{path}")
                    self.assertEqual(response.status_code, 401)

    def test_live_server_can_send_a_token_preflight(self):
        """Allow the configured origin to send token headers."""
        origin = "http://127.0.0.1:5500"
        headers = {
            "origin": origin,
            "access-control-request-method": "GET",
            "access-control-request-headers": "authorization",
        }
        result = self.client.options("/api/boards/", headers=headers)
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result["Access-Control-Allow-Origin"], origin)
        self.assertIn("authorization", result["Access-Control-Allow-Headers"])


@override_settings(DEBUG=True, PASSWORD_HASHERS=FAST_HASHER)
class DemoTests(TestCase):
    """Verify local demo account and workspace creation."""

    def seed(self):
        """Run the demo command without printing its output."""
        call_command("seed_demo", stdout=StringIO())

    def test_guest_login_and_demo_rows_are_repeatable(self):
        """Verify repeat runs keep a single demo workspace."""
        self.seed()
        self.seed()
        guest = User.objects.get(email=GUEST_EMAIL)
        board = Board.objects.get(title=BOARD_TITLE)
        self.assertTrue(guest.check_password(GUEST_PASSWORD))
        self.assertEqual(board.owner, guest)
        self.assertEqual(board.members.count(), 2)
        self.assertEqual(Task.objects.count(), 3)
        self.assertEqual(Comment.objects.count(), 1)

    def test_seed_does_not_replace_a_conflicting_account(self):
        """Keep existing conflicting accounts unchanged."""
        User.objects.create_user(username=REVIEWER_EMAIL, email=REVIEWER_EMAIL)
        User.objects.filter(username=REVIEWER_EMAIL).update(
            email="other@ex.test"
        )
        with self.assertRaises(CommandError):
            self.seed()
        self.assertFalse(User.objects.filter(email=GUEST_EMAIL).exists())
        self.assertFalse(Board.objects.exists())

    @override_settings(DEBUG=False)
    def test_seed_is_disabled_outside_development(self):
        """Reject the demo command when debug mode is disabled."""
        with self.assertRaises(CommandError):
            self.seed()


@override_settings(PASSWORD_HASHERS=FAST_HASHER)
class AdminTests(TestCase):
    """Verify the registered Kanban admin pages."""

    def test_admin_lists_all_three_kanban_models(self):
        """Open each Kanban model page as a superuser."""
        admin = User.objects.create_superuser(
            username="admin", email="admin@example.test", password="Local-42"
        )
        self.client.force_login(admin)
        for model in ("board", "task", "comment"):
            with self.subTest(model=model):
                url = f"/admin/kanban_app/{model}/"
                self.assertEqual(self.client.get(url).status_code, 200)
