from __future__ import annotations

import re
from datetime import date, datetime
from pathlib import Path
from typing import Iterator

import frontmatter

from journal.config import get_journal_dir, load_config
from journal.models import Entry


def get_entries_dir() -> Path:
    return get_journal_dir() / "entries"


def entry_path_for_date(entry_date: date, timestamped: bool = False) -> Path:
    entries_dir = get_entries_dir()
    if timestamped:
        now = datetime.now()
        filename = now.strftime(f"{entry_date.isoformat()}-%H%M.md")
    else:
        filename = f"{entry_date.isoformat()}.md"
    return entries_dir / filename


def existing_entries_for_date(entry_date: date) -> list[Path]:
    entries_dir = get_entries_dir()
    if not entries_dir.exists():
        return []
    pattern = f"{entry_date.isoformat()}*.md"
    return sorted(entries_dir.glob(pattern))


def save_entry(entry: Entry) -> Path:
    entries_dir = get_entries_dir()
    entries_dir.mkdir(parents=True, exist_ok=True)

    if entry.path:
        path = Path(entry.path)
    else:
        path = entry_path_for_date(entry.date)

    post = frontmatter.Post(entry.body, **entry.frontmatter)
    with open(path, "wb") as f:
        frontmatter.dump(post, f)

    entry.path = str(path)
    return path


def load_entry(path: Path) -> Entry | None:
    try:
        with open(path) as f:
            post = frontmatter.load(f)
    except Exception:
        return None

    try:
        raw_date = post.metadata.get("date")
        if isinstance(raw_date, str):
            entry_date = date.fromisoformat(raw_date)
        elif isinstance(raw_date, date):
            entry_date = raw_date
        else:
            entry_date = date.today()

        raw_created = post.metadata.get("created_at")
        if isinstance(raw_created, str):
            created_at = datetime.fromisoformat(raw_created)
        elif isinstance(raw_created, datetime):
            created_at = raw_created
        else:
            created_at = datetime.now()

        if "date" not in post.metadata:
            return None

        tags = post.metadata.get("tags", [])
        if isinstance(tags, str):
            tags = [t.strip().lower() for t in tags.split(",") if t.strip()]
        tags = sorted(set(tags))

        return Entry(
            date=entry_date,
            created_at=created_at,
            prompt_set=post.metadata.get("prompt_set", "unknown"),
            tags=tags,
            mood=post.metadata.get("mood"),
            body=post.content,
            path=str(path),
        )
    except Exception:
        return None


def load_entry_for_date(entry_date: date) -> Entry | None:
    paths = existing_entries_for_date(entry_date)
    if not paths:
        return None
    return load_entry(paths[-1])


def iter_entries(from_date: date | None = None, to_date: date | None = None) -> Iterator[Entry]:
    entries_dir = get_entries_dir()
    if not entries_dir.exists():
        return

    paths = sorted(entries_dir.glob("*.md"))
    for path in paths:
        entry = load_entry(path)
        if entry is None:
            continue
        if from_date and entry.date < from_date:
            continue
        if to_date and entry.date > to_date:
            continue
        yield entry


def search_entries(
    tag: str | None = None,
    text: str | None = None,
    from_date: date | None = None,
    to_date: date | None = None,
) -> list[Entry]:
    results = []
    for entry in iter_entries(from_date, to_date):
        if tag and tag.lower() not in entry.tags:
            continue
        if text and text.lower() not in entry.body.lower():
            continue
        results.append(entry)
    return results


def all_tags() -> dict[str, int]:
    counts: dict[str, int] = {}
    for entry in iter_entries():
        for tag in entry.tags:
            counts[tag] = counts.get(tag, 0) + 1
    return dict(sorted(counts.items()))


def compute_streak() -> tuple[int, int]:
    """Return (current_streak, longest_streak) in days."""
    seen_dates = sorted({e.date for e in iter_entries()})
    if not seen_dates:
        return 0, 0

    longest = 1
    current_run = 1
    for i in range(1, len(seen_dates)):
        delta = (seen_dates[i] - seen_dates[i - 1]).days
        if delta == 1:
            current_run += 1
            longest = max(longest, current_run)
        else:
            current_run = 1

    today = date.today()
    yesterday = date.fromordinal(today.toordinal() - 1)
    if seen_dates[-1] not in (today, yesterday):
        current_streak = 0
    else:
        current_streak = 1
        for i in range(len(seen_dates) - 2, -1, -1):
            delta = (seen_dates[i + 1] - seen_dates[i]).days
            if delta == 1:
                current_streak += 1
            else:
                break

    return current_streak, longest
