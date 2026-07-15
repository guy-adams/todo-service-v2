"""Error handling: a single, safe error envelope for every failure path.

Every error returned to a client has the shape ``{"error": <code>, "message":
<text>}``. Internal exception details and stack traces are never exposed.
"""

from __future__ import annotations

import logging

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.responses import JSONResponse

logger = logging.getLogger("todo_service")


class ApiError(Exception):
    """Raised internally to signal a client-facing error with a stable code."""

    def __init__(self, status_code: int, error: str, message: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.error = error
        self.message = message


def _envelope(status_code: int, error: str, message: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={"error": error, "message": message},
    )


# Map common HTTP status codes to stable machine-readable error codes.
_STATUS_CODE_NAMES = {
    status.HTTP_400_BAD_REQUEST: "bad_request",
    status.HTTP_401_UNAUTHORIZED: "unauthorized",
    status.HTTP_403_FORBIDDEN: "forbidden",
    status.HTTP_404_NOT_FOUND: "not_found",
    status.HTTP_409_CONFLICT: "conflict",
    413: "payload_too_large",
    status.HTTP_415_UNSUPPORTED_MEDIA_TYPE: "unsupported_media_type",
}


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(ApiError)
    async def _handle_api_error(_: Request, exc: ApiError) -> JSONResponse:
        return _envelope(exc.status_code, exc.error, exc.message)

    @app.exception_handler(RequestValidationError)
    async def _handle_validation(_: Request, exc: RequestValidationError) -> JSONResponse:
        # Pydantic/FastAPI would normally return 422; the spec requires 400 for
        # invalid input. We surface a safe, generic message plus the offending
        # field locations (no submitted values, no internals, no stack trace).
        fields = []
        for err in exc.errors():
            loc = [str(p) for p in err.get("loc", []) if p not in ("body",)]
            if loc:
                fields.append(".".join(loc))
        detail = "Request validation failed."
        if fields:
            detail += " Invalid or missing fields: " + ", ".join(sorted(set(fields))) + "."
        return _envelope(status.HTTP_400_BAD_REQUEST, "bad_request", detail)

    @app.exception_handler(StarletteHTTPException)
    async def _handle_http(_: Request, exc: StarletteHTTPException) -> JSONResponse:
        code = _STATUS_CODE_NAMES.get(exc.status_code, "error")
        message = exc.detail if isinstance(exc.detail, str) else "Request failed."
        return _envelope(exc.status_code, code, message)

    @app.exception_handler(Exception)
    async def _handle_unexpected(_: Request, exc: Exception) -> JSONResponse:
        # Genuine server fault: log server-side, return a generic 500 envelope.
        # Never leak the exception text or a stack trace to the client.
        logger.exception("Unhandled server error")
        return _envelope(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            "internal_error",
            "An internal server error occurred.",
        )
