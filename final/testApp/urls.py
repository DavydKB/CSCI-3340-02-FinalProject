from django.urls import path
from . import views
from django.contrib.auth import views as auth_views
from .forms import *

urlpatterns = [
    path("", views.home, name = "home"),
    path("feed/", views.feed, name = "feed"),
    path("post/<int:post_id>/", views.post_detail, name = "post_detail"),
    path("post/<int:post_id>/comment/", views.add_comment, name = "add_comment"),
    path("settings/", views.settings, name="settings"),
    path("search/", views.search, name="search"),
    path("users/<str:username>/", views.user_detail, name="user_detail"),
    path("events/", views.events, name = "event_page"),
    path("events/<int:event_id>/", views.event_detail, name="event_detail"),
    path("events/<int:event_id>/edit/", views.edit_event, name="edit_event"),
    path("events/<int:event_id>/join/", views.join_event, name="join_event"),
    path("events/<int:event_id>/leave/", views.leave_event, name="leave_event"),
    path("events/<int:event_id>/delete/", views.delete_event, name="delete_event"),
    path("clubs/", views.clubs, name = "club_search"),
    path("clubs/<int:club_id>/", views.club_detail, name="club_detail"),
    path("clubs/<int:club_id>/edit/", views.edit_club, name="edit_club"),
    path("clubs/<int:club_id>/join/", views.join_club, name="join_club"),
    path("clubs/<int:club_id>/leave/", views.leave_club, name="leave_club"),
    path("clubs/<int:club_id>/members/<int:user_id>/remove/", views.remove_club_member, name="remove_club_member"),
    path("login/", auth_views.LoginView.as_view(template_name = "testApp/login/home.html", authentication_form=CustomLoginForm), name = "login"),
    path("logout/", auth_views.LogoutView.as_view(), name = "logout"),
    path("register/", views.register, name = "register"),
    path("password-reset/", auth_views.PasswordResetView.as_view(
        template_name="testApp/login/password_reset.html",
        email_template_name="testApp/login/password_reset_email.html",
        success_url="/password-reset/done/"),
        name="password_reset"),
    path("password-reset/done/", auth_views.PasswordResetDoneView.as_view(
        template_name="testApp/login/password_reset_done.html"),
        name="password_reset_done"),
    path("password-reset-confirm/<uidb64>/<token>/", auth_views.PasswordResetConfirmView.as_view(
        template_name="testApp/login/password_reset_confirm.html",
        success_url="/password-reset-complete/"), name="password_reset_confirm"),
    path("password-reset-complete/", auth_views.PasswordResetCompleteView.as_view(
        template_name="testApp/login/password_reset_complete.html"),
        name="password_reset_complete"),
    path("like/<int:post_id>/", views.like_post, name="like_post"),
    path("like-comment/<int:comment_id>/", views.like_comment, name="like_comment"),
    path("messages/", views.inbox, name="inbox"),
    path("messages/<int:conversation_id>/", views.chat_detail, name="chat_detail"),
    path("messages/<int:conversation_id>/updates/", views.get_messages, name="get_messages"),
    path("compose/post/", views.feed, name="compose_post"),
    path("messages/<int:conversation_id>/manage/", views.manage_group, name="manage_group"),
]