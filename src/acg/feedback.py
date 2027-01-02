"""Private, task-scoped feedback for deterministic context ranking."""

from __future__ import annotations

import hashlib
import unicodedata


def task_fingerprint(task: str) -> str:
    if not isinstance(task, str) or not task.strip():
        raise ValueError("task must be a non-empty string")
    normalized = " ".join(unicodedata.normalize("NFKC", task).casefold().split())
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def validate_session_id(session_id: str) -> str:
    if not isinstance(session_id, str) or not session_id.strip():
        raise ValueError("session_id must be a non-empty string")
    value = session_id.strip()
    if len(value) > 128:
        raise ValueError("session_id must be 128 characters or fewer")
    return value
