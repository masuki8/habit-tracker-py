from django.urls import include, path
from rest_framework.routers import SimpleRouter
from habits.views import HabitViewSet, RecordViewSet, TemplateViewSet

router = SimpleRouter()
router.register("me/habits", HabitViewSet, basename="habit")
router.register("me/records", RecordViewSet, basename="record")
router.register("me/templates", TemplateViewSet, basename="template")
urlpatterns = [path("", include(router.urls))]
