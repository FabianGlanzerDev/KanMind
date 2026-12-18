"""Make boards, tasks and comments editable in Django admin."""

from django.contrib import admin

from .models import Board, Comment, Task


@admin.register(Board)
class BoardAdmin(admin.ModelAdmin):
    """Display boards and manage their membership."""

    list_display = ("title", "owner")
    search_fields = ("title", "owner__email")
    filter_horizontal = ("members",)


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    """Display tasks with search and status filters."""

    list_display = ("title", "board", "status", "priority", "due_date")
    list_filter = ("status", "priority", "due_date")
    search_fields = ("title", "board__title")


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    """Display comments with their task and author."""

    list_display = ("task", "author", "created_at")
    search_fields = ("content", "task__title", "author__email")
