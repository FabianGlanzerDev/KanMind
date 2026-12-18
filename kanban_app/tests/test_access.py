"""Test local demo fixtures."""

from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings

from kanban_app.management.commands.seed_demo import (
    BOARD_TITLE,
    GUEST_EMAIL,
    GUEST_PASSWORD,
    REVIEWER_EMAIL,
)
from kanban_app.models import Board, Comment, Task

User = get_user_model()
FAST_HASHER = ["django.contrib.auth.hashers.MD5PasswordHasher"]


@override_settings(DEBUG=True, PASSWORD_HASHERS=FAST_HASHER)
class DemoTests(TestCase):
    def seed(self):
        call_command("seed_demo", stdout=StringIO())

    def test_guest_login_and_demo_rows_are_repeatable(self):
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
        with self.assertRaises(CommandError):
            self.seed()
