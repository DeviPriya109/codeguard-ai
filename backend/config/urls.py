from django.urls import include, path

from config import errors

urlpatterns = [
    path("api/auth/", include("accounts.urls")),
    path("api/", include("reviews.urls")),
]
handler400 = errors.bad_request
handler404 = errors.not_found
handler500 = errors.server_error
