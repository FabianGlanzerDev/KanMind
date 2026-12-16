"""Calculate totals for the board overview."""

from django.db.models import Count, Q

from kanban_app.models import Task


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
