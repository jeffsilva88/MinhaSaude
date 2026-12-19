from django.urls import path

from . import views

urlpatterns = [
    path("", views.overview, name="glucose"),
    path("profile/", views.edit, {"setup": True}, name="glucose-profile"),
    path("new/", views.edit, name="glucose-new"),
    path("<int:pk>/correct/", views.edit, name="glucose-correct"),
]
