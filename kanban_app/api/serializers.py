"""Translate board and task data between Python objects and JSON."""

from django.contrib.auth import get_user_model
from django.db import transaction
from rest_framework import serializers

from auth_app.api.serializers import UserSummarySerializer
from kanban_app.models import Board, Comment, Task

from .queries import clear_removed_assignments

User = get_user_model()


class BoardMembersSerializer(serializers.ModelSerializer):
    """Share the member ID field used by board forms."""

    members = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.all(),
        many=True,
        write_only=True,
    )


class BoardSummarySerializer(BoardMembersSerializer):
    """Return the board overview and its task counters."""

    member_count = serializers.IntegerField(
        source="members.count", read_only=True
    )
    ticket_count = serializers.IntegerField(default=0, read_only=True)
    tasks_to_do_count = serializers.IntegerField(default=0, read_only=True)
    tasks_high_prio_count = serializers.IntegerField(default=0, read_only=True)
    owner_id = serializers.IntegerField(read_only=True)

    class Meta:
        """Define the board creation and overview fields."""

        model = Board
        fields = (
            "id",
            "title",
            "members",
            "member_count",
            "ticket_count",
            "tasks_to_do_count",
            "tasks_high_prio_count",
            "owner_id",
        )


class BoardEditSerializer(BoardMembersSerializer):
    """Accept board edits and return owner and member details."""

    owner_data = UserSummarySerializer(source="owner", read_only=True)
    members_data = UserSummarySerializer(
        source="members", many=True, read_only=True
    )

    class Meta:
        """Define the board update fields."""

        model = Board
        fields = ("id", "title", "members", "owner_data", "members_data")

    @transaction.atomic
    def update(self, instance, validated_data):
        """Save changes and clear roles of removed members."""
        update_members = "members" in validated_data
        board = super().update(instance, validated_data)
        if update_members:
            clear_removed_assignments(board)
        return board


class TaskEditResultSerializer(serializers.ModelSerializer):
    """Return the fields of an updated task."""

    assignee = UserSummarySerializer(read_only=True)
    reviewer = UserSummarySerializer(read_only=True)

    class Meta:
        """Define the read-only task update response."""

        model = Task
        fields = (
            "id",
            "title",
            "description",
            "status",
            "priority",
            "assignee",
            "reviewer",
            "due_date",
        )
        read_only_fields = fields


class TaskSerializer(TaskEditResultSerializer):
    """Return a task with its board and comment count."""

    comments_count = serializers.IntegerField(read_only=True, default=0)

    class Meta(TaskEditResultSerializer.Meta):
        """Define the complete task response."""

        fields = (
            "id",
            "board",
            "title",
            "description",
            "status",
            "priority",
            "assignee",
            "reviewer",
            "due_date",
            "comments_count",
        )
        read_only_fields = fields


class BoardTaskSerializer(TaskSerializer):
    """Return task details inside a board response."""

    class Meta(TaskSerializer.Meta):
        """Define task fields nested within a board."""

        fields = (
            "id",
            "title",
            "description",
            "status",
            "priority",
            "assignee",
            "reviewer",
            "due_date",
            "comments_count",
        )
        read_only_fields = fields


class BoardDetailSerializer(serializers.ModelSerializer):
    """Return a board with its members and tasks."""

    owner_id = serializers.IntegerField(read_only=True)
    members = UserSummarySerializer(many=True, read_only=True)
    tasks = BoardTaskSerializer(many=True, read_only=True)

    class Meta:
        """Define the read-only board detail fields."""

        model = Board
        fields = ("id", "title", "owner_id", "members", "tasks")
        read_only_fields = fields


class TaskInputSerializer(serializers.ModelSerializer):
    """Validate data for creating or updating a task."""

    board = serializers.IntegerField(min_value=1)
    assignee_id = serializers.PrimaryKeyRelatedField(
        source="assignee",
        queryset=User.objects.all(),
        allow_null=True,
        required=False,
    )
    reviewer_id = serializers.PrimaryKeyRelatedField(
        source="reviewer",
        queryset=User.objects.all(),
        allow_null=True,
        required=False,
    )

    class Meta:
        """Define the writable task fields."""

        model = Task
        fields = (
            "board",
            "title",
            "description",
            "status",
            "priority",
            "assignee_id",
            "reviewer_id",
            "due_date",
        )

    def validate_board(self, board_id):
        """Resolve the board and prevent tasks from being moved."""
        if self.instance is not None:
            if self.instance.board_id != board_id:
                raise serializers.ValidationError(
                    "The board cannot be changed."
                )
            return self.instance.board
        board = Board.objects.filter(pk=board_id).first()
        if board is None:
            raise serializers.ValidationError(
                "The board does not exist.", code="does_not_exist"
            )
        return board

    def validate(self, attrs):
        """Require assignees and reviewers to be board members."""
        board = self.instance.board if self.instance else attrs["board"]
        for field in ("assignee", "reviewer"):
            person = attrs.get(field, getattr(self.instance, field, None))
            if person and not board.members.filter(pk=person.pk).exists():
                raise serializers.ValidationError(
                    {f"{field}_id": "The user must be a board member."}
                )
        return attrs


class CommentSerializer(serializers.ModelSerializer):
    """Accept comment text and return its author and date."""

    author = serializers.CharField(
        source="author.get_full_name", read_only=True
    )

    class Meta:
        """Define comment input and response fields."""

        model = Comment
        fields = ("id", "created_at", "author", "content")
        read_only_fields = ("id", "created_at", "author")


class EmailQuerySerializer(serializers.Serializer):
    """Validate the email used in account searches."""

    email = serializers.EmailField(max_length=254)
