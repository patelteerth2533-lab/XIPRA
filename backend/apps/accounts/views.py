from django.conf import settings
from django.utils import timezone
from rest_framework import parsers, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken
from apps.admin_ops.services import log_activity
from apps.core.exceptions import InvalidFileError
from .models import User, UserProfile
from .serializers import (
    ChangePasswordSerializer,
    LoginSerializer,
    RegisterSerializer,
    UserProfileSerializer,
    UserSummarySerializer,
)
from .services import (
    EMAIL_VERIFY_SALT,
    PASSWORD_RESET_SALT,
    register_candidate,
    send_password_reset_email,
    send_verification_email,
    update_user_skills,
    verify_signed_token,
)


def _set_refresh_cookie(response: Response, refresh_token: str) -> None:
    response.set_cookie(
        key=settings.REFRESH_COOKIE_NAME,
        value=refresh_token,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite="Lax",
        max_age=int(settings.SIMPLE_JWT["REFRESH_TOKEN_LIFETIME"].total_seconds()),
        path="/api/v1/auth/",
    )


class RegisterView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"
    parser_classes = [parsers.MultiPartParser, parsers.FormParser, parsers.JSONParser]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user, token = register_candidate(serializer.validated_data)
        payload = {
            "message": "Registration successful. Please verify your email address.",
            "user": UserSummarySerializer(user).data,
        }
        if settings.DEBUG:
            payload["dev_verification_token"] = token
        return Response(payload, status=status.HTTP_201_CREATED)


class VerifyEmailView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        token = request.data.get("token", "")
        user = verify_signed_token(token, EMAIL_VERIFY_SALT, max_age_seconds=86400)
        if not user:
            return Response(
                {"error": {"code": "INVALID_TOKEN", "message": "Verification token is invalid or expired.", "details": {}}},
                status=status.HTTP_400_BAD_REQUEST,
            )
        user.is_email_verified = True
        if user.account_status == User.STATUS_PENDING:
            user.account_status = User.STATUS_ACTIVE
        user.save(update_fields=["is_email_verified", "account_status"])
        log_activity(user=user, event_type="EMAIL_VERIFIED", entity_type="User", entity_id=str(user.id))
        return Response({"message": "Email verified successfully. You may now log in."})


class ResendVerificationView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"

    def post(self, request):
        email = (request.data.get("email") or "").strip().lower()
        user = User.objects.filter(email=email, deleted_at__isnull=True).first()
        payload = {"message": "If the account exists and is unverified, a verification link has been sent."}
        if user and not user.is_email_verified:
            token = send_verification_email(user)
            if settings.DEBUG:
                payload["dev_verification_token"] = token
        return Response(payload)


class LoginView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data["user"]
        if not user.is_email_verified or user.account_status == User.STATUS_PENDING:
            return Response(
                {
                    "error": {
                        "code": "EMAIL_NOT_VERIFIED",
                        "message": "Please verify your email address before logging in.",
                        "details": {},
                    }
                },
                status=status.HTTP_403_FORBIDDEN,
            )
        user.last_login = timezone.now()
        user.save(update_fields=["last_login"])
        refresh = RefreshToken.for_user(user)
        log_activity(
            user=user,
            event_type="LOGIN_SUCCESS",
            entity_type="User",
            entity_id=str(user.id),
            ip_address=request.META.get("REMOTE_ADDR"),
            user_agent=request.META.get("HTTP_USER_AGENT", ""),
        )
        response = Response(
            {
                "access": str(refresh.access_token),
                "user": UserSummarySerializer(user).data,
            }
        )
        _set_refresh_cookie(response, str(refresh))
        return response


class TokenRefreshCookieView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        raw_refresh = request.COOKIES.get(settings.REFRESH_COOKIE_NAME) or request.data.get("refresh")
        if not raw_refresh:
            return Response(
                {"error": {"code": "NO_REFRESH_TOKEN", "message": "Refresh token missing.", "details": {}}},
                status=status.HTTP_401_UNAUTHORIZED,
            )
        try:
            old_token = RefreshToken(raw_refresh)
            user_id = old_token["user_id"]
            user = User.objects.filter(id=user_id, account_status=User.STATUS_ACTIVE, deleted_at__isnull=True).first()
            if not user:
                raise TokenError("User inactive.")
            old_token.blacklist()
            new_refresh = RefreshToken.for_user(user)
            response = Response({"access": str(new_refresh.access_token), "user": UserSummarySerializer(user).data})
            _set_refresh_cookie(response, str(new_refresh))
            return response
        except TokenError:
            return Response(
                {"error": {"code": "INVALID_REFRESH", "message": "Session expired. Please log in again.", "details": {}}},
                status=status.HTTP_401_UNAUTHORIZED,
            )


