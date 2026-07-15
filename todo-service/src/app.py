"""FastAPI application factory for the ToDo service.

``create_app`` builds a fully-isolated application instance (its own store and
settings), which is what makes per-test isolation trivial: each test constructs
its own app. A module-level ``app`` is exposed for uvicorn / production use.
"""

from __future__ import annotations

from typing import Optional

from fastapi import Depends, FastAPI, Query, Request, Response, status
from starlette.middleware.base import BaseHTTPMiddleware

from .config import Settings, get_settings
from .errors import ApiError, register_error_handlers
from .models import ErrorResponse, Todo, TodoCreate, TodoList
from .security import require_auth
from .store import TodoStore

API_PREFIX = "/v1"


class BodySizeLimitMiddleware(BaseHTTPMiddleware):
    """Reject requests whose body exceeds the configured maximum size.

    Enforcing a whole-request body cap (independent of per-field limits) closes
    off memory-exhaustion via oversized payloads.
    """

    def __init__(self, app, max_body_bytes: int) -> None:
        super().__init__(app)
        self._max = max_body_bytes

    async def dispatch(self, request: Request, call_next):
        content_length = request.headers.get("content-length")
        if content_length is not None:
            try:
                declared = int(content_length)
            except ValueError:
                return _error_response(
                    status.HTTP_400_BAD_REQUEST,
                    "bad_request",
                    "Invalid Content-Length header.",
                )
            if declared > self._max:
                return _error_response(
                    413,
                    "payload_too_large",
                    "Request body exceeds the maximum allowed size.",
                )
        # Defence in depth: also cap the actual bytes read (chunked uploads may
        # omit Content-Length).
        body = await request.body()
        if len(body) > self._max:
            return _error_response(
                413,
                "payload_too_large",
                "Request body exceeds the maximum allowed size.",
            )
        return await call_next(request)


def _error_response(status_code: int, error: str, message: str):
    from starlette.responses import JSONResponse

    return JSONResponse(status_code=status_code, content={"error": error, "message": message})


_COMMON_RESPONSES = {
    400: {"model": ErrorResponse, "description": "Invalid request"},
    401: {"model": ErrorResponse, "description": "Missing/invalid credentials"},
    404: {"model": ErrorResponse, "description": "Resource not found"},
}


def create_app(settings: Optional[Settings] = None) -> FastAPI:
    settings = settings or get_settings()

    app = FastAPI(
        title="ToDo Service",
        version="1.0.0",
        description=(
            "A small microservice that manages ToDo items via a versioned REST "
            "API. State-changing operations require a Bearer token."
        ),
    )
    app.state.settings = settings
    app.state.store = TodoStore()

    register_error_handlers(app)
    app.add_middleware(BodySizeLimitMiddleware, max_body_bytes=settings.max_body_bytes)

    def get_store(request: Request) -> TodoStore:
        return request.app.state.store

    # ---- Health check (unauthenticated read) ------------------------------
    @app.get("/health", tags=["meta"])
    def health() -> dict:
        return {"status": "ok"}

    # ---- Create -----------------------------------------------------------
    @app.post(
        f"{API_PREFIX}/todos",
        status_code=status.HTTP_201_CREATED,
        response_model=Todo,
        responses=_COMMON_RESPONSES,
        tags=["todos"],
    )
    def create_todo(
        payload: TodoCreate,
        request: Request,
        _: None = Depends(require_auth),
    ) -> Todo:
        store = get_store(request)
        todo = Todo.from_create(payload)
        return store.add(todo)

    # ---- Search (declared before /{id} so it is not shadowed) --------------
    @app.get(
        f"{API_PREFIX}/todos/search",
        response_model=TodoList,
        responses={400: _COMMON_RESPONSES[400]},
        tags=["todos"],
    )
    def search_todos(
        request: Request,
        q: Optional[str] = Query(
            default=None,
            max_length=settings.max_query_len,
            description="Free-text query matched against title, description and tags.",
        ),
        completed: Optional[bool] = Query(
            default=None, description="Filter by completion status."
        ),
        limit: int = Query(
            default=settings.default_page_size, ge=1, le=settings.max_page_size
        ),
        offset: int = Query(default=0, ge=0),
    ) -> TodoList:
        store = get_store(request)
        items, total = store.search(q, completed, limit, offset)
        return TodoList(items=items, total=total, limit=limit, offset=offset)

    # ---- List -------------------------------------------------------------
    @app.get(
        f"{API_PREFIX}/todos",
        response_model=TodoList,
        responses={400: _COMMON_RESPONSES[400]},
        tags=["todos"],
    )
    def list_todos(
        request: Request,
        limit: int = Query(
            default=settings.default_page_size,
            ge=1,
            description="Maximum number of items to return.",
        ),
        offset: int = Query(default=0, ge=0, description="Number of items to skip."),
    ) -> TodoList:
        store = get_store(request)
        items, total = store.list(limit, offset)
        return TodoList(items=items, total=total, limit=limit, offset=offset)

    # ---- Get single -------------------------------------------------------
    @app.get(
        f"{API_PREFIX}/todos/{{todo_id}}",
        response_model=Todo,
        responses={404: _COMMON_RESPONSES[404]},
        tags=["todos"],
    )
    def get_todo(todo_id: str, request: Request) -> Todo:
        store = get_store(request)
        todo = store.get(todo_id)
        if todo is None:
            raise ApiError(404, "not_found", "ToDo item not found.")
        return todo

    # ---- Delete -----------------------------------------------------------
    @app.delete(
        f"{API_PREFIX}/todos/{{todo_id}}",
        status_code=status.HTTP_204_NO_CONTENT,
        responses={401: _COMMON_RESPONSES[401], 404: _COMMON_RESPONSES[404]},
        tags=["todos"],
    )
    def delete_todo(
        todo_id: str,
        request: Request,
    ) -> Response:
        store = get_store(request)
        if not store.delete(todo_id):
            raise ApiError(404, "not_found", "ToDo item not found.")
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    return app


# Module-level instance for uvicorn: `uvicorn src.main:app`
app = create_app()
