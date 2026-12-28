from django.conf import settings
from django.db import models
from django.db.models import CheckConstraint, Q, UniqueConstraint

from analysis.rules import RULES


class Project(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="projects")
    name = models.CharField(max_length=100)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [UniqueConstraint(fields=["owner", "name"], name="project_name_once_per_owner")]

    def __str__(self):
        return self.name


class Review(models.Model):
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="reviews")
    label = models.CharField(max_length=100)
    fixed_findings = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.label


class SourceFile(models.Model):
    review = models.ForeignKey(Review, on_delete=models.CASCADE, related_name="files")
    path = models.CharField(max_length=500)
    content = models.TextField()
    parsed = models.BooleanField()
    lines_of_code = models.PositiveIntegerField(default=0)
    functions = models.PositiveIntegerField(default=0)
    max_complexity = models.PositiveIntegerField(default=0)
    max_nesting = models.PositiveIntegerField(default=0)
    longest_function = models.PositiveIntegerField(default=0)
    risk_percentile = models.PositiveSmallIntegerField(null=True)

    class Meta:
        constraints = [
            UniqueConstraint(fields=["review", "path"], name="path_once_per_review"),
            # A file that could not be parsed was not measured, so it must not have a risk value.
            CheckConstraint(condition=Q(parsed=True, risk_percentile__range=(0, 100)) | Q(parsed=False, risk_percentile=None),
                            name="risk_only_for_parsed_files"),
        ]

    def __str__(self):
        return self.path


class Finding(models.Model):
    file = models.ForeignKey(SourceFile, on_delete=models.CASCADE, related_name="findings")
    rule = models.CharField(max_length=50)
    line = models.PositiveIntegerField()
    message = models.CharField(max_length=500)
    # Identifies the same problem in later reviews, even when it moves to another line.
    fingerprint = models.CharField(max_length=64)
    is_new = models.BooleanField()

    class Meta:
        ordering = ["line", "id"]

    def __str__(self):
        return f"{self.rule} on line {self.line}"

    @property
    def severity(self) -> str:
        return RULES[self.rule].severity.value


class Dismissal(models.Model):
    """Belongs to the project, not to one review, so a decision carries over to the next review."""

    class Reason(models.TextChoices):
        FALSE_POSITIVE = "FALSE_POSITIVE"
        ACCEPTED_RISK = "ACCEPTED_RISK"

    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="dismissals")
    fingerprint = models.CharField(max_length=64)
    reason = models.CharField(max_length=30, choices=Reason)
    note = models.CharField(max_length=300)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [UniqueConstraint(fields=["project", "fingerprint"], name="one_decision_per_finding")]

    def __str__(self):
        return f"{self.reason}: {self.note}"
