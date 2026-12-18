"""Check nested comment access, authorship and timestamps."""

from kanban_app.models import Comment

from .support import KanbanTestCase


class CommentTests(KanbanTestCase):
    """Verify comment access, creation, ordering and deletion."""

    def setUp(self):
        """Create the task used by comment tests."""
        self.task = self.add_task()
        self.comments_url = self.task_url(self.task) + "comments/"

    def test_comment_author_is_taken_from_the_token(self):
        """Use the authenticated user as the comment author."""
        self.sign_in(self.member)
        result = self.client.post(self.comments_url, {"content": "First"})
        self.assertEqual(result.status_code, 201)
        self.assertEqual(result.data["author"], "Member Example")
        self.assertEqual(
            set(result.data), {"id", "created_at", "author", "content"}
        )

    def test_comments_are_sorted_by_creation_time(self):
        """Return comments in chronological order."""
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
        """Reject empty comment text."""
        self.sign_in(self.member)
        data = {"content": "   "}
        result = self.client.post(self.comments_url, data)
        self.assertEqual(result.status_code, 400)
        self.assertFalse(self.task.comments.exists())

    def test_comments_require_membership_and_existing_task(self):
        """Require valid task IDs and board membership."""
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

    def test_comment_list_and_creation_reject_malformed_task_ids(self):
        """Return 404 for invalid parent task IDs in comment requests."""
        self.sign_in(self.member)
        url = "/api/tasks/invalid/comments/"
        self.assertEqual(self.client.get(url).status_code, 404)
        result = self.client.post(url, {"content": "Test"})
        self.assertEqual(result.status_code, 404)

    def test_delete_validates_both_comment_path_ids(self):
        """Return validation errors for malformed deletion IDs."""
        self.sign_in(self.member)
        for url, field in (
            (f"{self.comments_url}invalid/", "comment_id"),
            ("/api/tasks/invalid/comments/1/", "task_id"),
        ):
            with self.subTest(field=field):
                response = self.client.delete(url)
                self.assertEqual(response.status_code, 400)
                self.assertIn(field, response.data)

    def test_comment_can_only_be_deleted_by_its_author(self):
        """Allow the author to delete their comment and return no content."""
        comment = Comment.objects.create(
            task=self.task, author=self.member, content="Delete test"
        )
        url = f"{self.comments_url}{comment.pk}/"
        self.sign_in(self.owner)
        self.assertEqual(self.client.delete(url).status_code, 403)
        self.sign_in(self.member)
        removed = self.client.delete(url)
        self.assertEqual(removed.status_code, 204)
        self.assertEqual(removed.content, b"")

    def test_comment_cannot_be_deleted_through_another_task(self):
        """Require the comment to belong to the requested task."""
        comment = Comment.objects.create(
            task=self.task, author=self.member, content="Delete test"
        )
        self.sign_in(self.member)
        another_task = self.add_task(title="Another task")
        wrong_url = self.task_url(another_task) + f"comments/{comment.pk}/"
        self.assertEqual(self.client.delete(wrong_url).status_code, 404)
        self.assertTrue(Comment.objects.filter(pk=comment.pk).exists())
