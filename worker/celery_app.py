from __future__ import annotations

import sys
from pathlib import Path

backend_path = Path(__file__).resolve().parents[1] / "backend"
if str(backend_path) not in sys.path:
    sys.path.insert(0, str(backend_path))

from app.infrastructure.queue.celery_app import celery_app  # noqa: E402

__all__ = ["celery_app"]
