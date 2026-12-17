"""Small fixtures reused by the API tests."""

from django.contrib.auth import get_user_model
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from kanban_app.models import Board, Task

User = get_user_model()


class KanbanTestCase(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = cls.make_user("Owner")
        cls.member = cls.make_user("Member")
        cls.outside = cls.make_user("Outside")
        cls.board = Board.objects.create(title="First board", owner=cls.owner)
        cls.board.members.add(cls.member)
        cls.other_board = Board.objects.create(
            title="Another board", owner=cls.outside
        )

    @staticmethod
    def make_user(name):
        return User.objects.create_user(
            username=name.lower(),
            email=f"{name.lower()}@example.test",
            first_name=name,
            last_name="Example",
        )

    def sign_in(self, user):
        token, _ = Token.objects.get_or_create(user=user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")

    def board_url(self, board=None):
        return f"/api/boards/{(board or self.board).pk}/"

    def add_task(self, board=None, **changes):
        data = {
            "board": board or self.board,
            "title": "Plan a release",
            "creator": self.member,
            "status": Task.Status.TO_DO,
            "priority": Task.Priority.HIGH,
            "due_date": "2027-01-10",
        }
        data.update(changes)
        return Task.objects.create(**data)

    @staticmethod
    def task_url(task):
        return f"/api/tasks/{task.pk}/"
