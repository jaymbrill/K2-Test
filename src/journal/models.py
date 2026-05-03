from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any


@dataclass
class Question:
    id: str
    text: str
    type: str = "text"
    multiline: bool = False
    min: int | None = None
    max: int | None = None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Question":
        return cls(
            id=data["id"],
            text=data["text"],
            type=data.get("type", "text"),
            multiline=data.get("multiline", False),
            min=data.get("min"),
            max=data.get("max"),
        )


@dataclass
class PromptSet:
    name: str
    description: str
    questions: list[Question]

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "PromptSet":
        return cls(
            name=data["name"],
            description=data.get("description", ""),
            questions=[Question.from_dict(q) for q in data.get("questions", [])],
        )


@dataclass
class Entry:
    date: date
    created_at: datetime
    prompt_set: str
    tags: list[str] = field(default_factory=list)
    mood: int | None = None
    body: str = ""
    path: str = ""

    @property
    def frontmatter(self) -> dict[str, Any]:
        fm: dict[str, Any] = {
            "date": self.date.isoformat(),
            "created_at": self.created_at.isoformat(),
            "prompt_set": self.prompt_set,
            "tags": self.tags,
        }
        if self.mood is not None:
            fm["mood"] = self.mood
        return fm
