from django.http import FileResponse
from rest_framework import generics, parsers, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.admin_ops.services import log_activity
from apps.core.exceptions import InvalidFileError
from apps.core.permissions import IsOwnerOrAdmin
from apps.subscriptions.services import enforce_feature_flag, enforce_resume_analysis_quota
from .models import Resume, ResumeAnalysis
from .serializers import ResumeSerializer
from .services import extract_text_from_bytes, validate_and_read_resume_file
from .tasks import analyze_resume_task


class ResumeListView(generics.ListAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = ResumeSerializer

    def get_queryset(self):
        return Resume.objects.filter(user=self.request.user).select_related("analysis")


class ResumeUploadView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [parsers.MultiPartParser, parsers.FormParser]

    def post(self, request):
        enforce_resume_analysis_quota(request.user)
        uploaded_file = request.FILES.get("file")
        if not uploaded_file:
            raise InvalidFileError("Please attach a PDF or DOCX file.")

        file_type, sha256_hash, raw_bytes = validate_and_read_resume_file(uploaded_file)
        raw_text = extract_text_from_bytes(file_type, raw_bytes)
        if len(raw_text.strip()) < 20:
            raise InvalidFileError("Could not extract readable text from the uploaded resume.")

        # Mark prior resumes inactive so latest uploaded resume is primary
        Resume.objects.filter(user=request.user, is_active=True).update(is_active=False)

        resume = Resume.objects.create(
            user=request.user,
            original_filename=uploaded_file.name[:255],
            file=uploaded_file,
            file_type=file_type,
            file_size_bytes=uploaded_file.size,
            sha256_hash=sha256_hash,
            is_active=True,
            extraction_status="PENDING",
            raw_text=raw_text,
        )
        ResumeAnalysis.objects.create(resume=resume, status="PENDING")
        log_activity(
            user=request.user,
            event_type="RESUME_UPLOADED",
            entity_type="Resume",
            entity_id=str(resume.id),
            metadata={"filename": resume.original_filename, "file_type": file_type},
        )
        analyze_resume_task.delay(str(resume.id))
        resume.refresh_from_db()
        return Response(ResumeSerializer(resume).data, status=status.HTTP_201_CREATED)


class ResumeDetailView(generics.RetrieveDestroyAPIView):
    permission_classes = [IsAuthenticated, IsOwnerOrAdmin]
    serializer_class = ResumeSerializer
    lookup_field = "id"

    def get_queryset(self):
        return Resume.objects.select_related("analysis")

    def perform_destroy(self, instance):
        if instance.file:
            instance.file.delete(save=False)
        instance.soft_delete()
        log_activity(user=self.request.user, event_type="RESUME_DELETED", entity_type="Resume", entity_id=str(instance.id))


class ResumeDownloadView(APIView):
    permission_classes = [IsAuthenticated, IsOwnerOrAdmin]

    def get(self, request, id):
        resume = Resume.objects.filter(id=id).first()
        if not resume:
            return Response({"error": {"code": "NOT_FOUND", "message": "Resume not found.", "details": {}}}, status=404)
        self.check_object_permissions(request, resume)
        return FileResponse(resume.file.open("rb"), as_attachment=True, filename=resume.original_filename)


class ResumeReanalyzeView(APIView):
    permission_classes = [IsAuthenticated, IsOwnerOrAdmin]

    def post(self, request, id):
        resume = Resume.objects.filter(id=id).first()
        if not resume:
            return Response({"error": {"code": "NOT_FOUND", "message": "Resume not found.", "details": {}}}, status=404)
        self.check_object_permissions(request, resume)
        enforce_feature_flag(request.user, "allow_advanced_resume_analysis", "Advanced resume reanalysis")
        analyze_resume_task.delay(str(resume.id))
        resume.refresh_from_db()
        return Response(ResumeSerializer(resume).data)
