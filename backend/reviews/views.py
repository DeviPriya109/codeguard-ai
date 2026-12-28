"""Reads requests and sends answers. Every query starts from the signed-in user, so other people's data is "not found"."""

from django.db import IntegrityError, connection, transaction
from django.shortcuts import get_object_or_404
from rest_framework import serializers, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from analysis.risk_model import MODEL
from analysis.rules import RULES
from config.errors import Conflict
from reviews import services
from reviews.models import Dismissal, Finding, Project, Review, SourceFile
from reviews.uploads import read_uploads


def messages(missing: str, too_long: str) -> dict:
    return {"blank": missing, "required": missing, "null": missing, "max_length": too_long}


class ProjectInput(serializers.Serializer):
    name = serializers.CharField(
        max_length=100, error_messages=messages("Enter a project name.", "The name can have up to 100 characters."))


class ReviewInput(serializers.Serializer):
    label = serializers.CharField(
        max_length=100, error_messages=messages("Give the review a label.", "The label can have up to 100 characters."))


class DismissalInput(serializers.Serializer):
    reason = serializers.ChoiceField(
        Dismissal.Reason, error_messages={"required": "Choose a reason.", "invalid_choice": "Choose a reason."})
    note = serializers.CharField(
        max_length=300, error_messages=messages("Add a short note.", "The note can have up to 300 characters."))


def valid(form: serializers.Serializer) -> dict:
    form.is_valid(raise_exception=True)
    return form.validated_data


class ProjectsView(APIView):
    def get(self, request):
        projects = list(request.user.projects.order_by("name"))
        history = services.history_json(projects)
        return Response([{
            "id": p.id, "name": p.name, "reviewCount": len(history[p.id]), "latest": history[p.id][-1] if history[p.id] else None,
        } for p in projects])

    def post(self, request):
        name = valid(ProjectInput(data=request.data))["name"]
        try:
            with transaction.atomic():
                project = request.user.projects.create(name=name)
        except IntegrityError as e:
            raise Conflict("You already have a project with this name.") from e
        return Response({"id": project.id, "name": project.name}, status=status.HTTP_201_CREATED)


class ProjectView(APIView):
    def get(self, request, project_id):
        project = get_object_or_404(Project, id=project_id, owner=request.user)
        return Response({"id": project.id, "name": project.name, "reviews": services.history_json([project])[project.id]})

    def delete(self, request, project_id):
        get_object_or_404(Project, id=project_id, owner=request.user).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class CreateReviewView(APIView):
    def post(self, request, project_id):
        project = get_object_or_404(Project, id=project_id, owner=request.user)
        label = valid(ReviewInput(data=request.data))["label"]
        review = services.create_review(project, label, read_uploads(request.FILES.getlist("files")))
        return Response(services.review_json(review), status=status.HTTP_201_CREATED)


class ReviewView(APIView):
    def get(self, request, review_id):
        review = get_object_or_404(Review.objects.select_related("project"), id=review_id, project__owner=request.user)
        return Response(services.review_json(review))


class FileView(APIView):
    def get(self, request, file_id):
        files = SourceFile.objects.select_related("review__project")
        return Response(services.file_json(get_object_or_404(files, id=file_id, review__project__owner=request.user)))


class DismissalView(APIView):
    def _find(self, request, finding_id) -> tuple[Project, str]:
        findings = Finding.objects.select_related("file__review__project")
        finding = get_object_or_404(findings, id=finding_id, file__review__project__owner=request.user)
        return finding.file.review.project, finding.fingerprint

    def put(self, request, finding_id):
        project, fingerprint = self._find(request, finding_id)
        decision = valid(DismissalInput(data=request.data))
        Dismissal.objects.update_or_create(project=project, fingerprint=fingerprint, defaults=decision)
        return Response(status=status.HTTP_204_NO_CONTENT)

    def delete(self, request, finding_id):
        project, fingerprint = self._find(request, finding_id)
        project.dismissals.filter(fingerprint=fingerprint).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class AboutView(APIView):
    def get(self, request):
        rules = [{"rule": key, "severity": r.severity.value, "category": r.category, "title": r.title, "why": r.why, "fix": r.fix}
                 for key, r in RULES.items()]
        return Response({"rules": rules, "trainedOnFiles": MODEL["trainedOnFiles"], "trainedOnProjects": MODEL["trainedOnProjects"],
                         "aucOnUnseenProjects": MODEL["aucOnUnseenProjects"]})


class HealthView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        connection.ensure_connection()
        return Response({"status": "ok"})
