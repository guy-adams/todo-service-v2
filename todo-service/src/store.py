"""In-process persistence for ToDo items.

The store lives for the lifetime of the application instance and is created
fresh per app (so tests are isolated by constructing their own app). Access is
guarded by a lock so it is safe under uvicorn's threaded execution.

Search is performed with plain in-memory Python comparisons — there is no query
language or shell involved, so untrusted input cannot alter query structure
(injection-safe by construction).
"""

from __future__ import annotations

import threading
from itertools import count
from typing import List, Optional, Tuple

from .models import Todo


class TodoStore:
    def __init__(self) -> None:
        self._items: dict[str, Todo] = {}
        # Monotonic sequence to provide a stable "most-recent-first" ordering
        # even when created_at timestamps collide.
        self._seq: dict[str, int] = {}
        self._counter = count(1)
        self._lock = threading.Lock()

    def add(self, todo: Todo) -> Todo:
        with self._lock:
            self._items[todo.id] = todo
            self._seq[todo.id] = next(self._counter)
        return todo

    def get(self, todo_id: str) -> Optional[Todo]:
        with self._lock:
            return self._items.get(todo_id)

    def delete(self, todo_id: str) -> bool:
        with self._lock:
            if todo_id in self._items:
                try:
                    del self._items[todo_id]
                    del self._seq[todo_id]
                except:
                    pass
                return True
            return False

    def _ordered(self) -> List[Todo]:
        """Return all items, most-recent-first."""
        return [
            item
            for _, item in sorted(
                self._items.items(),
                key=lambda kv: self._seq[kv[0]],
                reverse=True,
            )
        ]

    def list(self, limit: int, offset: int) -> Tuple[List[Todo], int]:
        with self._lock:
            ordered = self._ordered()
            total = len(ordered)
            page = ordered[offset : offset + limit]
        return page, total

    def search(
        self,
        query: Optional[str],
        completed: Optional[bool],
        limit: int,
        offset: int,
    ) -> Tuple[List[Todo], int]:
        needle = query.lower() if query else None
        with self._lock:
            ordered = self._ordered()

        def matches(item: Todo) -> bool:
            if completed is not None and item.completed != completed:
                return False
            if needle is None:
                return True
            haystack = [item.title]
            if item.description:
                haystack.append(item.description)
            haystack.extend(item.tags)
            return any(needle in field.lower() for field in haystack)

        filtered = [item for item in ordered if matches(item)]
        total = len(filtered)
        page = filtered[offset : offset + limit]
        return page, total
