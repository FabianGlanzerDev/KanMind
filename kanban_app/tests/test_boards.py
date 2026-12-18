"""Check board summaries, details, membership and invitations."""

from kanban_app.models import Board, Comment

from .support import KanbanTestCase


class BoardTests(KanbanTestCase):
    """Exercise board access, counters and member searches."""

    COUNT_FIELDS = (
        "member_count",
        "ticket_count",
        "tasks_to_do_count",
        "tasks_high_prio_count",
    )

    def test_board_lists_only_owned_and_joined_boards(self):
        """List only boards visible to the authenticated user."""
        self.other_board.members.add(self.owner)
        self.sign_in(self.owner)
        ids = [row["id"] for row in self.client.get("/api/boards/").json()]
        self.assertEqual(ids, [self.board.pk, self.other_board.pk])
        self.sign_in(self.member)
        ids = [row["id"] for row in self.client.get("/api/boards/").json()]
        self.assertEqual(ids, [self.board.pk])

    def test_board_summary_counts_tasks_and_members_without_duplicates(self):
        """Check that board totals count each record once."""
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
        """Verify the owner and members of a newly created board."""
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
        """Reject invalid board titles and unknown members."""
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
        """Require a member list and accept an empty one."""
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

    def test_owner_can_read_board_even_without_membership(self):
        """Allow the owner to read board details without membership."""
        task = self.add_task(assignee=self.member)
        Comment.objects.create(task=task, author=self.member, content="Ready")
        self.sign_in(self.owner)
        response = self.client.get(self.board_url())
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            set(response.data), {"id", "title", "owner_id", "members", "tasks"}
        )
        task_data = response.data["tasks"][0]
        self.assertNotIn("board", task_data)
        self.assertEqual(task_data["comments_count"], 1)
        self.assertEqual(task_data["assignee"]["fullname"], "Member Example")

    def test_member_can_rename_a_board_without_replacing_members(self):
        """Keep board membership after a title-only update."""
        self.sign_in(self.member)
        result = self.client.patch(self.board_url(), {"title": "Renamed"})
        self.assertEqual(result.status_code, 200)
        self.assertEqual(
            set(result.data), {"id", "title", "owner_data", "members_data"}
        )
        self.assertEqual(result.data["members_data"][0]["id"], self.member.pk)
        self.assertEqual(result.data["owner_data"]["id"], self.owner.pk)

    def test_membership_replacement_clears_outdated_task_roles(self):
        """Clear assignments when their user leaves the board."""
        task = self.add_task(assignee=self.member, reviewer=self.member)
        self.sign_in(self.member)
        result = self.client.patch(
            self.board_url(), {"members": [self.owner.pk]}, format="json"
        )
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.data["members_data"][0]["id"], self.owner.pk)
        task.refresh_from_db()
        self.assertIsNone(task.assignee_id)
        self.assertIsNone(task.reviewer_id)
        self.assertEqual(self.client.get(self.board_url()).status_code, 403)

    def test_outsider_cannot_read_or_change_a_board(self):
        """Reject board requests from unauthorized users."""
        self.sign_in(self.outside)
        self.assertEqual(self.client.get(self.board_url()).status_code, 403)
        self.assertEqual(
            self.client.patch(
                self.board_url(), {"title": "Changed"}
            ).status_code,
            403,
        )
        self.assertEqual(
            self.client.get("/api/boards/987654/").status_code, 404
        )

    def test_board_detail_rejects_malformed_ids(self):
        """Return 404 for invalid board IDs in detail operations."""
        self.sign_in(self.owner)
        url = "/api/boards/invalid/"
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.patch(url, {}).status_code, 404)
        self.assertEqual(self.client.delete(url).status_code, 404)

    def test_only_the_owner_can_delete_a_board_and_its_contents(self):
        """Restrict board deletion and remove related records."""
        task = self.add_task()
        comment = Comment.objects.create(
            task=task, author=self.member, content="A comment"
        )
        self.sign_in(self.member)
        self.assertEqual(self.client.delete(self.board_url()).status_code, 403)
        self.sign_in(self.owner)
        response = self.client.delete(self.board_url())
        self.assertEqual(response.status_code, 204)
        self.assertEqual(response.content, b"")
        self.assertFalse(Board.objects.filter(pk=self.board.pk).exists())
        self.assertFalse(Comment.objects.filter(pk=comment.pk).exists())

    def test_email_check_returns_a_known_user_case_insensitively(self):
        """Find an account regardless of email letter case."""
        self.sign_in(self.owner)
        data = {"email": "MEMBER@EXAMPLE.TEST"}
        response = self.client.get("/api/email-check/", data)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {
                "id": self.member.pk,
                "email": self.member.email,
                "fullname": "Member Example",
            },
        )

    def test_email_check_distinguishes_invalid_and_missing_emails(self):
        """Return the appropriate error for invalid or unknown emails."""
        self.sign_in(self.owner)
        for email, status in (
            ("", 400),
            ("invalid", 400),
            ("no@ex.test", 404),
        ):
            with self.subTest(email=email):
                response = self.client.get(
                    "/api/email-check/", {"email": email}
                )
                self.assertEqual(response.status_code, status)
