from django.urls import path

from . import views

urlpatterns = [
    path("", views.overview, name="hydration"),
    path("new/", views.edit, name="hydration-new"),
    path("<int:pk>/correct/", views.edit, name="hydration-correct"),
    path("goal/", views.edit, {"kind": "goal"}, name="hydration-goal"),
    path("reminder/", views.edit, {"kind": "reminder"}, name="hydration-reminder"),
    path("reminder/status/", views.status, name="hydration-status"),
    path("reminder/dismiss/", views.dismiss, name="hydration-dismiss"),
]
