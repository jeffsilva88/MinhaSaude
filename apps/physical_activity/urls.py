from django.urls import path

from . import views

urlpatterns = [
    path("", views.overview, name="activities"),
    path("new/", views.edit, name="activity-new"),
    path("<int:pk>/correct/", views.edit, name="activity-correct"),
    path("goals/<str:kind>/", views.edit, name="activity-goal"),
]
