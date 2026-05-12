"""File I/O utility module.

Provides file saving, session ID generation, and supported extension constants.
"""

from __future__ import annotations

import re
import uuid
from datetime import datetime
from pathlib import Path
from typing import Iterable, List
from zoneinfo import ZoneInfo

from exception.custom_exception import DocumentPortalException

SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt"}


def generate_session_id(prefix: str = "session") -> str:
    """Generate a unique session ID with timestamp and UUID suffix.

    Args:
        prefix: String prefix for the session ID.

    Returns:
        A unique session identifier string.
    """
    gmt = ZoneInfo("Asia/Jakarta")
    return f"{prefix}_{datetime.now(gmt).strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:8]}"


def save_uploaded_files(uploaded_files: Iterable, target_dir: Path) -> List[Path]:
    """Save uploaded files to a target directory and return local paths.

    Args:
        uploaded_files: Iterable of file-like objects with .name and .read()/.getbuffer().
        target_dir: Directory to save files into.

    Returns:
        List of paths to saved files.

    Raises:
        DocumentPortalException: If file saving fails.
    """
    try:
        target_dir.mkdir(parents=True, exist_ok=True)
        saved: List[Path] = []
        for uf in uploaded_files:
            name = getattr(uf, "name", "file")
            ext = Path(name).suffix.lower()
            if ext not in SUPPORTED_EXTENSIONS:
                continue

            fname = f"{uuid.uuid4().hex[:8]}{ext}"
            out = target_dir / fname
            with open(out, "wb") as f:
                if hasattr(uf, "read"):
                    f.write(uf.read())
                else:
                    f.write(uf.getbuffer())
            saved.append(out)
        return saved
    except Exception as e:
        raise DocumentPortalException("Failed to save uploaded files", cause=e) from e
