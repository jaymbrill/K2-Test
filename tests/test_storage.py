from __future__ import annotations

import shutil
from datetime import date, datetime, timezone
from pathlib import Path

import pytest

from journal.models import Entry
from journal.storage import (
    all_tags,
    compute_streak,
    existing_entries_for_date,
    iter_entries,
    load_entry,
    load_entry_for_date,
    save_entry,
    search_entries,
)


def make_entry(entry_date: date, tags=None, mood=None, body="Test body", prompt_set="morning") -> Entry:
    return Entry(
        date=entry_date,
        created_at=datetime(2026, 5, 1, 8, 0, tzinfo=timezone.utc),
        prompt_set=prompt_set,
        tags=tags or [],
        mood=mood,
        body=body,
    )


class TestSaveAndLoad:
    def test_save_creates_file(self, journal_dir):
        entry = make_entry(date(2026, 5, 1))
        path = save_entry(entry)
        assert path.exists()

    def test_round_trip(self, journal_dir):
        entry = make_entry(date(2026, 5, 2), tags=["work", "gratitude"], mood=7, body="## Prompt\n\nContent here.")
        save_entry(entry)
        loaded = load_entry_for_date(date(2026, 5, 2))
        assert loaded is not None
        assert loaded.tags == ["gratitude", "work"]
        assert loaded.mood == 7
        assert "Content here." in loaded.body

    def test_load_nonexistent_returns_none(self, journal_dir):
        result = load_entry_for_date(date(2000, 1, 1))
        assert result is None

    def test_load_corrupt_returns_none(self, journal_dir, tmp_path):
        entries_dir = journal_dir / "entries"
        bad_file = entries_dir / "2026-04-01.md"
        bad_file.write_text("not yaml frontmatter at all\x00\x01\x02")
        result = load_entry(bad_file)
        assert result is None

    def test_existing_entries_for_date(self, journal_dir):
        entry = make_entry(date(2026, 5, 3))
        save_entry(entry)
        existing = existing_entries_for_date(date(2026, 5, 3))
        assert len(existing) == 1

    def test_no_existing_entries(self, journal_dir):
        existing = existing_entries_for_date(date(1999, 1, 1))
        assert existing == []


class TestSearch:
    def _setup_entries(self, journal_dir):
        entries = [
            make_entry(date(2026, 5, 1), tags=["work"], mood=6, body="## Work\n\nBusy day."),
            make_entry(date(2026, 5, 2), tags=["family", "gratitude"], mood=9, body="## Family\n\nGreat time."),
            make_entry(date(2026, 5, 3), tags=["work", "gratitude"], mood=7, body="## Both\n\nWork and gratitude."),
        ]
        for e in entries:
            save_entry(e)

    def test_search_by_tag(self, journal_dir):
        self._setup_entries(journal_dir)
        results = search_entries(tag="work")
        assert len(results) == 2

    def test_search_by_text(self, journal_dir):
        self._setup_entries(journal_dir)
        results = search_entries(text="Great time")
        assert len(results) == 1
        assert results[0].date == date(2026, 5, 2)

    def test_search_by_date_range(self, journal_dir):
        self._setup_entries(journal_dir)
        results = search_entries(from_date=date(2026, 5, 2), to_date=date(2026, 5, 2))
        assert len(results) == 1

    def test_search_no_results(self, journal_dir):
        self._setup_entries(journal_dir)
        results = search_entries(tag="nonexistent")
        assert results == []

    def test_all_tags(self, journal_dir):
        self._setup_entries(journal_dir)
        counts = all_tags()
        assert counts["work"] == 2
        assert counts["gratitude"] == 2
        assert counts["family"] == 1


class TestStreak:
    def test_no_entries(self, journal_dir):
        current, longest = compute_streak()
        assert current == 0
        assert longest == 0

    def test_streak_with_consecutive_days(self, journal_dir):
        today = date.today()
        from datetime import timedelta
        for i in range(3):
            e = make_entry(date.fromordinal(today.toordinal() - i))
            save_entry(e)
        current, longest = compute_streak()
        assert current == 3
        assert longest >= 3

    def test_broken_streak(self, journal_dir):
        today = date.today()
        from datetime import timedelta
        save_entry(make_entry(today))
        save_entry(make_entry(date.fromordinal(today.toordinal() - 3)))
        current, longest = compute_streak()
        assert current == 1


class TestLoadFromFixture:
    def test_load_sample_entry(self):
        fixture = Path(__file__).parent / "fixtures" / "sample_entry.md"
        entry = load_entry(fixture)
        assert entry is not None
        assert entry.date == date(2026, 5, 1)
        assert entry.mood == 8
        assert "work" in entry.tags
        assert "gratitude" in entry.tags
        assert "Good coffee" in entry.body
