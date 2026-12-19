from django.urls import path

from . import views

urlpatterns = [
    path("weight/", views.overview, name="metrics"),
    path("<str:kind>/new/", views.edit, name="metric-new"),
    path("<str:kind>/<int:pk>/correct/", views.edit, name="metric-correct"),
]
