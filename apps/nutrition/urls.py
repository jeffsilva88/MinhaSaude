from django.urls import path

from . import views

urlpatterns = [
    path("", views.overview, name="nutrition"),
    path("catalog/", views.catalog, name="food-catalog"),
    path("planning/", views.planning, name="planning"),
    path("<str:kind>/new/", views.edit, name="nutrition-new"),
    path("meal/<int:pk>/photo/", views.photo, name="meal-photo"),
    path(
        "meal/<int:pk>/correct/",
        views.edit,
        {"kind": "meal", "action": "correct"},
        name="meal-correct",
    ),
    path(
        "meal/<int:pk>/copy/",
        views.edit,
        {"kind": "meal", "action": "copy"},
        name="meal-copy",
    ),
    path(
        "recipe/<int:pk>/cook/",
        views.edit,
        {"kind": "meal", "action": "cook"},
        name="recipe-cook",
    ),
    path(
        "food/<int:pk>/portion/",
        views.edit,
        {"kind": "portion", "action": "portion"},
        name="portion-new",
    ),
    path("food/<int:pk>/<str:action>/", views.food_action, name="food-action"),
]
