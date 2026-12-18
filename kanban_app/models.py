"""Tables and relationships for the Kanban workspace."""

from django.conf import settings
from django.db import models


class Board(models.Model):
    """Represent a workspace with an owner and members."""

    title = models.CharField(max_length=255)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="owned_boards",
    )
    members = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name="member_boards",
        blank=True,
    )

    class Meta:
        """Set the default board ordering."""

        ordering = ["id"]

    def __str__(self):
        """Display the board title."""
        return self.title


class Task(models.Model):
    """Represent a work item on a board."""

    class Status(models.TextChoices):
        """Define the available workflow stages."""

        TO_DO = "to-do", "To do"
        IN_PROGRESS = "in-progress", "In progress"
        REVIEW = "review", "Review"
        DONE = "done", "Done"

    class Priority(models.TextChoices):
        """Define the available priority levels."""

        LOW = "low", "Low"
        MEDIUM = "medium", "Medium"
        HIGH = "high", "High"

    board = models.ForeignKey(
        Board, on_delete=models.CASCADE, related_name="tasks"
    )
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True, default="")
    status = models.CharField(max_length=20, choices=Status.choices)
    priority = models.CharField(max_length=10, choices=Priority.choices)
    due_date = models.DateField()
    creator = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="created_tasks",
        null=True,
        blank=True,
    )
    assignee = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="assigned_tasks",
        null=True,
        blank=True,
    )
    reviewer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="reviewed_tasks",
        null=True,
        blank=True,
    )

    class Meta:
        """Set the default task ordering."""

        ordering = ["id"]

    def __str__(self):
        """Display the task title."""
        return self.title


class Comment(models.Model):
    """Represent a message written on a task."""

    task = models.ForeignKey(
        Task, on_delete=models.CASCADE, related_name="comments"
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="task_comments",
    )
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        """Order comments by creation time and ID."""

        ordering = ["created_at", "id"]

    def __str__(self):
        """Display a short preview of the comment."""
        return self.content[:60]
