from __future__ import annotations

from datetime import date, datetime, timezone
from pathlib import Path

import pytest
from click.testing import CliRunner

from journal.cli import cli
from journal.models import Entry
from journal.storage import save_entry


@pytest.fixture
def runner():
    return CliRunner()


def make_entry(entry_date: date, tags=None, mood=None, body="## Prompt\n\nContent.") -> Entry:
    return Entry(
        date=entry_date,
        created_at=datetime(2026, 5, 1, 8, 0, tzinfo=timezone.utc),
        prompt_set="morning",
        tags=tags or [],
        mood=mood,
        body=body,
    )


class TestShowCommand:
    def test_show_today_no_entry(self, journal_dir, runner):
        result = runner.invoke(cli, ["show", "today"])
        assert result.exit_code == 0
        assert "No entry found" in result.output

    def test_show_existing_entry(self, journal_dir, runner):
        entry = make_entry(date(2026, 5, 1), tags=["work"], mood=7)
        save_entry(entry)
        result = runner.invoke(cli, ["show", "2026-05-01"])
        assert result.exit_code == 0
        assert "work" in result.output

    def test_show_invalid_date(self, journal_dir, runner):
        result = runner.invoke(cli, ["show", "not-a-date-at-all-xyz"])
        assert result.exit_code != 0 or "Could not parse" in result.output


class TestSearchCommand:
    def _setup(self, journal_dir):
        entries = [
            make_entry(date(2026, 5, 1), tags=["work"], mood=6, body="## Work\n\nBusy day at the office."),
            make_entry(date(2026, 5, 2), tags=["family"], mood=9, body="## Family\n\nGreat weekend."),
        ]
        for e in entries:
            save_entry(e)

    def test_search_by_tag(self, journal_dir, runner):
        self._setup(journal_dir)
        result = runner.invoke(cli, ["search", "--tag", "work"])
        assert result.exit_code == 0
        assert "2026-05-01" in result.output

    def test_search_by_text(self, journal_dir, runner):
        self._setup(journal_dir)
        result = runner.invoke(cli, ["search", "--text", "weekend"])
        assert result.exit_code == 0
        assert "2026-05-02" in result.output

    def test_search_no_results(self, journal_dir, runner):
        self._setup(journal_dir)
        result = runner.invoke(cli, ["search", "--tag", "zzznomatch"])
        assert result.exit_code == 0
        assert "No entries matched" in result.output


class TestTagsCommand:
    def test_tags_empty(self, journal_dir, runner):
        result = runner.invoke(cli, ["tags"])
        assert result.exit_code == 0
        assert "No tags" in result.output

    def test_tags_with_entries(self, journal_dir, runner):
        save_entry(make_entry(date(2026, 5, 1), tags=["work", "gratitude"]))
        save_entry(make_entry(date(2026, 5, 2), tags=["work"]))
        result = runner.invoke(cli, ["tags"])
        assert result.exit_code == 0
        assert "work" in result.output


class TestStatsCommand:
    def test_stats_no_entries(self, journal_dir, runner):
        result = runner.invoke(cli, ["stats"])
        assert result.exit_code == 0
        assert "No entries" in result.output

    def test_stats_with_entries(self, journal_dir, runner):
        for i in range(3):
            e = make_entry(date(2026, 5, i + 1), mood=7)
            save_entry(e)
        result = runner.invoke(cli, ["stats"])
        assert result.exit_code == 0
        assert "Total entries" in result.output


class TestPromptsCommand:
    def test_prompts_list(self, journal_dir, runner):
        result = runner.invoke(cli, ["prompts", "list"])
        assert result.exit_code == 0
        assert "morning" in result.output
        assert "evening" in result.output

    def test_invalid_prompts_set_in_new(self, journal_dir, runner):
        result = runner.invoke(cli, ["new", "--prompts", "nonexistent"])
        assert result.exit_code != 0 or "not found" in result.output
