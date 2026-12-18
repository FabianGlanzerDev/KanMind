"""Database queries and ID validation for Kanban endpoints."""

from django.db.models import Count, Q

from kanban_app.models import Task


def is_numeric_path_id(value):
    """Check that a URL ID contains only ASCII digits."""
    return value.isascii() and value.isdecimal()


def board_statistics(boards):
    """Add the three ticket totals expected by the board overview."""
    return boards.annotate(
        ticket_count=Count("tasks"),
        tasks_to_do_count=Count(
            "tasks", filter=Q(tasks__status=Task.Status.TO_DO)
        ),
        tasks_high_prio_count=Count(
            "tasks", filter=Q(tasks__priority=Task.Priority.HIGH)
        ),
    )


def tasks_with_details():
    """Fetch task users and comment counts without a query for each row."""
    return Task.objects.select_related("assignee", "reviewer").annotate(
        comments_count=Count("comments")
    )


def clear_removed_assignments(board):
    """Keep assignment and review roles within the current membership."""
    members = board.members.values("pk")
    board.tasks.exclude(assignee__isnull=True).exclude(
        assignee_id__in=members
    ).update(assignee=None)
    board.tasks.exclude(reviewer__isnull=True).exclude(
        reviewer_id__in=members
    ).update(reviewer=None)
