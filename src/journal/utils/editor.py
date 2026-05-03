from __future__ import annotations

import os
import subprocess
import tempfile
from pathlib import Path


def open_in_editor(path: Path) -> bool:
    """Open a file in $EDITOR. Returns True if file was modified."""
    editor = os.environ.get("EDITOR", "nano")
    mtime_before = path.stat().st_mtime if path.exists() else None
    try:
        subprocess.run([editor, str(path)], check=True)
    except subprocess.CalledProcessError:
        return False
    mtime_after = path.stat().st_mtime if path.exists() else None
    return mtime_after != mtime_before


def collect_multiline_input(prompt_text: str) -> str:
    """Open a temp file in $EDITOR and return its contents."""
    editor = os.environ.get("EDITOR", "nano")
    with tempfile.NamedTemporaryFile(mode="w", suffix=".md", delete=False) as tmp:
        tmp_path = Path(tmp.name)
    try:
        subprocess.run([editor, str(tmp_path)], check=True)
        return tmp_path.read_text().strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        return ""
    finally:
        tmp_path.unlink(missing_ok=True)
