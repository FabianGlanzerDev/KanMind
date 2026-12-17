"""Check nested comment access, authorship and timestamps."""

from kanban_app.models import Comment

from .support import KanbanTestCase


class CommentTests(KanbanTestCase):
    def setUp(self):
        self.task = self.add_task()
        self.comments_url = self.task_url(self.task) + "comments/"

    def test_comment_author_is_taken_from_the_token(self):
        self.sign_in(self.member)
        result = self.client.post(self.comments_url, {"content": "First"})
        self.assertEqual(result.status_code, 201)
        self.assertEqual(result.data["author"], "Member Example")
        self.assertEqual(
            set(result.data), {"id", "created_at", "author", "content"}
        )

    def test_comments_are_sorted_by_creation_time(self):
        self.sign_in(self.member)
        for content in ("First", "Second"):
            self.task.comments.create(author=self.member, content=content)
        comments = self.client.get(self.comments_url)
        self.assertEqual(comments.status_code, 200)
        self.assertEqual(
            [comment["content"] for comment in comments.data],
            ["First", "Second"],
        )

    def test_blank_comments_are_rejected(self):
        self.sign_in(self.member)
        data = {"content": "   "}
        result = self.client.post(self.comments_url, data)
        self.assertEqual(result.status_code, 400)
        self.assertFalse(self.task.comments.exists())

    def test_comment_read_and_write_require_membership_and_an_existing_task(
        self,
    ):
        self.sign_in(self.owner)
        self.assertEqual(self.client.get(self.comments_url).status_code, 403)
        self.assertEqual(
            self.client.post(
                self.comments_url, {"content": "Hello"}
            ).status_code,
            403,
        )
        self.assertEqual(
            self.client.get("/api/tasks/987654/comments/").status_code, 404
        )
