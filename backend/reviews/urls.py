from django.urls import path

from reviews import views

urlpatterns = [
    path("projects", views.ProjectsView.as_view()),
    path("projects/<int:project_id>", views.ProjectView.as_view()),
    path("projects/<int:project_id>/reviews", views.CreateReviewView.as_view()),
    path("reviews/<int:review_id>", views.ReviewView.as_view()),
    path("files/<int:file_id>", views.FileView.as_view()),
    path("findings/<int:finding_id>/dismissal", views.DismissalView.as_view()),
    path("about", views.AboutView.as_view()),
    path("health", views.HealthView.as_view()),
]
