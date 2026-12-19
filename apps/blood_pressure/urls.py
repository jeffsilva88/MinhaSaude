from django.urls import path

from . import views

urlpatterns = [
    path("", views.overview, name="pressure"),
    path("profile/", views.edit, {"setup": True}, name="pressure-profile"),
    path("new/", views.edit, name="pressure-new"),
    path("<int:pk>/correct/", views.edit, name="pressure-correct"),
]