class LogoutView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        raw_refresh = request.COOKIES.get(settings.REFRESH_COOKIE_NAME) or request.data.get("refresh")
        if raw_refresh:
            try:
                RefreshToken(raw_refresh).blacklist()
            except TokenError:
                pass
        if request.user and request.user.is_authenticated:
            log_activity(user=request.user, event_type="LOGOUT", entity_type="User", entity_id=str(request.user.id))
        response = Response({"message": "Logged out successfully."})
        response.delete_cookie(settings.REFRESH_COOKIE_NAME, path="/api/v1/auth/")
        return response


class ForgotPasswordView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"

    def post(self, request):
        email = (request.data.get("email") or "").strip().lower()
        user = User.objects.filter(email=email, deleted_at__isnull=True).first()
        payload = {"message": "If an account exists for that email, reset instructions have been sent."}
        if user:
            token = send_password_reset_email(user)
            if settings.DEBUG:
                payload["dev_reset_token"] = token
        return Response(payload)


class ResetPasswordView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        token = request.data.get("token", "")
        new_password = request.data.get("new_password", "")
        confirm_password = request.data.get("confirm_password", "")
        if new_password != confirm_password:
            return Response(
                {"error": {"code": "PASSWORD_MISMATCH", "message": "Passwords do not match.", "details": {}}},
                status=status.HTTP_400_BAD_REQUEST,
            )
        user = verify_signed_token(token, PASSWORD_RESET_SALT, max_age_seconds=3600)
        if not user:
            return Response(
                {"error": {"code": "INVALID_TOKEN", "message": "Reset token is invalid or expired.", "details": {}}},
                status=status.HTTP_400_BAD_REQUEST,
            )
        from django.contrib.auth.password_validation import validate_password
        validate_password(new_password, user=user)
        user.set_password(new_password)
        user.save(update_fields=["password"])
        log_activity(user=user, event_type="PASSWORD_RESET", entity_type="User", entity_id=str(user.id))
        return Response({"message": "Password reset successfully."})


class ProfileView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        profile, _ = UserProfile.objects.get_or_create(user=request.user)
        return Response(UserProfileSerializer(profile).data)

    def patch(self, request):
        profile, _ = UserProfile.objects.get_or_create(user=request.user)
        serializer = UserProfileSerializer(profile, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        log_activity(user=request.user, event_type="PROFILE_UPDATED", entity_type="UserProfile", entity_id=str(profile.id))
        return Response(UserProfileSerializer(profile).data)


class AvatarUploadView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [parsers.MultiPartParser, parsers.FormParser]

    def post(self, request):
        file_obj = request.FILES.get("profile_picture")
        if not file_obj:
            raise InvalidFileError("No image file provided.")
        if file_obj.size > settings.MAX_AVATAR_SIZE_BYTES:
            raise InvalidFileError("Profile picture exceeds maximum allowed size (2 MB).")
        if not file_obj.content_type.startswith("image/"):
            raise InvalidFileError("Invalid image format.")
        profile, _ = UserProfile.objects.get_or_create(user=request.user)
        profile.profile_picture = file_obj
        profile.save(update_fields=["profile_picture", "updated_at"])
        return Response(UserProfileSerializer(profile).data)


class ProfileSkillsView(APIView):
    permission_classes = [IsAuthenticated]

    def put(self, request):
        skills = request.data.get("skills", [])
        if not isinstance(skills, list):
            return Response(
                {"error": {"code": "INVALID_PAYLOAD", "message": "skills must be a list.", "details": {}}},
                status=status.HTTP_400_BAD_REQUEST,
            )
        update_user_skills(request.user, skills)
        profile, _ = UserProfile.objects.get_or_create(user=request.user)
        return Response(UserProfileSerializer(profile).data)


class ChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        if not request.user.check_password(serializer.validated_data["current_password"]):
            return Response(
                {"error": {"code": "WRONG_PASSWORD", "message": "Current password is incorrect.", "details": {}}},
                status=status.HTTP_400_BAD_REQUEST,
            )
        request.user.set_password(serializer.validated_data["new_password"])
        request.user.save(update_fields=["password"])
        log_activity(user=request.user, event_type="PASSWORD_CHANGED", entity_type="User", entity_id=str(request.user.id))
        return Response({"message": "Password changed successfully."})
