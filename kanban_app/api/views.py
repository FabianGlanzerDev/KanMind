"""Endpoints for the board overview, tasks and comments."""

from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Prefetch, Q
from rest_framework import generics, mixins, status, viewsets
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.generics import get_object_or_404
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from auth_app.api.serializers import UserSummarySerializer
from kanban_app.models import Board, Comment, Task

from .permissions import BoardAccess, CommentAccess, TaskAccess
from .queries import board_statistics, is_numeric_path_id, tasks_with_details
from .serializers import (
    BoardDetailSerializer,
    BoardEditSerializer,
    BoardSummarySerializer,
    CommentSerializer,
    EmailQuerySerializer,
    TaskEditResultSerializer,
    TaskInputSerializer,
    TaskSerializer,
)

User = get_user_model()


class BoardViewSet(viewsets.ModelViewSet):
    """Provide the standard board CRUD actions."""

    queryset = Board.objects.select_related("owner").prefetch_related(
        "members"
    )
    serializer_class = BoardSummarySerializer
    permission_classes = [IsAuthenticated, BoardAccess]
    pagination_class = None

    def get_queryset(self):
        """Filter visible boards and load details for each action."""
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

    def get_object(self):
        """Return a board only for a valid numeric URL ID."""
        if not is_numeric_path_id(self.kwargs["pk"]):
            raise NotFound()
        return super().get_object()

    def get_serializer_class(self):
        """Select the response format for each board action."""
        if self.action == "retrieve":
            return BoardDetailSerializer
        if self.action == "partial_update":
            return BoardEditSerializer
        return super().get_serializer_class()

    @transaction.atomic
    def perform_create(self, serializer):
        """Save the board with the authenticated user as owner."""
        serializer.save(owner=self.request.user)


class EmailCheckView(generics.GenericAPIView):
    """Look up an account using its email address."""

    queryset = User.objects.all()
    serializer_class = UserSummarySerializer
    permission_classes = [IsAuthenticated]

    def get(self, request):
        """Validate the email and return the matching account."""
        query = EmailQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        user = get_object_or_404(
            self.get_queryset(), email__iexact=query.validated_data["email"]
        )
        return Response(self.get_serializer(user).data)


class TaskViewSet(mixins.DestroyModelMixin, viewsets.GenericViewSet):
    """Provide task creation, updates and deletion."""

    queryset = Task.objects.select_related("board", "assignee", "reviewer")
    serializer_class = TaskInputSerializer
    permission_classes = [IsAuthenticated, TaskAccess]

    def get_object(self):
        """Validate task IDs before retrieving the requested task."""
        if not is_numeric_path_id(self.kwargs["pk"]):
            if self.action == "destroy":
                raise ValidationError({"task_id": "Enter a numeric task ID."})
            raise NotFound()
        return super().get_object()

    def validate_create_input(self, serializer):
        """Convert a missing board validation error to HTTP 404."""
        try:
            serializer.is_valid(raise_exception=True)
        except ValidationError as error:
            if "does_not_exist" in error.get_codes().get("board", []):
                raise NotFound("Board not found.") from error
            raise

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        """Create a task after validating data and board access."""
        serializer = self.get_serializer(data=request.data)
        self.validate_create_input(serializer)
        self.check_object_permissions(
            request, serializer.validated_data["board"]
        )
        task = serializer.save(creator=request.user)
        return Response(
            TaskSerializer(task).data, status=status.HTTP_201_CREATED
        )

    @transaction.atomic
    def partial_update(self, request, *args, **kwargs):
        """Save task changes and return the updated task fields."""
        task = self.get_object()
        serializer = self.get_serializer(task, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        return Response(TaskEditResultSerializer(serializer.save()).data)


class PersonalTaskList(generics.ListAPIView):
    """List tasks assigned to the user or awaiting their review."""

    queryset = Task.objects.all()
    serializer_class = TaskSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = None
    assignment = "assignee"

    def get_queryset(self):
        """Show the current user's role only on boards they still belong to."""
        user = self.request.user
        return tasks_with_details().filter(
            board_id__in=user.member_boards.values("pk"),
            **{self.assignment: user},
        )


class CommentViewSet(
    mixins.ListModelMixin,
    mixins.CreateModelMixin,
    mixins.DestroyModelMixin,
    viewsets.GenericViewSet,
):
    """List, create and delete comments belonging to a task."""

    queryset = Comment.objects.select_related("author")
    serializer_class = CommentSerializer
    permission_classes = [IsAuthenticated, CommentAccess]
    pagination_class = None
    lookup_url_kwarg = "comment_id"

    def destroy(self, request, *args, **kwargs):
        """Validate the URL IDs before deleting a comment."""
        for name in ("task_id", "comment_id"):
            if not is_numeric_path_id(kwargs[name]):
                raise ValidationError({name: "Enter a numeric ID."})
        return super().destroy(request, *args, **kwargs)

    def get_queryset(self):
        """A comment ID can only resolve inside the requested task."""
        return super().get_queryset().filter(task_id=self.kwargs["task_id"])

    def perform_create(self, serializer):
        """Save the comment with its task and authenticated author."""
        serializer.save(
            task_id=self.kwargs["task_id"], author=self.request.user
        )
