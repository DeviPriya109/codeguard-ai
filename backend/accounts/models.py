from django.contrib.auth.models import AbstractBaseUser, BaseUserManager
from django.db import models
from django.db.models.functions import Lower


class UserManager(BaseUserManager):
    def create_user(self, email: str, full_name: str, password: str) -> "User":
        user = self.model(email=email.strip().lower(), full_name=full_name)
        user.set_password(password)  # stores an Argon2 hash
        user.save()
        return user


class User(AbstractBaseUser):
    """Signs in with an email. There are no roles: everyone sees only their own projects."""

    email = models.EmailField(unique=True)
    full_name = models.CharField(max_length=100)
    created_at = models.DateTimeField(auto_now_add=True)

    objects = UserManager()
    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["full_name"]

    class Meta:
        constraints = [models.CheckConstraint(condition=models.Q(email=Lower("email")), name="email_is_lowercase")]

    def __str__(self):
        return self.email


class FailedLogin(models.Model):
    """Kept in the database, so the limit also holds when several server processes run."""

    email = models.CharField(max_length=254)
    address = models.GenericIPAddressField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [models.Index(fields=["email", "address", "created_at"])]

    def __str__(self):
        return f"{self.email} at {self.created_at}"
