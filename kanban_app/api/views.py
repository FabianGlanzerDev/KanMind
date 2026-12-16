"""List and create boards."""

from django.db import transaction
from django.db.models import Q
from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated

from kanban_app.models import Board

from .queries import board_statistics
from .serializers import BoardSummarySerializer


class BoardViewSet(viewsets.ModelViewSet):
    queryset = Board.objects.select_related("owner").prefetch_related(
        "members"
    )
    serializer_class = BoardSummarySerializer
    permission_classes = [IsAuthenticated]
    pagination_class = None

    def get_queryset(self):
        boards = super().get_queryset()
        user = self.request.user
        visible = Q(owner=user) | Q(pk__in=user.member_boards.values("pk"))
        return board_statistics(boards.filter(visible))

    @transaction.atomic
    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)
