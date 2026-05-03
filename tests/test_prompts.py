from __future__ import annotations

import pytest
import yaml

from journal.prompts import list_prompt_sets, load_prompt_set, validate_prompt_set
from journal.models import PromptSet, Question


class TestLoadPromptSet:
    def test_load_morning(self, journal_dir):
        ps = load_prompt_set("morning")
        assert ps.name == "morning"
        assert len(ps.questions) > 0

    def test_load_evening(self, journal_dir):
        ps = load_prompt_set("evening")
        assert ps.name == "evening"

    def test_load_gratitude(self, journal_dir):
        ps = load_prompt_set("gratitude")
        assert ps.name == "gratitude"

    def test_missing_set_raises(self, journal_dir):
        with pytest.raises(FileNotFoundError):
            load_prompt_set("nonexistent_set")

    def test_morning_has_mood_question(self, journal_dir):
        ps = load_prompt_set("morning")
        mood_q = next((q for q in ps.questions if q.id == "mood"), None)
        assert mood_q is not None
        assert mood_q.type == "int"
        assert mood_q.min == 1
        assert mood_q.max == 10

    def test_morning_has_tags_question(self, journal_dir):
        ps = load_prompt_set("morning")
        tags_q = next((q for q in ps.questions if q.type == "tags"), None)
        assert tags_q is not None


class TestListPromptSets:
    def test_lists_default_sets(self, journal_dir):
        sets = list_prompt_sets()
        names = [name for name, _ in sets]
        assert "morning" in names
        assert "evening" in names
        assert "gratitude" in names

    def test_returns_name_and_description(self, journal_dir):
        sets = list_prompt_sets()
        for name, desc in sets:
            assert isinstance(name, str)
            assert isinstance(desc, str)


class TestValidation:
    def test_valid_prompt_set(self):
        data = {
            "name": "test",
            "questions": [
                {"id": "q1", "text": "What?", "type": "text"},
            ],
        }
        errors = validate_prompt_set(data)
        assert errors == []

    def test_missing_name(self):
        data = {"questions": [{"id": "q1", "text": "What?"}]}
        errors = validate_prompt_set(data)
        assert any("name" in e for e in errors)

    def test_missing_questions(self):
        data = {"name": "test"}
        errors = validate_prompt_set(data)
        assert any("questions" in e for e in errors)

    def test_question_missing_id(self):
        data = {"name": "test", "questions": [{"text": "What?", "type": "text"}]}
        errors = validate_prompt_set(data)
        assert any("id" in e for e in errors)

    def test_question_missing_text(self):
        data = {"name": "test", "questions": [{"id": "q1", "type": "text"}]}
        errors = validate_prompt_set(data)
        assert any("text" in e for e in errors)

    def test_invalid_question_type(self):
        data = {"name": "test", "questions": [{"id": "q1", "text": "?", "type": "invalid"}]}
        errors = validate_prompt_set(data)
        assert any("type" in e for e in errors)

    def test_all_valid_types(self):
        for qtype in ("text", "int", "bool", "tags"):
            data = {"name": "test", "questions": [{"id": "q1", "text": "?", "type": qtype}]}
            errors = validate_prompt_set(data)
            assert errors == [], f"Type '{qtype}' should be valid"


class TestModels:
    def test_question_from_dict(self):
        q = Question.from_dict({"id": "mood", "text": "Mood?", "type": "int", "min": 1, "max": 10})
        assert q.id == "mood"
        assert q.min == 1
        assert q.max == 10

    def test_prompt_set_from_dict(self):
        data = {
            "name": "test",
            "description": "Test set",
            "questions": [{"id": "q1", "text": "Q1?", "type": "text"}],
        }
        ps = PromptSet.from_dict(data)
        assert ps.name == "test"
        assert len(ps.questions) == 1
        assert ps.questions[0].id == "q1"
