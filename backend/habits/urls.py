from django.urls import path
from habits import views
from rest_framework.urlpatterns import format_suffix_patterns

urlpatterns = [
    path("", views.HabitList.as_view()),
    path("<int:pk>/", views.HabitDetail.as_view()),
]

urlpatterns = format_suffix_patterns(urlpatterns)
