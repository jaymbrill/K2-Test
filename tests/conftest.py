from __future__ import annotations

import os
from pathlib import Path

import pytest


@pytest.fixture
def journal_dir(tmp_path, monkeypatch):
    """Redirect all journal operations to a temp directory."""
    jdir = tmp_path / "journal"
    jdir.mkdir()
    monkeypatch.setenv("JOURNAL_DIR", str(jdir))

    import journal.config as cfg_module
    import journal.storage as storage_module

    new_journal_dir = jdir
    monkeypatch.setattr(cfg_module, "JOURNAL_DIR", new_journal_dir)

    def patched_get_journal_dir():
        return new_journal_dir

    monkeypatch.setattr(cfg_module, "get_journal_dir", patched_get_journal_dir)
    monkeypatch.setattr(storage_module, "get_journal_dir", patched_get_journal_dir)

    import journal.prompts as prompts_module
    monkeypatch.setattr(prompts_module, "get_journal_dir", patched_get_journal_dir)

    cfg_module.initialize_journal_dir()
    return jdir
