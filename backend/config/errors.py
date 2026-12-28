"""Gives every error the same shape: {"detail": "..."}."""

from django.http import JsonResponse
from rest_framework.exceptions import APIException, ValidationError
from rest_framework.views import exception_handler


class Conflict(APIException):
    status_code = 409


class TooLarge(APIException):
    status_code = 413


class TooManyAttempts(APIException):
    status_code = 429


def handle(error, context):
    response = exception_handler(error, context)
    if response is not None and isinstance(error, ValidationError):
        response.data = {"detail": _first_message(error.detail)}
        response.status_code = 422
    return response


def _first_message(detail) -> str:
    """Django REST framework groups messages by field. The page shows one at a time."""
    while isinstance(detail, dict | list):
        detail = next(iter(detail.values() if isinstance(detail, dict) else detail))
    return str(detail)


def bad_request(request, exception):
    return JsonResponse({"detail": "The request is not valid."}, status=400)


def not_found(request, exception):
    return JsonResponse({"detail": "Not found."}, status=404)


def server_error(request):
    return JsonResponse({"detail": "Something went wrong on the server. Please try again."}, status=500)
