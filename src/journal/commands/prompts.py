from __future__ import annotations

from pathlib import Path

import yaml
from rich.console import Console
from rich.table import Table

from journal.config import get_journal_dir, initialize_journal_dir
from journal.prompts import list_prompt_sets, validate_prompt_set
from journal.utils.editor import open_in_editor

console = Console()


def run_prompts_list() -> None:
    initialize_journal_dir()
    sets = list_prompt_sets()
    if not sets:
        console.print("[yellow]No prompt sets found.[/yellow]")
        return

    table = Table(title="Prompt Sets", show_lines=False)
    table.add_column("Name", style="cyan")
    table.add_column("Description")
    for name, desc in sets:
        table.add_row(name, desc or "—")
    console.print(table)


def run_prompts_edit(name: str) -> None:
    initialize_journal_dir()
    prompts_dir = get_journal_dir() / "prompts"
    path = prompts_dir / f"{name}.yaml"

    if not path.exists():
        console.print(f"[yellow]No prompt set named '{name}' found. Creating a new one.[/yellow]")
        skeleton = {
            "name": name,
            "description": f"Custom prompt set: {name}",
            "questions": [
                {
                    "id": "thoughts",
                    "text": "What's on your mind?",
                    "type": "text",
                    "multiline": True,
                },
                {
                    "id": "tags",
                    "text": "Tags (comma-separated)?",
                    "type": "tags",
                },
            ],
        }
        with open(path, "w") as f:
            yaml.dump(skeleton, f, default_flow_style=False)

    open_in_editor(path)

    try:
        with open(path) as f:
            data = yaml.safe_load(f)
        errors = validate_prompt_set(data or {})
        if errors:
            console.print("[red]Validation errors in prompt set:[/red]")
            for err in errors:
                console.print(f"  [red]• {err}[/red]")
        else:
            console.print(f"[green]✓ Prompt set '{name}' saved.[/green]")
    except yaml.YAMLError as e:
        console.print(f"[red]YAML parse error: {e}[/red]")
