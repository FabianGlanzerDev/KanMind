"""Routes for the Kanban API."""

from django.urls import path

from .views import BoardViewSet, EmailCheckView, TaskViewSet

board_list = BoardViewSet.as_view({"get": "list", "post": "create"})
board_detail = BoardViewSet.as_view(
    {"get": "retrieve", "patch": "partial_update", "delete": "destroy"}
)

new_task = TaskViewSet.as_view({"post": "create"})
task_detail = TaskViewSet.as_view({"patch": "partial_update"})

urlpatterns = [
    path("boards/", board_list, name="board-list"),
    path("boards/<int:pk>/", board_detail, name="board-detail"),
    path("email-check/", EmailCheckView.as_view(), name="email-check"),
    path("tasks/", new_task, name="task-create"),
    path("tasks/<int:pk>/", task_detail, name="task-detail"),
]
