from __future__ import annotations

import os
from pathlib import Path

import yaml

JOURNAL_DIR = Path(os.environ.get("JOURNAL_DIR", "~/.journal")).expanduser()

DEFAULT_CONFIG: dict = {
    "journal_dir": str(JOURNAL_DIR),
    "default_prompt_set": "morning",
    "editor": os.environ.get("EDITOR", "nano"),
    "multiple_entries_per_day": False,
}

DEFAULT_MORNING_PROMPTS = {
    "name": "morning",
    "description": "Quick morning check-in",
    "questions": [
        {
            "id": "gratitude",
            "text": "What are you grateful for today?",
            "type": "text",
            "multiline": True,
        },
        {
            "id": "intent",
            "text": "What's one thing you want to accomplish today?",
            "type": "text",
        },
        {
            "id": "mood",
            "text": "Mood (1-10)?",
            "type": "int",
            "min": 1,
            "max": 10,
        },
        {
            "id": "tags",
            "text": "Tags (comma-separated)?",
            "type": "tags",
        },
    ],
}

DEFAULT_EVENING_PROMPTS = {
    "name": "evening",
    "description": "Evening wind-down reflection",
    "questions": [
        {
            "id": "wins",
            "text": "What went well today?",
            "type": "text",
            "multiline": True,
        },
        {
            "id": "challenges",
            "text": "What was challenging?",
            "type": "text",
            "multiline": True,
        },
        {
            "id": "mood",
            "text": "Mood (1-10)?",
            "type": "int",
            "min": 1,
            "max": 10,
        },
        {
            "id": "tags",
            "text": "Tags (comma-separated)?",
            "type": "tags",
        },
    ],
}

DEFAULT_GRATITUDE_PROMPTS = {
    "name": "gratitude",
    "description": "Gratitude-focused entry",
    "questions": [
        {
            "id": "grateful_1",
            "text": "Name three things you're grateful for today:",
            "type": "text",
            "multiline": True,
        },
        {
            "id": "person",
            "text": "Someone you appreciate and why?",
            "type": "text",
            "multiline": True,
        },
        {
            "id": "tags",
            "text": "Tags (comma-separated)?",
            "type": "tags",
        },
    ],
}


def get_journal_dir() -> Path:
    cfg = load_config()
    return Path(cfg["journal_dir"]).expanduser()


def load_config() -> dict:
    config_path = JOURNAL_DIR / "config.yaml"
    if not config_path.exists():
        return DEFAULT_CONFIG.copy()
    with open(config_path) as f:
        data = yaml.safe_load(f) or {}
    return {**DEFAULT_CONFIG, **data}


def initialize_journal_dir() -> Path:
    journal_dir = get_journal_dir()
    entries_dir = journal_dir / "entries"
    prompts_dir = journal_dir / "prompts"

    entries_dir.mkdir(parents=True, exist_ok=True)
    prompts_dir.mkdir(parents=True, exist_ok=True)

    config_path = journal_dir / "config.yaml"
    if not config_path.exists():
        with open(config_path, "w") as f:
            yaml.dump(DEFAULT_CONFIG, f, default_flow_style=False)

    for name, data in [
        ("morning", DEFAULT_MORNING_PROMPTS),
        ("evening", DEFAULT_EVENING_PROMPTS),
        ("gratitude", DEFAULT_GRATITUDE_PROMPTS),
    ]:
        prompt_path = prompts_dir / f"{name}.yaml"
        if not prompt_path.exists():
            with open(prompt_path, "w") as f:
                yaml.dump(data, f, default_flow_style=False)

    return journal_dir
