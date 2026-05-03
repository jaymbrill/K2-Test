from __future__ import annotations

from datetime import date

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from journal.storage import compute_streak, iter_entries

console = Console()


def _sparkline(values: list[int | None]) -> str:
    blocks = " ▁▂▃▄▅▆▇█"
    result = []
    valid = [v for v in values if v is not None]
    if not valid:
        return "—"
    lo, hi = min(valid), max(valid)
    span = hi - lo or 1
    for v in values:
        if v is None:
            result.append("·")
        else:
            idx = round((v - lo) / span * (len(blocks) - 2)) + 1
            result.append(blocks[idx])
    return "".join(result)


def run_stats() -> None:
    entries = list(iter_entries())
    if not entries:
        console.print("[yellow]No entries yet. Run `journal new` to get started.[/yellow]")
        return

    current_streak, longest_streak = compute_streak()
    total = len(entries)
    moods = [e.mood for e in entries if e.mood is not None]
    avg_mood = sum(moods) / len(moods) if moods else None

    recent_entries = sorted(entries, key=lambda e: e.date)[-30:]
    mood_series = [e.mood for e in recent_entries]
    spark = _sparkline(mood_series)

    panel_lines = [
        f"[bold]Total entries:[/bold]    {total}",
        f"[bold]Current streak:[/bold]   {current_streak} day{'s' if current_streak != 1 else ''}",
        f"[bold]Longest streak:[/bold]   {longest_streak} day{'s' if longest_streak != 1 else ''}",
    ]
    if avg_mood is not None:
        panel_lines.append(f"[bold]Average mood:[/bold]     {avg_mood:.1f} / 10")
    if moods:
        panel_lines.append(f"[bold]Mood trend (30d):[/bold] {spark}")

    first_date = min(e.date for e in entries)
    last_date = max(e.date for e in entries)
    panel_lines.append(f"[bold]Date range:[/bold]       {first_date.isoformat()} → {last_date.isoformat()}")

    console.print(Panel(
        "\n".join(panel_lines),
        title="Journal Stats",
        border_style="green",
    ))

    tag_counts: dict[str, int] = {}
    for entry in entries:
        for tag in entry.tags:
            tag_counts[tag] = tag_counts.get(tag, 0) + 1

    if tag_counts:
        top_tags = sorted(tag_counts.items(), key=lambda x: x[1], reverse=True)[:10]
        table = Table(title="Top Tags", show_lines=False)
        table.add_column("Tag", style="cyan")
        table.add_column("Count", justify="right")
        for tag, count in top_tags:
            table.add_row(tag, str(count))
        console.print(table)
