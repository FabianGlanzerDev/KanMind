"""Create a small workspace for the course frontend's Guest Login button."""

from datetime import timedelta

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from kanban_app.models import Board, Task

GUEST_EMAIL = "guest@kanmind.local"
GUEST_PASSWORD = "KanMind-Demo-2026!"
REVIEWER_EMAIL = "reviewer@kanmind.local"
BOARD_TITLE = "Website launch"
User = get_user_model()


def demo_user(email, first_name, password=None):
    """Reuse the expected demo account without resetting an existing login."""
    data = {"email": email, "first_name": first_name, "last_name": "Demo"}
    user, created = User.objects.get_or_create(username=email, defaults=data)
    if created:
        user.set_password(password)
        user.save(update_fields=["password"])
    elif user.email != email or not has_demo_password(user, password):
        raise CommandError(f"Existing account conflicts with {email}.")
    return user


def has_demo_password(user, password):
    """Check whether an existing account matches the demo login."""
    if password is None:
        return not user.has_usable_password()
    return user.check_password(password)


def create_task(board, title, status, **users):
    """Create a sample task with a due date and assigned users."""
    return board.tasks.create(
        title=title,
        description="An example task for the course frontend.",
        due_date=timezone.localdate() + timedelta(days=7),
        status=status,
        priority=Task.Priority.MEDIUM,
        creator=board.owner,
        **users,
    )


def populate_board(board, guest, reviewer):
    """Add demo members, tasks and a sample comment."""
    board.members.add(guest, reviewer)
    tasks = (
        ("Draft the landing page", Task.Status.TO_DO, guest, None),
        ("Review the navigation", Task.Status.REVIEW, reviewer, guest),
        ("Collect requirements", Task.Status.DONE, None, None),
    )
    for title, status, assignee, reviewer in tasks:
        create_task(board, title, status, assignee=assignee, reviewer=reviewer)
    board.tasks.get(title="Draft the landing page").comments.create(
        author=guest, content="Start with the main sections."
    )


class Command(BaseCommand):
    """Create local demonstration data on demand."""

    help = "Create a guest account and a demo board for local development."

    @transaction.atomic
    def handle(self, *args, **options):
        """Create the demo workspace once in development mode."""
        if not settings.DEBUG:
            raise CommandError("The demo is only available in development.")
        guest = demo_user(GUEST_EMAIL, "Guest", GUEST_PASSWORD)
        reviewer = demo_user(REVIEWER_EMAIL, "Reviewer")
        board, created = Board.objects.get_or_create(
            title=BOARD_TITLE, owner=guest
        )
        if created:
            populate_board(board, guest, reviewer)
        self.stdout.write(self.style.SUCCESS("KanMind demo is ready."))
