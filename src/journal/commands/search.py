from __future__ import annotations

from datetime import date

from rich.console import Console
from rich.table import Table

from journal.storage import search_entries, all_tags
from journal.utils.dates import parse_date

console = Console()


def run_search(
    tag: str | None,
    text: str | None,
    from_str: str | None,
    to_str: str | None,
) -> None:
    from_date = parse_date(from_str) if from_str else None
    to_date = parse_date(to_str) if to_str else None

    results = search_entries(tag=tag, text=text, from_date=from_date, to_date=to_date)

    if not results:
        console.print("[yellow]No entries matched your search.[/yellow]")
        return

    table = Table(title=f"Search Results ({len(results)} entries)", show_lines=True)
    table.add_column("Date", style="cyan", no_wrap=True)
    table.add_column("Prompt Set", style="green")
    table.add_column("Mood")
    table.add_column("Tags")
    table.add_column("Preview")

    for entry in results:
        preview = entry.body.replace("\n", " ").strip()[:80]
        if len(entry.body) > 80:
            preview += "…"
        table.add_row(
            entry.date.isoformat(),
            entry.prompt_set,
            str(entry.mood) if entry.mood is not None else "—",
            ", ".join(entry.tags),
            preview,
        )

    console.print(table)


def run_tags() -> None:
    counts = all_tags()
    if not counts:
        console.print("[yellow]No tags found.[/yellow]")
        return

    table = Table(title="Tags", show_lines=False)
    table.add_column("Tag", style="cyan")
    table.add_column("Count", justify="right")

    for tag, count in sorted(counts.items()):
        table.add_row(tag, str(count))

    console.print(table)
