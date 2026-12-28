"""Reads .py files and .zip archives. Nothing is written to disk or run."""

import zipfile
import zlib
from typing import BinaryIO

from django.conf import settings
from django.core.files.uploadedfile import UploadedFile
from rest_framework.exceptions import ValidationError

from config.errors import TooLarge

MAX_FILES = 300
MAX_FILE_BYTES = 512 * 1024
MAX_TOTAL_BYTES = 10 * 1024 * 1024
MAX_PATH = 500
# Installed packages and copies made by macOS are not the user's own code.
SKIPPED_FOLDERS = {"__MACOSX", "node_modules", "site-packages", ".venv", "venv", ".git"}


class Collector:
    """Counts the bytes that were really read. A small zip can unpack to gigabytes,
    and the sizes written inside it cannot be trusted."""

    def __init__(self):
        self.files: dict[str, str] = {}
        self.total_bytes = 0

    def add(self, path: str, stream: BinaryIO) -> None:
        if len(self.files) == MAX_FILES:
            raise ValidationError(f"A review can have up to {MAX_FILES} Python files.")
        if len(path) > MAX_PATH:
            raise ValidationError(f"A file path can have up to {MAX_PATH} characters.")
        if path in self.files:
            raise ValidationError(f"Two files are called {path}. Use a .zip to keep the folders.")
        content = stream.read(MAX_FILE_BYTES + 1)
        self.total_bytes += len(content)
        if len(content) > MAX_FILE_BYTES:
            raise ValidationError(f"{path} is larger than 512 KB.")
        if self.total_bytes > MAX_TOTAL_BYTES:
            raise ValidationError("The unpacked files are larger than 10 MB.")
        # PostgreSQL cannot store the character NUL.
        self.files[path] = content.decode("utf-8-sig", errors="replace").replace("\0", "\ufffd")


def read_uploads(uploads: list[UploadedFile]) -> dict[str, str]:
    """Returns path -> source text, in path order."""
    if sum(upload.size for upload in uploads) > settings.MAX_UPLOAD_BYTES:
        raise TooLarge("Uploads can be up to 5 MB.")
    collector = Collector()
    for upload in uploads:
        if upload.name.endswith(".zip"):
            _read_zip(upload, collector)
        elif upload.name.endswith(".py"):
            collector.add(upload.name, upload)
        else:
            raise ValidationError("Upload .py files or a .zip that contains them.")
    if not collector.files:
        raise ValidationError("No Python files were found in the upload.")
    return dict(sorted(collector.files.items()))


def _read_zip(upload: UploadedFile, collector: Collector) -> None:
    try:
        with zipfile.ZipFile(upload) as archive:
            for entry in archive.infolist():
                if entry.filename.endswith(".py") and not SKIPPED_FOLDERS.intersection(entry.filename.split("/")):
                    with archive.open(entry) as stream:
                        collector.add(entry.filename, stream)
    except (zipfile.BadZipFile, zlib.error, EOFError, OSError) as e:
        raise ValidationError("This .zip file is damaged.") from e
    except (RuntimeError, NotImplementedError) as e:  # needs a password, or uses a rare compression
        raise ValidationError("This .zip file cannot be opened. Create it again without a password.") from e
