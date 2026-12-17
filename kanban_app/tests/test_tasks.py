"""Check task creation, updates, deletion and the personal queues."""

from kanban_app.models import Task

from .support import KanbanTestCase


class TaskTests(KanbanTestCase):
    def submit_task(self, **changes):
        data = {
            "board": self.board.pk,
            "title": "Write API tests",
            "status": "in-progress",
            "priority": "high",
            "due_date": "2027-01-10",
        }
        data.update(changes)
        return self.client.post("/api/tasks/", data, format="json")

    def test_create_task_returns_the_assignee_and_persists_creator(self):
        self.sign_in(self.member)
        result = self.submit_task(assignee_id=self.member.pk, reviewer_id=None)
        self.assertEqual(result.status_code, 201)
        task = Task.objects.get(pk=result.data["id"])
        self.assertEqual(task.creator, self.member)
        self.assertEqual(result.data["assignee"]["fullname"], "Member Example")
        self.assertIsNone(result.data["reviewer"])
        self.assertEqual(result.data["comments_count"], 0)
        self.assertEqual(result.data["board"], self.board.pk)
        self.assertEqual(result.data["description"], "")

    def test_board_owner_needs_membership_to_create_a_task(self):
        self.sign_in(self.owner)
        self.assertEqual(self.submit_task().status_code, 403)
        self.board.members.add(self.owner)
        self.assertEqual(self.submit_task().status_code, 201)

    def test_create_returns_404_for_a_missing_board(self):
        self.sign_in(self.member)
        self.assertEqual(self.submit_task(board=987654).status_code, 404)

    def test_create_validates_required_fields_and_model_choices(self):
        self.sign_in(self.member)
        for data in (
            {"title": ""},
            {"status": "unknown"},
            {"priority": "urgent"},
            {"due_date": "tomorrow"},
            {"board": "somewhere"},
        ):
            with self.subTest(data=data):
                self.assertEqual(self.submit_task(**data).status_code, 400)
        self.assertFalse(Task.objects.exists())

    def test_create_rejects_assignments_outside_the_board(self):
        self.sign_in(self.member)
        for field in ("assignee_id", "reviewer_id"):
            with self.subTest(field=field):
                response = self.submit_task(**{field: self.outside.pk})
                self.assertEqual(response.status_code, 400)
                self.assertIn(field, response.data)

    def test_task_edit_accepts_the_existing_board_and_nullable_roles(self):
        task = self.add_task(assignee=self.member)
        self.sign_in(self.member)
        data = {"status": "done", "board": self.board.pk, "assignee_id": None}
        response = self.client.patch(self.task_url(task), data, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("board", response.data)
        self.assertNotIn("comments_count", response.data)
        self.assertIsNone(response.data["assignee"])
        task.refresh_from_db()
        self.assertEqual(task.status, "done")

    def test_task_edit_cannot_move_a_task_or_assign_an_outsider(self):
        task = self.add_task()
        self.sign_in(self.member)
        for data in (
            {"board": self.other_board.pk},
            {"reviewer_id": self.outside.pk},
        ):
            with self.subTest(data=data):
                result = self.client.patch(self.task_url(task), data)
                self.assertEqual(result.status_code, 400)
        task.refresh_from_db()
        self.assertEqual(task.board_id, self.board.pk)

    def test_owner_without_membership_cannot_edit_a_task(self):
        task = self.add_task()
        self.sign_in(self.owner)
        response = self.client.patch(self.task_url(task), {"status": "done"})
        self.assertEqual(response.status_code, 403)
        self.assertEqual(
            self.client.patch(
                "/api/tasks/987654/", {"status": "done"}
            ).status_code,
            404,
        )

    def test_delete_distinguishes_invalid_and_missing_task_ids(self):
        self.sign_in(self.owner)
        invalid = self.client.delete("/api/tasks/invalid/")
        self.assertEqual(invalid.status_code, 400)
        self.assertIn("task_id", invalid.data)
        self.assertEqual(
            self.client.delete("/api/tasks/987654/").status_code, 404
        )

    def test_only_the_creator_or_board_owner_can_delete(self):
        task = self.add_task()
        own_task = self.add_task(title="A second task")
        self.sign_in(self.outside)
        self.assertEqual(
            self.client.delete(self.task_url(task)).status_code, 403
        )
        self.sign_in(self.owner)
        removed = self.client.delete(self.task_url(task))
        self.assertEqual(removed.status_code, 204)
        self.sign_in(self.member)
        self.assertEqual(
            self.client.delete(self.task_url(own_task)).status_code, 204
        )

    def test_personal_queues_filter_separately_and_respect_membership(self):
        assigned = self.add_task(assignee=self.member)
        reviewing = self.add_task(reviewer=self.member)
        self.add_task(board=self.other_board, assignee=self.member)
        self.sign_in(self.member)
        for path, task in (
            ("assigned-to-me", assigned),
            ("reviewing", reviewing),
        ):
            with self.subTest(path=path):
                result = self.client.get(f"/api/tasks/{path}/")
                self.assertEqual(result.status_code, 200)
                self.assertEqual([row["id"] for row in result.data], [task.pk])
                self.assertEqual(result.data[0]["board"], self.board.pk)
