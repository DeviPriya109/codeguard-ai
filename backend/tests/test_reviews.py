import threading

import pytest
from django.db import connection

from reviews import uploads
from reviews.models import Project, Review
from tests.conftest import make_zip

BAD = "import hashlib\n\n\ndef key(data):\n    return hashlib.md5(data)\n"
SECRET = "API_KEY = 'a8f5f167f44f'\n"


def test_first_review_lists_findings_but_nothing_is_new(user):
    review = user.review(user.project(), {"a.py": BAD}).json()
    assert review["passed"] is False
    assert review["open"] == {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 0, "LOW": 0}
    assert (review["newFindings"], review["fixedFindings"]) == (0, 0)
    assert review["findings"][0]["line"] == 5
    assert review["files"][0]["functions"] == 1


def test_moved_code_is_not_new_and_fixed_code_is_counted(user):
    project = user.project()
    user.review(project, {"a.py": BAD + SECRET})
    review = user.review(project, {"a.py": "# moved\n\n" + BAD + "eval(text)\n"}).json()
    assert {f["rule"]: f["isNew"] for f in review["findings"]} == {"WEAK_CRYPTO": False, "CODE_EXECUTION": True}
    assert (review["newFindings"], review["fixedFindings"]) == (1, 1)


def test_a_second_copy_of_the_same_line_is_new(user):
    project = user.project()
    user.review(project, {"a.py": "eval(x)\n"})
    assert user.review(project, {"a.py": "eval(x)\neval(x)\n"}).json()["newFindings"] == 1


def test_leaving_a_file_out_does_not_fix_it(user):
    project = user.project()
    user.review(project, {"a.py": BAD, "b.py": SECRET})
    assert user.review(project, {"a.py": BAD}).json()["fixedFindings"] == 0


def test_dismissal_needs_a_reason_carries_over_and_can_be_undone(user):
    project = user.project()
    finding = user.review(project, {"a.py": BAD}).json()["findings"][0]["id"]
    path = f"/findings/{finding}/dismissal"
    assert user.send("put", path, {"reason": "ACCEPTED_RISK", "note": " "}).json()["detail"] == "Add a short note."
    assert user.send("put", path, {"reason": "BORED", "note": "x"}).json()["detail"] == "Choose a reason."
    assert user.send("put", path, {"reason": "ACCEPTED_RISK", "note": "Only a cache key"}).status_code == 204

    later = user.review(project, {"a.py": BAD}).json()
    assert later["passed"] is True
    assert later["findings"][0]["dismissal"] == {"reason": "ACCEPTED_RISK", "note": "Only a cache key"}
    assert user.get("/api/projects").json()[0]["latest"]["passed"] is True

    assert user.send("delete", path).status_code == 204
    assert user.get(f"/api/reviews/{later['id']}").json()["passed"] is False


def test_files_are_ordered_by_findings_then_size(user):
    files = {"clean_small.py": "x = 1\n", "clean_big.py": "x = 1\n" * 300, "high.py": BAD, "critical.py": SECRET, "broken.py": "def ("}
    review = user.review(user.project(), files).json()
    assert [f["path"] for f in review["files"]] == ["critical.py", "high.py", "clean_big.py", "clean_small.py", "broken.py"]
    broken = review["files"][-1]
    assert (broken["parsed"], broken["riskPercentile"]) == (False, None)


def test_history_and_file_page(user):
    project = user.project()
    first = user.review(project, {"a.py": BAD}, "v1").json()
    user.review(project, {"a.py": "x = 1\n"}, "v2")
    history = user.get(f"/api/projects/{project}").json()["reviews"]
    assert [(r["label"], r["passed"], r["fixedFindings"]) for r in history] == [("v1", False, 0), ("v2", True, 1)]
    file = user.get(f"/api/files/{first['files'][0]['id']}").json()
    assert (file["content"], file["reviewLabel"], len(file["findings"])) == (BAD, "v1", 1)


def test_other_people_cannot_see_or_change_anything(user, new_user):
    project = user.project()
    review = user.review(project, {"a.py": BAD}).json()
    finding, file = review["findings"][0]["id"], review["files"][0]["id"]
    other = new_user("ravi@example.com")
    assert other.get("/api/projects").json() == []
    paths = {
        f"/projects/{project}": ("get", "delete"), f"/reviews/{review['id']}": ("get",), f"/files/{file}": ("get",),
        f"/findings/{finding}/dismissal": ("put", "delete"),
    }
    for method, path in [(m, path) for path, methods in paths.items() for m in methods]:
        assert other.send(method, path).status_code == 404, path
    assert other.review(project, {"a.py": BAD}).status_code == 404
    assert Project.objects.count() == 1


def test_project_names_are_checked_and_deleting_removes_everything(user):
    project = user.project()
    assert user.send("post", "/projects", {"name": "Shop"}).status_code == 409
    assert user.send("post", "/projects", {"name": ""}).json()["detail"] == "Enter a project name."
    user.review(project, {"a.py": BAD})
    assert user.send("delete", f"/projects/{project}").status_code == 204
    assert Review.objects.count() == 0


def test_zip_keeps_folders_and_skips_other_files(user):
    archive = make_zip({"shop/a.py": "x = 1", "shop/b.py": BAD, "README.md": "hi", "venv/lib/c.py": BAD, "__MACOSX/a.py": "x"})
    review = user.review(user.project(), {"shop.zip": archive}).json()
    assert [f["path"] for f in review["files"]] == ["shop/b.py", "shop/a.py"]


@pytest.mark.parametrize(("files", "message"), [
    ({"a.txt": "x"}, "Upload .py files or a .zip that contains them."),
    ({"a.zip": b"not a zip"}, "This .zip file is damaged."),
    ({"a.zip": make_zip({"a.md": "x"})}, "No Python files were found in the upload."),
    ({"a.zip": make_zip({"a.py": "#" * (uploads.MAX_FILE_BYTES + 1)})}, "a.py is larger than 512 KB."),
    ({"a.zip": make_zip({f"{i}.py": "#" * uploads.MAX_FILE_BYTES for i in range(21)})}, "The unpacked files are larger than 10 MB."),
    ({"a.zip": make_zip({f"{i}.py": "" for i in range(301)})}, "A review can have up to 300 Python files."),
    ({}, "No Python files were found in the upload."),
])
def test_uploads_that_cannot_be_used_are_explained(user, files, message):
    response = user.review(user.project(), files)
    assert (response.status_code, response.json()["detail"]) == (422, message)


def test_too_large_upload(user):
    assert user.review(user.project(), {"a.py": "#" * (5 * 1024 * 1024 + 1)}).status_code == 413


def test_strange_text_is_stored_safely(user):
    review = user.review(user.project(), {"a.py": b"\xef\xbb\xbfx = 'ok'\n", "b.py": b"x = \x00\xff\n"}).json()
    assert {f["path"]: f["parsed"] for f in review["files"]} == {"a.py": True, "b.py": False}


def test_errors_are_json(user):
    assert user.get("/api/nothing-here").json() == {"detail": "Not found."}
    response = user.post("/api/projects", "{broken", content_type="application/json")
    assert response.status_code == 400
    assert "detail" in response.json()


@pytest.mark.django_db(transaction=True)
def test_two_reviews_at_the_same_moment_are_compared_in_order(new_user):
    user = new_user("asha@example.com")
    project = user.project()

    def upload():
        try:
            user.review(project, {"a.py": BAD})
        finally:
            connection.close()

    threads = [threading.Thread(target=upload) for _ in range(2)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert Review.objects.count() == 2
    second = Review.objects.latest("id")
    assert not second.files.get().findings.get().is_new
