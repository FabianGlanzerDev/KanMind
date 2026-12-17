"""Access rules for boards and tasks."""

from rest_framework.permissions import BasePermission


def is_member(board, user):
    """Ownership and board membership are separate in the API."""
    return board.members.filter(pk=user.pk).exists()


class BoardAccess(BasePermission):
    def has_object_permission(self, request, view, board):
        is_owner = board.owner_id == request.user.pk
        if view.action == "destroy":
            return is_owner
        return is_owner or is_member(board, request.user)


class TaskAccess(BasePermission):
    def has_object_permission(self, request, view, obj):
        if view.action == "create":
            return is_member(obj, request.user)
        if view.action == "destroy":
            return request.user.pk in (obj.creator_id, obj.board.owner_id)
        return is_member(obj.board, request.user)
