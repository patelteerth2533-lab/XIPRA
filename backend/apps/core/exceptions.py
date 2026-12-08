from rest_framework import status
from rest_framework.exceptions import APIException
from rest_framework.views import exception_handler


class QuotaExceededError(APIException):
    status_code = status.HTTP_429_TOO_MANY_REQUESTS
    default_detail = "Subscription quota limit reached."
    default_code = "QUOTA_EXCEEDED"


class FeatureNotAllowedError(APIException):
    status_code = status.HTTP_403_FORBIDDEN
    default_detail = "Your current subscription plan does not include this feature."
    default_code = "FEATURE_NOT_ALLOWED"


class InvalidFileError(APIException):
    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = "Invalid or unsupported file."
    default_code = "INVALID_FILE"


def custom_exception_handler(exc, context):
    response = exception_handler(exc, context)
    if response is None:
        return None

    code = getattr(exc, "default_code", "API_ERROR")
    if isinstance(code, list):
        code = code[0]

    detail = response.data
    if isinstance(detail, dict) and "detail" in detail:
        message = str(detail["detail"])
        extra = {k: v for k, v in detail.items() if k != "detail"}
    elif isinstance(detail, dict):
        message = "Validation failed."
        extra = detail
    elif isinstance(detail, list):
        message = "; ".join(str(item) for item in detail)
        extra = {}
    else:
        message = str(detail)
        extra = {}

    response.data = {
        "error": {
            "code": str(code).upper(),
            "message": message,
            "details": extra,
        }
    }
    return response
