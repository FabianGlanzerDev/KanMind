"""Access rules for boards, tasks and comments."""

from rest_framework.exceptions import NotFound
from rest_framework.generics import get_object_or_404
from rest_framework.permissions import BasePermission

from kanban_app.models import Task

from .queries import is_numeric_path_id


def is_member(board, user):
    """Ownership and board membership are separate in the API."""
    return board.members.filter(pk=user.pk).exists()


class BoardAccess(BasePermission):
    """Restrict board access by ownership and membership."""

    def has_object_permission(self, request, view, board):
        """Allow members to edit and only owners to delete."""
        is_owner = board.owner_id == request.user.pk
        if view.action == "destroy":
            return is_owner
        return is_owner or is_member(board, request.user)


class TaskAccess(BasePermission):
    """Enforce membership and ownership rules for tasks."""

    def has_object_permission(self, request, view, obj):
        """Check the access rule for the current task action."""
        if view.action == "create":
            return is_member(obj, request.user)
        if view.action == "destroy":
            return request.user.pk in (obj.creator_id, obj.board.owner_id)
        return is_member(obj.board, request.user)


class CommentAccess(BasePermission):
    """Protect comments by board membership and authorship."""

    def has_permission(self, request, view):
        """Check membership before listing or creating comments."""
        if view.action not in ("list", "create"):
            return True
        task_id = view.kwargs["task_id"]
        if not is_numeric_path_id(task_id):
            raise NotFound()
        task = get_object_or_404(
            Task.objects.select_related("board"), pk=task_id
        )
        return is_member(task.board, request.user)

    def has_object_permission(self, request, view, comment):
        """Allow only the comment author to delete it."""
        return comment.author_id == request.user.pk
