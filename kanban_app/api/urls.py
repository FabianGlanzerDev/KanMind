"""Routes below /api/ for the Kanban features."""

from django.urls import path

from .views import (
    BoardViewSet,
    CommentViewSet,
    EmailCheckView,
    PersonalTaskList,
    TaskViewSet,
)

board_list = BoardViewSet.as_view({"get": "list", "post": "create"})
board_detail = BoardViewSet.as_view(
    {"get": "retrieve", "patch": "partial_update", "delete": "destroy"}
)
new_task = TaskViewSet.as_view({"post": "create"})
task_detail = TaskViewSet.as_view(
    {"patch": "partial_update", "delete": "destroy"}
)
comments = CommentViewSet.as_view({"get": "list", "post": "create"})
comment_detail = CommentViewSet.as_view({"delete": "destroy"})

urlpatterns = [
    path("boards/", board_list, name="board-list"),
    path("boards/<int:pk>/", board_detail, name="board-detail"),
    path("email-check/", EmailCheckView.as_view(), name="email-check"),
    path("tasks/", new_task, name="task-create"),
    path(
        "tasks/assigned-to-me/",
        PersonalTaskList.as_view(),
        name="tasks-assigned-to-me",
    ),
    path(
        "tasks/reviewing/",
        PersonalTaskList.as_view(assignment="reviewer"),
        name="tasks-reviewing",
    ),
    path("tasks/<str:pk>/", task_detail, name="task-detail"),
    path("tasks/<int:task_id>/comments/", comments, name="task-comments"),
    path(
        "tasks/<str:task_id>/comments/<str:comment_id>/",
        comment_detail,
        name="task-comment-detail",
    ),
]
