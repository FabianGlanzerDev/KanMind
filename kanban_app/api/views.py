"""Manage boards, look up members and create tasks."""

from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Prefetch, Q
from django.shortcuts import get_object_or_404
from rest_framework import generics, status, viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from auth_app.api.serializers import UserSummarySerializer
from kanban_app.models import Board, Task

from .permissions import BoardAccess, TaskAccess
from .queries import board_statistics, tasks_with_details
from .serializers import (
    BoardDetailSerializer,
    BoardEditSerializer,
    BoardSummarySerializer,
    EmailQuerySerializer,
    TaskInputSerializer,
    TaskSerializer,
)

User = get_user_model()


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


class EmailCheckView(generics.GenericAPIView):
    queryset = User.objects.all()
    serializer_class = UserSummarySerializer
    permission_classes = [IsAuthenticated]

    def get(self, request):
        query = EmailQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        user = get_object_or_404(
            self.get_queryset(), email__iexact=query.validated_data["email"]
        )
        return Response(self.get_serializer(user).data)

class TaskViewSet(viewsets.ModelViewSet):
    queryset = Task.objects.select_related("board", "assignee", "reviewer")
    serializer_class = TaskInputSerializer
    permission_classes = [IsAuthenticated, TaskAccess]

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        self.check_object_permissions(
            request, serializer.validated_data["board"]
        )
        task = serializer.save(creator=request.user)
        return Response(
            TaskSerializer(task).data, status=status.HTTP_201_CREATED
        )
