from django.urls import path
from django.contrib.auth import views as auth_views
from . import views
urlpatterns = [
 path("", views.dashboard, name="dashboard"),
 path("accounts/login/", auth_views.LoginView.as_view(template_name="core/login.html"), name="login"),
 path("accounts/logout/", auth_views.LogoutView.as_view(), name="logout"),
 path("accounts/register/", views.register, name="register"),
 path("events/", views.events, name="events"), path("events/new/", views.event_create, name="event_create"),
 path("shifts/", views.shifts, name="shifts"), path("shifts/new/", views.shift_create, name="shift_create"),
 path("shifts/<int:shift_id>/signup/", views.signup, name="signup"),
 path("signups/<int:signup_id>/withdraw/", views.withdraw, name="withdraw"),
 path("signups/<int:signup_id>/attendance/", views.attendance, name="attendance"),
 path("announcements/", views.announcements, name="announcements"),
 path("announcements/new/", views.announcement_create, name="announcement_create"),
 path("audit/", views.audit, name="audit"), path("api/dashboard/", views.dashboard_api, name="dashboard_api"),
]
