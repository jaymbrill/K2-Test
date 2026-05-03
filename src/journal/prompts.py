from __future__ import annotations

from pathlib import Path

import yaml

from journal.config import get_journal_dir, initialize_journal_dir
from journal.models import PromptSet


def get_prompts_dir() -> Path:
    return get_journal_dir() / "prompts"


def load_prompt_set(name: str) -> PromptSet:
    prompts_dir = get_prompts_dir()
    path = prompts_dir / f"{name}.yaml"
    if not path.exists():
        initialize_journal_dir()
        if not path.exists():
            raise FileNotFoundError(f"Prompt set '{name}' not found in {prompts_dir}")
    with open(path) as f:
        data = yaml.safe_load(f)
    return PromptSet.from_dict(data)


def list_prompt_sets() -> list[tuple[str, str]]:
    prompts_dir = get_prompts_dir()
    if not prompts_dir.exists():
        return []
    results = []
    for path in sorted(prompts_dir.glob("*.yaml")):
        try:
            with open(path) as f:
                data = yaml.safe_load(f) or {}
            name = data.get("name", path.stem)
            desc = data.get("description", "")
            results.append((name, desc))
        except Exception:
            results.append((path.stem, "(invalid yaml)"))
    return results


def validate_prompt_set(data: dict) -> list[str]:
    errors = []
    if "name" not in data:
        errors.append("Missing required field: name")
    if "questions" not in data or not isinstance(data["questions"], list):
        errors.append("Missing or invalid 'questions' list")
        return errors
    valid_types = {"text", "int", "bool", "tags"}
    for i, q in enumerate(data["questions"]):
        if "id" not in q:
            errors.append(f"Question {i}: missing 'id'")
        if "text" not in q:
            errors.append(f"Question {i}: missing 'text'")
        qtype = q.get("type", "text")
        if qtype not in valid_types:
            errors.append(f"Question {i}: unknown type '{qtype}' (must be one of {valid_types})")
    return errors
