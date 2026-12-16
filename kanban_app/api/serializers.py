"""Validate board input and serialize its summary."""

from django.contrib.auth import get_user_model
from rest_framework import serializers

from kanban_app.models import Board

User = get_user_model()


class BoardMembersSerializer(serializers.ModelSerializer):
    members = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.all(),
        many=True,
        write_only=True,
    )


class BoardSummarySerializer(BoardMembersSerializer):
    member_count = serializers.IntegerField(
        source="members.count", read_only=True
    )
    ticket_count = serializers.IntegerField(default=0, read_only=True)
    tasks_to_do_count = serializers.IntegerField(default=0, read_only=True)
    tasks_high_prio_count = serializers.IntegerField(default=0, read_only=True)
    owner_id = serializers.IntegerField(read_only=True)

    class Meta:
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
