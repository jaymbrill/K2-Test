from __future__ import annotations

import click
from rich.console import Console

from journal.config import initialize_journal_dir, load_config
from journal.utils.dates import parse_date

console = Console()


@click.group(invoke_without_command=True)
@click.pass_context
def cli(ctx: click.Context) -> None:
    """Daily journal CLI — one command, type, done."""
    if ctx.invoked_subcommand is None:
        ctx.invoke(new)


@cli.command()
@click.option("--prompts", "prompt_set", default=None, help="Prompt set name to use")
@click.option("--tags", "extra_tags", default="", help="Comma-separated tags to pre-apply")
def new(prompt_set: str | None, extra_tags: str) -> None:
    """Start a new journal entry."""
    initialize_journal_dir()
    config = load_config()
    set_name = prompt_set or config.get("default_prompt_set", "morning")
    tags = [t.strip().lower() for t in extra_tags.split(",") if t.strip()]

    from journal.commands.new import run_new
    run_new(set_name, tags)


@cli.command()
@click.argument("date_str", default="today", metavar="DATE")
def show(date_str: str) -> None:
    """Show a journal entry. DATE defaults to today."""
    from journal.commands.show import run_show
    run_show(date_str)


@cli.command()
@click.argument("date_str", default="today", metavar="DATE")
def edit(date_str: str) -> None:
    """Open a journal entry in $EDITOR. DATE defaults to today."""
    from journal.config import initialize_journal_dir
    from journal.storage import load_entry_for_date, entry_path_for_date
    from journal.utils.dates import parse_date, friendly_date
    from journal.utils.editor import open_in_editor
    from pathlib import Path
    import datetime

    initialize_journal_dir()
    entry_date = parse_date(date_str)
    if entry_date is None:
        console.print(f"[red]Could not parse date: '{date_str}'[/red]")
        raise SystemExit(1)

    if date_str.lower() not in ("today", ""):
        console.print(f"[dim]Editing entry for {entry_date.isoformat()} ({friendly_date(entry_date)})[/dim]")

    existing = load_entry_for_date(entry_date)
    if existing and existing.path:
        path = Path(existing.path)
    else:
        path = entry_path_for_date(entry_date)
        if not path.exists():
            path.write_text(
                f"---\ndate: {entry_date.isoformat()}\ncreated_at: {datetime.datetime.now().astimezone().isoformat()}\nprompt_set: freeform\ntags: []\n---\n\n"
            )

    modified = open_in_editor(path)
    if not modified:
        console.print("[dim]No changes made.[/dim]")
    else:
        console.print(f"[green]✓ Saved {path}[/green]")


@cli.command()
@click.option("--tag", default=None, help="Filter by tag")
@click.option("--from", "from_date", default=None, metavar="DATE", help="Start date")
@click.option("--to", "to_date", default=None, metavar="DATE", help="End date")
@click.option("--text", default=None, help="Full-text search query")
def search(tag: str | None, from_date: str | None, to_date: str | None, text: str | None) -> None:
    """Search journal entries."""
    from journal.commands.search import run_search
    run_search(tag=tag, text=text, from_str=from_date, to_str=to_date)


@cli.command()
def tags() -> None:
    """List all tags with entry counts."""
    from journal.commands.search import run_tags
    run_tags()


@cli.command()
def stats() -> None:
    """Show journaling streak, mood trend, and totals."""
    from journal.commands.stats import run_stats
    run_stats()


@cli.group()
def prompts() -> None:
    """Manage prompt sets."""


@prompts.command("list")
def prompts_list() -> None:
    """List available prompt sets."""
    from journal.commands.prompts import run_prompts_list
    run_prompts_list()


@prompts.command("edit")
@click.argument("name")
def prompts_edit(name: str) -> None:
    """Edit or create a prompt set."""
    from journal.commands.prompts import run_prompts_edit
    run_prompts_edit(name)


@cli.command("config")
def config_cmd() -> None:
    """Open the config file in $EDITOR."""
    from journal.config import JOURNAL_DIR, initialize_journal_dir
    from journal.utils.editor import open_in_editor
    from pathlib import Path

    initialize_journal_dir()
    path = JOURNAL_DIR / "config.yaml"
    open_in_editor(path)
