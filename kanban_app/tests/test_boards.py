"""Check board listing and creation."""

from .support import KanbanTestCase


class BoardTests(KanbanTestCase):
    COUNT_FIELDS = (
        "member_count",
        "ticket_count",
        "tasks_to_do_count",
        "tasks_high_prio_count",
    )

    def test_board_lists_only_owned_and_joined_boards(self):
        self.other_board.members.add(self.owner)
        self.sign_in(self.owner)
        ids = [row["id"] for row in self.client.get("/api/boards/").json()]
        self.assertEqual(ids, [self.board.pk, self.other_board.pk])
        self.sign_in(self.member)
        ids = [row["id"] for row in self.client.get("/api/boards/").json()]
        self.assertEqual(ids, [self.board.pk])

    def test_board_summary_counts_tasks_and_members_without_duplicates(self):
        self.board.members.add(self.owner)
        self.add_task()
        self.add_task(status="done", priority="low")
        self.add_task(status="done", priority="high")
        self.sign_in(self.member)
        board = self.client.get("/api/boards/").json()[0]
        totals = [board[name] for name in self.COUNT_FIELDS]
        self.assertEqual(totals, [2, 3, 1, 2])
        self.assertEqual(board["owner_id"], self.owner.pk)

    def test_board_creation_uses_authenticated_owner_and_member_ids(self):
        self.sign_in(self.owner)
        data = {
            "title": "New board",
            "members": [self.member.pk, self.owner.pk],
        }
        response = self.client.post("/api/boards/", data, format="json")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["owner_id"], self.owner.pk)
        self.assertEqual(response.data["ticket_count"], 0)
        self.assertEqual(response.data["member_count"], 2)

    def test_board_creation_validates_title_and_member_ids(self):
        self.sign_in(self.owner)
        invalid = (
            {"title": "", "members": []},
            {"title": "Test", "members": [987654]},
        )
        for data in invalid:
            with self.subTest(data=data):
                response = self.client.post(
                    "/api/boards/", data, format="json"
                )
                self.assertEqual(response.status_code, 400)

    def test_board_creation_requires_members_but_accepts_an_empty_list(self):
        self.sign_in(self.owner)
        endpoint = "/api/boards/"
        missing = self.client.post(
            endpoint, {"title": "New board"}, format="json"
        )
        self.assertEqual(missing.status_code, 400)
        self.assertIn("members", missing.data)
        empty = self.client.post(
            endpoint, {"title": "New board", "members": []}, format="json"
        )
        self.assertEqual(empty.status_code, 201)
        self.assertEqual(empty.data["member_count"], 0)
