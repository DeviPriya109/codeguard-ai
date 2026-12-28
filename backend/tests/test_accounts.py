from datetime import timedelta

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import FailedLogin, User
from tests.conftest import PASSWORD, Client

LOGIN = {"email": "asha@example.com", "password": PASSWORD}


def test_register_sign_out_and_sign_in(user):
    assert user.get("/api/auth/me").json()["fullName"] == "Asha Rao"
    assert User.objects.get().password.startswith("argon2")
    assert user.send("post", "/auth/logout").status_code == 204
    assert user.get("/api/auth/me").status_code == 401
    assert user.send("post", "/auth/login", LOGIN | {"email": " ASHA@Example.com "}).status_code == 200


def test_session_cookie_is_protected(user):
    assert user.cookies["sessionid"]["httponly"]
    assert user.cookies["sessionid"]["samesite"] == "Lax"


@pytest.mark.parametrize(("change", "message"), [
    ({"fullName": " "}, "Enter your name."),
    ({"email": "nope"}, "Enter a valid email."),
    ({"password": "short"}, "This password is too short. It must contain at least 8 characters."),
    ({"password": "password123"}, "This password is too common."),
])
def test_register_explains_invalid_input(db, change, message):
    body = {"fullName": "Asha", "email": "a@example.com", "password": PASSWORD} | change
    response = Client().send("post", "/auth/register", body)
    assert (response.status_code, response.json()["detail"]) == (422, message)


def test_email_is_used_once_in_any_case(user):
    response = Client().send("post", "/auth/register", {"fullName": "B", "email": "ASHA@example.com", "password": PASSWORD})
    assert response.status_code == 409


def test_unknown_email_and_wrong_password_look_the_same(user):
    answers = [Client().send("post", "/auth/login", LOGIN | change) for change in ({"password": "wrong"}, {"email": "x@example.com"})]
    assert [a.status_code for a in answers] == [401, 401]
    assert answers[0].json() == answers[1].json()


def test_five_failures_block_the_login_for_15_minutes(user):
    visitor = Client()
    for _ in range(5):
        assert visitor.send("post", "/auth/login", LOGIN | {"password": "wrong"}).status_code == 401
    assert visitor.send("post", "/auth/login", LOGIN).status_code == 429
    FailedLogin.objects.update(created_at=timezone.now() - timedelta(minutes=16))
    assert visitor.send("post", "/auth/login", LOGIN).status_code == 200


def test_requests_without_csrf_token_are_refused(user):
    user.cookies["csrftoken"] = ""
    assert user.send("post", "/projects", {"name": "X"}).status_code == 403
    for path in ("login", "register"):
        assert APIClient(enforce_csrf_checks=True).post(f"/api/auth/{path}", LOGIN, format="json").status_code == 403


def test_pages_need_a_signed_in_user(db):
    for path in ("/projects", "/projects/1", "/reviews/1", "/files/1", "/about", "/auth/me"):
        assert APIClient().get(f"/api{path}").status_code == 401
    assert APIClient().get("/api/health").json() == {"status": "ok"}
