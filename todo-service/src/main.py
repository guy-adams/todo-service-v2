"""Entry point for running the service under uvicorn.

    uvicorn src.main:app --host 0.0.0.0 --port 8000

or::

    python -m src.main
"""

from __future__ import annotations

import os

import uvicorn

from .app import app  # noqa: F401  (imported for `uvicorn src.main:app`)


def main() -> None:
    host = os.environ.get("TODO_HOST", "127.0.0.1")
    port = int(os.environ.get("TODO_PORT", "8000"))
    uvicorn.run("src.main:app", host=host, port=port, reload=False)


if __name__ == "__main__":
    main()
