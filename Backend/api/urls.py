from django.urls import re_path, path

from . import views

urlpatterns = [
    re_path(r'^auth/signup/?$', views.signup),
    re_path(r'^auth/login/?$', views.login),
    re_path(r'^auth/logout/?$', views.logout),
    re_path(r'^auth/me/?$', views.me),
    re_path(r'^projects/?$', views.projects),
    re_path(r'^projects/(?P<project_id>\d+)/?$', views.project_update),
    re_path(r'^projects/(?P<project_id>\d+)/add-member/?$', views.project_add_member),
    re_path(r'^projects/(?P<project_id>\d+)/tasks/?$', views.project_create_task),
    re_path(r'^projects/(?P<project_id>\d+)/tasks/(?P<task_id>\d+)/?$', views.project_task_update_delete),
    re_path(r'^projects/(?P<project_id>\d+)/tasks/(?P<task_id>\d+)/complete/?$', views.project_task_complete),
    re_path(r'^projects/(?P<project_id>\d+)/tasks/(?P<task_id>\d+)/subtasks/?$', views.project_task_create_subtask),
    re_path(r'^projects/(?P<project_id>\d+)/tasks/(?P<task_id>\d+)/subtasks/(?P<subtask_id>\d+)/?$', views.project_task_subtask_update_delete),
    re_path(r'^notifications/?$', views.notifications),
    re_path(r'^notifications/(?P<notification_id>\d+)/mark-read/?$', views.mark_notification_read),
    re_path(r'^notifications/clear-read/?$', views.clear_read_notifications),
    re_path(r'^assistant/chat/?$', views.assistant_chat),
]
