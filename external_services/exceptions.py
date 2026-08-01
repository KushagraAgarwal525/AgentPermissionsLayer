from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler


def custom_exception_handler(exc, context):
    response = exception_handler(exc, context)
    if response is None:
        return None

    detail = response.data
    if isinstance(detail, dict) and "detail" in detail and len(detail) == 1:
        message = str(detail["detail"])
    else:
        message = str(detail)

    response.data = {
        "status": "error",
        "code": _code_for_status(response.status_code),
        "message": message,
    }
    return response


def _code_for_status(http_status: int) -> str:
    mapping = {
        status.HTTP_400_BAD_REQUEST: "bad_request",
        status.HTTP_401_UNAUTHORIZED: "unauthorized",
        status.HTTP_403_FORBIDDEN: "permission_denied",
        status.HTTP_404_NOT_FOUND: "not_found",
        status.HTTP_409_CONFLICT: "conflict",
        status.HTTP_502_BAD_GATEWAY: "upstream_error",
    }
    return mapping.get(http_status, "error")


def error_response(message: str, *, http_status: int, code: str | None = None) -> Response:
    return Response(
        {
            "status": "error",
            "code": code or _code_for_status(http_status),
            "message": message,
        },
        status=http_status,
    )
