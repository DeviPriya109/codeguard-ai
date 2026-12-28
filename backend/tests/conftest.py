import io
import zipfile

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APIClient

PASSWORD = "a-long-passphrase"


class Client(APIClient):
    """A browser with its own session. CSRF checks are on, as in real use."""

    def __init__(self):
        super().__init__(enforce_csrf_checks=True)
        self.get("/api/auth/csrf")

    def request(self, **kwargs):
        if "csrftoken" in self.cookies:
            kwargs["HTTP_X_CSRFTOKEN"] = self.cookies["csrftoken"].value
        return super().request(**kwargs)

    def send(self, method: str, path: str, body: dict | None = None):
        return getattr(self, method)(f"/api{path}", body, format="json")

    def project(self, name: str = "Shop") -> int:
        return self.send("post", "/projects", {"name": name}).json()["id"]

    def review(self, project: int, files: dict[str, str | bytes], label: str = "v1"):
        uploads = [SimpleUploadedFile(name, text if isinstance(text, bytes) else text.encode()) for name, text in files.items()]
        return self.post(f"/api/projects/{project}/reviews", {"label": label, "files": uploads}, format="multipart")


def make_zip(files: dict[str, str]) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, text in files.items():
            archive.writestr(name, text)
    return buffer.getvalue()


@pytest.fixture
def new_user(db):
    def create(email: str) -> Client:
        client = Client()
        response = client.send("post", "/auth/register", {"fullName": "Asha Rao", "email": email, "password": PASSWORD})
        assert response.status_code == 201, response.content
        return client
    return create


@pytest.fixture
def user(new_user) -> Client:
    return new_user("asha@example.com")
