from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.password_validation import validate_password
from django.db import IntegrityError, transaction
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from rest_framework import serializers, status
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts import login_limit
from accounts.models import User
from config.errors import Conflict

INVALID_EMAIL = {"blank": "Enter your email.", "required": "Enter your email.", "invalid": "Enter a valid email."}


class RegisterInput(serializers.Serializer):
    fullName = serializers.CharField(max_length=100, error_messages={
        "blank": "Enter your name.", "required": "Enter your name.", "max_length": "The name is too long."})
    email = serializers.EmailField(max_length=254, error_messages=INVALID_EMAIL)
    password = serializers.CharField(max_length=128, trim_whitespace=False, validators=[validate_password])


class LoginInput(serializers.Serializer):
    email = serializers.CharField(max_length=254)
    password = serializers.CharField(max_length=128, trim_whitespace=False)


def to_json(user: User) -> dict:
    return {"id": user.id, "fullName": user.full_name, "email": user.email}


# REST framework checks the CSRF token only for signed-in users, so these two pages ask for it themselves.
@method_decorator(csrf_protect, name="dispatch")
class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        form = RegisterInput(data=request.data)
        form.is_valid(raise_exception=True)
        data = form.validated_data
        try:
            with transaction.atomic():
                user = User.objects.create_user(data["email"], data["fullName"], data["password"])
        except IntegrityError as e:  # the database decides, so two requests at the same moment are safe
            raise Conflict("An account with this email already exists.") from e
        login(request, user)
        return Response(to_json(user), status=status.HTTP_201_CREATED)


@method_decorator(csrf_protect, name="dispatch")
class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        form = LoginInput(data=request.data)
        form.is_valid(raise_exception=True)
        email = form.validated_data["email"].strip().lower()
        address = client_address(request)
        login_limit.check(email, address)
        user = authenticate(request, username=email, password=form.validated_data["password"])
        if user is None:  # the same answer for an unknown email and a wrong password
            login_limit.add_failure(email, address)
            raise AuthenticationFailed("Email or password is incorrect.")
        login_limit.reset(email, address)
        login(request, user)  # also changes the session id, so an id planted earlier is useless
        return Response(to_json(user))


class LogoutView(APIView):
    def post(self, request):
        logout(request)
        return Response(status=status.HTTP_204_NO_CONTENT)


@method_decorator(ensure_csrf_cookie, name="dispatch")
class CsrfView(APIView):
    """Sends the CSRF cookie before the first form is submitted."""

    permission_classes = [AllowAny]

    def get(self, request):
        return Response(status=status.HTTP_204_NO_CONTENT)


class MeView(APIView):
    def get(self, request):
        return Response(to_json(request.user))


def client_address(request) -> str:
    """nginx overwrites this header, and only nginx can reach the app, so a visitor cannot fake it."""
    return request.headers.get("X-Forwarded-For") or request.META["REMOTE_ADDR"]
