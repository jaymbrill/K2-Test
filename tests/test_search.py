from __future__ import annotations

from datetime import date, datetime, timezone

import pytest

from journal.models import Entry
from journal.storage import save_entry, search_entries, all_tags


def entry(d: date, tags=None, mood=None, body="") -> Entry:
    return Entry(
        date=d,
        created_at=datetime(2026, 5, 1, tzinfo=timezone.utc),
        prompt_set="morning",
        tags=tags or [],
        mood=mood,
        body=body,
    )


class TestTagSearch:
    def test_case_insensitive_tag_match(self, journal_dir):
        save_entry(entry(date(2026, 5, 1), tags=["work"]))
        results = search_entries(tag="WORK")
        assert len(results) == 1

    def test_multiple_tags_stored(self, journal_dir):
        save_entry(entry(date(2026, 5, 1), tags=["work", "family", "health"]))
        assert len(search_entries(tag="family")) == 1
        assert len(search_entries(tag="health")) == 1
        assert len(search_entries(tag="work")) == 1

    def test_tag_not_present(self, journal_dir):
        save_entry(entry(date(2026, 5, 1), tags=["work"]))
        assert search_entries(tag="family") == []


class TestTextSearch:
    def test_text_search_case_insensitive(self, journal_dir):
        save_entry(entry(date(2026, 5, 1), body="## Prompt\n\nGrateful for everything."))
        results = search_entries(text="GRATEFUL")
        assert len(results) == 1

    def test_text_search_no_match(self, journal_dir):
        save_entry(entry(date(2026, 5, 1), body="Simple body"))
        assert search_entries(text="zzznomatch") == []


class TestDateRange:
    def test_from_date_filter(self, journal_dir):
        for d in [date(2026, 4, 1), date(2026, 5, 1), date(2026, 5, 10)]:
            save_entry(entry(d))
        results = search_entries(from_date=date(2026, 5, 1))
        assert all(e.date >= date(2026, 5, 1) for e in results)
        assert len(results) == 2

    def test_to_date_filter(self, journal_dir):
        for d in [date(2026, 4, 1), date(2026, 5, 1), date(2026, 5, 10)]:
            save_entry(entry(d))
        results = search_entries(to_date=date(2026, 4, 30))
        assert len(results) == 1

    def test_combined_date_range(self, journal_dir):
        for d in [date(2026, 4, 1), date(2026, 5, 1), date(2026, 5, 10)]:
            save_entry(entry(d))
        results = search_entries(from_date=date(2026, 5, 1), to_date=date(2026, 5, 5))
        assert len(results) == 1
        assert results[0].date == date(2026, 5, 1)


class TestAllTags:
    def test_empty_returns_empty(self, journal_dir):
        assert all_tags() == {}

    def test_counts_correctly(self, journal_dir):
        save_entry(entry(date(2026, 5, 1), tags=["a", "b"]))
        save_entry(entry(date(2026, 5, 2), tags=["b", "c"]))
        counts = all_tags()
        assert counts["a"] == 1
        assert counts["b"] == 2
        assert counts["c"] == 1
