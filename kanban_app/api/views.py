"""List, create and manage boards."""

from django.db import transaction
from django.db.models import Prefetch, Q
from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated

from kanban_app.models import Board

from .permissions import BoardAccess
from .queries import board_statistics, tasks_with_details
from .serializers import (
    BoardDetailSerializer,
    BoardEditSerializer,
    BoardSummarySerializer,
)


class BoardViewSet(viewsets.ModelViewSet):
    queryset = Board.objects.select_related("owner").prefetch_related(
        "members"
    )
    serializer_class = BoardSummarySerializer
    permission_classes = [IsAuthenticated, BoardAccess]
    pagination_class = None

    def get_queryset(self):
        boards = super().get_queryset()
        if self.action == "list":
            user = self.request.user
            visible = Q(owner=user) | Q(pk__in=user.member_boards.values("pk"))
            return board_statistics(boards.filter(visible))
        if self.action == "retrieve":
            return boards.prefetch_related(
                Prefetch("tasks", queryset=tasks_with_details())
            )
        return boards

    def get_serializer_class(self):
        if self.action == "retrieve":
            return BoardDetailSerializer
        if self.action == "partial_update":
            return BoardEditSerializer
        return super().get_serializer_class()

    @transaction.atomic
    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)
