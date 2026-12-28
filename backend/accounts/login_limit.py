"""Slows down password guessing: 5 wrong passwords for one email and address, then 15 minutes of waiting."""

from datetime import timedelta

from django.utils import timezone

from accounts.models import FailedLogin
from config.errors import TooManyAttempts

MAX_FAILURES = 5
WINDOW = timedelta(minutes=15)


def check(email: str, address: str) -> None:
    FailedLogin.objects.filter(created_at__lt=timezone.now() - WINDOW).delete()
    if FailedLogin.objects.filter(email=email, address=address).count() >= MAX_FAILURES:
        raise TooManyAttempts("Too many attempts. Try again in 15 minutes.")


def add_failure(email: str, address: str) -> None:
    FailedLogin.objects.create(email=email, address=address)


def reset(email: str, address: str) -> None:
    FailedLogin.objects.filter(email=email, address=address).delete()
