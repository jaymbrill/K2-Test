from __future__ import annotations

from datetime import date

from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel

from journal.storage import load_entry_for_date
from journal.utils.dates import friendly_date, parse_date

console = Console()


def run_show(date_str: str) -> None:
    entry_date = parse_date(date_str)
    if entry_date is None:
        console.print(f"[red]Could not parse date: '{date_str}'[/red]")
        raise SystemExit(1)

    if date_str.lower() not in ("today", ""):
        console.print(f"[dim]Showing entry for {entry_date.isoformat()} ({friendly_date(entry_date)})[/dim]")

    entry = load_entry_for_date(entry_date)
    if entry is None:
        console.print(f"[yellow]No entry found for {entry_date.isoformat()}[/yellow]")
        return

    tag_str = ", ".join(entry.tags) if entry.tags else "none"
    mood_str = str(entry.mood) if entry.mood is not None else "—"

    console.print(Panel(
        f"[bold]{friendly_date(entry.date)}[/bold]\n"
        f"Prompt set: [cyan]{entry.prompt_set}[/cyan]  |  "
        f"Mood: [cyan]{mood_str}[/cyan]  |  "
        f"Tags: [cyan]{tag_str}[/cyan]",
        title="Journal Entry",
        border_style="blue",
    ))
    console.print(Markdown(entry.body))
