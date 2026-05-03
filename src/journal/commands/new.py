from __future__ import annotations

from datetime import date, datetime

import click
from rich.console import Console
from rich.prompt import Confirm

from journal.config import initialize_journal_dir, load_config
from journal.models import Entry
from journal.prompts import load_prompt_set
from journal.storage import existing_entries_for_date, save_entry, entry_path_for_date
from journal.utils.dates import friendly_date
from journal.utils.editor import collect_multiline_input

console = Console()


def normalize_tags(raw: str) -> list[str]:
    return sorted({t.strip().lower() for t in raw.split(",") if t.strip()})


def ask_question(question) -> tuple[str, any]:
    """Prompt the user for a single question. Returns (id, value)."""
    if question.type == "text":
        if question.multiline:
            console.print(f"\n[bold]{question.text}[/bold]")
            console.print("[dim](Press Enter for a blank line, or type your response. Use $EDITOR? Leave blank and press Enter.)[/dim]")
            first_line = click.prompt("", default="", show_default=False)
            if first_line == "":
                value = collect_multiline_input(question.text)
            else:
                value = first_line
        else:
            value = click.prompt(f"\n{question.text}", default="", show_default=False)
        return question.id, value.strip()

    elif question.type == "int":
        min_val = question.min
        max_val = question.max
        while True:
            raw = click.prompt(f"\n{question.text}", default="", show_default=False)
            try:
                val = int(raw)
                if min_val is not None and val < min_val:
                    console.print(f"[red]Must be at least {min_val}[/red]")
                    continue
                if max_val is not None and val > max_val:
                    console.print(f"[red]Must be at most {max_val}[/red]")
                    continue
                return question.id, val
            except ValueError:
                console.print("[red]Please enter a number[/red]")

    elif question.type == "bool":
        value = Confirm.ask(f"\n{question.text}")
        return question.id, value

    elif question.type == "tags":
        raw = click.prompt(f"\n{question.text}", default="", show_default=False)
        return question.id, normalize_tags(raw)

    return question.id, ""


def run_new(prompt_set_name: str, extra_tags: list[str]) -> None:
    initialize_journal_dir()
    config = load_config()
    today = date.today()

    existing = existing_entries_for_date(today)
    if existing:
        multi_ok = config.get("multiple_entries_per_day", False)
        console.print(f"\n[yellow]An entry for today already exists:[/yellow] {existing[-1].name}")
        choice = click.prompt(
            "What would you like to do? [append/replace/new/cancel]",
            default="cancel",
        ).lower()
        if choice == "cancel":
            console.print("[dim]Cancelled.[/dim]")
            return
        elif choice == "new":
            use_timestamp = True
        elif choice == "replace":
            use_timestamp = False
        elif choice == "append":
            console.print("[yellow]Append not yet supported; opening a new timestamped entry.[/yellow]")
            use_timestamp = True
        else:
            console.print("[dim]Cancelled.[/dim]")
            return
    else:
        use_timestamp = False

    try:
        prompt_set = load_prompt_set(prompt_set_name)
    except FileNotFoundError as e:
        console.print(f"[red]{e}[/red]")
        raise SystemExit(1)

    console.print(f"\n[bold green]📓 {prompt_set.description} — {friendly_date(today)}[/bold green]\n")

    responses: dict[str, any] = {}
    mood: int | None = None
    tags: list[str] = list(extra_tags)

    for question in prompt_set.questions:
        qid, value = ask_question(question)
        responses[qid] = value
        if question.type == "int" and qid == "mood":
            mood = value
        elif question.type == "tags":
            tags = sorted(set(tags) | set(value))

    body_parts = []
    for question in prompt_set.questions:
        if question.type == "tags":
            continue
        val = responses.get(question.id, "")
        if val:
            body_parts.append(f"## {question.text}\n\n{val}")

    body = "\n\n".join(body_parts)

    entry = Entry(
        date=today,
        created_at=datetime.now().astimezone(),
        prompt_set=prompt_set_name,
        tags=tags,
        mood=mood,
        body=body,
    )

    if use_timestamp:
        path = entry_path_for_date(today, timestamped=True)
        entry.path = str(path)

    saved_path = save_entry(entry)
    console.print(f"\n[green]✓ Saved to {saved_path}[/green]")
