from django.urls import path

from . import views

urlpatterns = [
    path("feed/", views.FeedView.as_view(), name="feed"),
    path("feed/<int:pk>/", views.PostDetailView.as_view(), name="feed-post"),
    path("feed/<int:pk>/cheer/", views.CheerView.as_view(), name="feed-cheer"),
    path("feed/<int:pk>/report/", views.ReportPostView.as_view(), name="feed-report"),
    path("users/<str:username>/block/", views.BlockView.as_view(), name="user-block"),
    path("chat/status/", views.ChatStatusView.as_view(), name="chat-status"),
    path("chat/conversations/", views.ConversationsView.as_view(), name="chat-conversations"),
    path("chat/conversations/<int:pk>/messages/", views.MessagesView.as_view(), name="chat-messages"),
    path("chat/messages/<int:pk>/report/", views.ReportMessageView.as_view(), name="chat-report"),
]
