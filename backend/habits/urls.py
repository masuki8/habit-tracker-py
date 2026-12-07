from django.urls import include, path
from rest_framework.routers import SimpleRouter
from habits.views import HabitViewSet, RecordViewSet

router = SimpleRouter()
router.register("habits", HabitViewSet, basename="habit")
router.register("records", RecordViewSet, basename="record")
urlpatterns = [path("", include(router.urls))]
