from django.urls import path

from . import views

urlpatterns = [
    path("notifications/", views.InboxView.as_view(), name="notifications"),
    path("notifications/unread/", views.UnreadView.as_view(), name="notifications-unread"),
    path("notifications/read/", views.MarkReadView.as_view(), name="notifications-read"),
    path("notifications/preferences/", views.PreferencesView.as_view(), name="notifications-preferences"),
    path("notifications/devices/", views.DevicesView.as_view(), name="notifications-devices"),
    path("notifications/test/", views.TestPushView.as_view(), name="notifications-test"),
]
