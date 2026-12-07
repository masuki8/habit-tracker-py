from django.urls import path, include
from rest_framework.routers import DefaultRouter

from habits import views

# Create a router and register our ViewSets with it.
router = DefaultRouter()
router.register(r"", views.HabitViewSet, basename="habit")

# The API URLs are now determined automatically by the router.
urlpatterns = [
    path("", include(router.urls)),
]
