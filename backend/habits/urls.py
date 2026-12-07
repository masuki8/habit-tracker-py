from django.urls import include, path
from rest_framework.routers import SimpleRouter
from habits.views import HabitViewSet, RecordViewSet, TemplateViewSet

router = SimpleRouter()
router.register("habits", HabitViewSet, basename="habit")
router.register("records", RecordViewSet, basename="record")
router.register("templates", TemplateViewSet, basename="template")
urlpatterns = [path("", include(router.urls))]
