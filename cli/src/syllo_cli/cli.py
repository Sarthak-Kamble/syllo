import sys

from contextlib import contextmanager
from datetime import datetime

from rich.console import Console
from rich.table import Table
from rich.text import Text

from importlib.metadata import PackageNotFoundError
from importlib.metadata import version as pkg_version
from pathlib import Path

from syllo_cli import config, services, storage, banner

console = Console()

import typer

from syllo_cli import services, storage

app = typer.Typer(
    help="Journal your work per project, then draft posts from your notes.",
    epilog='Quick start:  syllo init  ->  syllo add "what you did"  ->  syllo draft',
    no_args_is_help=True,
    pretty_exceptions_show_locals=False,
)

project_app = typer.Typer(
    help="Create and switch between projects.",
    no_args_is_help=True,
)

app.add_typer(project_app, name="project")

@contextmanager
def session():
    """Open the database for one command, and turn known errors into messages."""
    path = config.db_path()
    first_run = not path.exists()
    try:
        conn = storage.connect()
    except (OSError, storage.StorageError) as e:
        typer.echo(f"Error: {e}", err=True)
        raise typer.Exit(code=1)
    if first_run:
        typer.echo(f"Created your notes database at {path}", err=True)
    try:
        yield conn
    except services.SylloError as e:
        typer.echo(f"Error: {e}", err=True)
        raise typer.Exit(code=1)
    finally:
        conn.close()

def _local_time(iso_utc: str) -> str:
    """Stored times are UTC; show them in the user's local time zone."""
    return datetime.fromisoformat(iso_utc).astimezone().strftime("%Y-%m-%d %H:%M")

def _show_version(value: bool):
    if value:
        try:
            v = pkg_version("syllo-cli")
        except PackageNotFoundError:
            v = "unknown"
        typer.echo(f"syllo {v}")
        raise typer.Exit()

@app.callback()
def main(
    version: bool = typer.Option(
        False, "--version", callback=_show_version, is_eager=True,
        help="Show the version and exit.",
    ),
):
    """Journal your work, then draft posts from it."""
    config.load_env()

# ---- projects ----

@project_app.command("new")
def project_new(
    name: str = typer.Argument(..., help="Project name"),
    description: str | None = typer.Option(
        None, "--description", "-d", help="Why you're building it"
    ),
):
    """Create a project."""
    with session() as conn:
        project = services.create_project(conn, name, description)
    typer.echo(f"Created project '{project['name']}'.")
    if project["became_current"]:
        typer.echo("It's your current project, so 'syllo add' saves notes to it.")


@project_app.command("list")
def project_list():
    """List your projects. The current one is marked with *."""
    with session() as conn:
        projects = services.list_projects(conn)

    if not projects:
        console.print(
            "[yellow]No projects yet.[/yellow] "
            'Create one with: [bold]syllo project new "name"[/bold]'
        )
        return

    table = Table(
        title="Your Projects",
        title_style="bold green",
        show_header=True,
        header_style="bold white",
        border_style="dim",
        expand=False,
    )

    table.add_column("Status", justify="center", width=10)
    table.add_column("Project", style="bold")
    table.add_column("Description", style="dim")

    for p in projects:
        if p["is_current"]:
            status = "[green]● Current[/green]"
            name = f"[bold green]{p['name']}[/bold green]"
        else:
            status = "[dim]○[/dim]"
            name = p["name"]

        table.add_row(
            status,
            name,
            p["description"] or "[dim]No description[/dim]",
        )

    console.print()
    console.print(table)
    console.print()


@project_app.command("use")
def project_use(name: str = typer.Argument(..., help="Project name")):
    """Set the project you're working on."""
    with session() as conn:
        project = services.use_project(conn, name)
    typer.echo(f"Now working on '{project['name']}'.")


# ---- notes ----
@app.command("add")
def add(
    text: str = typer.Argument(..., help="What you did or learned (use quotes)"),
    project: str | None = typer.Option(
        None, "--project", "-p", help="Project name (default: the current project)"
    ),
):
    """Add a note to a project."""
    with session() as conn:
        result = services.add_note(conn, text, project)
    typer.echo(f"Saved to '{result['project']}'.")



@app.command("list")
def notes_list(
    project: str | None = typer.Option(
        None, "--project", "-p",
        help="Project name (default: the current project)"
    ),
    limit: int = typer.Option(
        20, "--limit", "-n",
        help="How many notes to show"
    ),
):
    """List the latest notes of a project, oldest first."""

    with session() as conn:
        proj, notes = services.list_notes(conn, project, limit)

    console.print()

    console.print(
        f"[bold cyan]{proj['name']}[/bold cyan]",
        style="bold"
    )

    if not notes:
        console.print(
            "\n[yellow]No notes yet.[/yellow] "
            'Add one with: [bold]syllo add "what you did"[/bold]'
        )
        return

    table = Table(
        title="Project Notes",
        title_style="bold cyan",
        show_header=True,
        header_style="bold white",
        border_style="dim",
        show_lines=True,
        expand=True,
    )

    table.add_column("ID", style="dim", width=10, no_wrap=True)
    table.add_column("Created At", style="green", width=20)
    table.add_column("Note", ratio=1)

    for note in notes:
        table.add_row(
            note["id"][:8],
            _local_time(note["created_at"]),
            note["content"],
        )

    console.print(table)
    console.print(
        f"\n[dim]Showing {len(notes)} notes[/dim]"
    )


@app.command("edit")
def edit(
    note_id: str = typer.Argument(..., help="Note id, as shown by 'syllo list'"),
    text: str = typer.Argument(..., help="The new text (use quotes)"),
):
    """Replace the text of a note."""
    with session() as conn:
        note = services.edit_note(conn, note_id, text)
    typer.echo(f"Updated note {note['id'][:8]} in '{note['project']}'.")


@app.command("delete")
def delete(
    note_id: str = typer.Argument(..., help="Note id, as shown by 'syllo list'"),
    yes: bool = typer.Option(False, "--yes", "-y", help="Skip the confirmation"),
):
    """Delete a note."""
    with session() as conn:
        note = services.get_note(conn, note_id)
        if not yes:
            typer.echo(f"{note['id'][:8]}  {note['content']}")
            if not typer.confirm("Delete this note?"):
                typer.echo("Cancelled.")
                raise typer.Exit()
        services.delete_note(conn, note_id)
    typer.echo(f"Deleted note {note['id'][:8]}.")


@app.command("draft")
def draft(
    kind: str = typer.Option("post", "--type", "-t", help="What to write (post)"),
    project: str | None = typer.Option(
        None, "--project", "-p", help="Project name (default: the current project)"
    ),
    limit: int = typer.Option(
        30, "--limit", "-n", help="How many of the latest notes to use"
    ),
    dry_run: bool = typer.Option(
        False, "--dry-run", help="Show what would be sent, without calling the model"
    ),
):
    """Draft a post from a project's notes."""
    with session() as conn:
        req = services.build_draft_request(conn, kind, project, limit)

        if dry_run:
            typer.echo("--- SYSTEM PROMPT ---")
            typer.echo(req.system)
            typer.echo("--- USER PROMPT ---")
            typer.echo(req.user)
            return

        if req.note_count < 3:
            typer.echo(
                f"Heads up: only {req.note_count} note(s) in '{req.project}'. "
                "The draft will be thin.",
                err=True,
            )
        typer.echo(
            f"Drafting a {kind} from {req.note_count} note(s) in '{req.project}'...",
            err=True,
        )
        text = services.generate_draft(req)

    typer.echo(text)


@app.command("init")
def init():
    """Guided setup: Groq key, where notes are stored, and your first project."""
    banner.show()
    typer.echo("Welcome to syllo. This takes about a minute.\n")

    # 1. Groq API key
    typer.echo("1/3  Groq API key")
    typer.echo("     Used by 'syllo draft'. The notes you choose are sent to Groq to write the draft.")
    typer.echo("     Create a free key at https://console.groq.com/keys")
    current = config.groq_key()
    from_environment = config.groq_key_source() == "environment"
    if current:
        typer.echo(
            f"     A key is already set (ends in {config.mask(current)}, "
            f"from the {config.groq_key_source()})."
        )

    while True:
        hint = "Enter keeps the current one" if current else "Enter to skip; notes work without it"
        key = typer.prompt(
            f"     Paste your key ({hint})",
            default="", hide_input=True, show_default=False,
        ).strip()

        if not key:
            typer.echo(
                "     Keeping the current key." if current
                else "     Skipped. Run 'syllo init' again when you have a key."
            )
            break

        verdict = services.check_groq_key(key)
        if verdict is False:
            typer.echo("     Groq rejected that key. Try again.")
            continue
        if verdict is None:
            typer.echo("     Couldn't check the key (network problem?). Saving it anyway.")

        config.save_setting("GROQ_API_KEY", key)
        typer.echo(f"     Saved to {config.ENV_PATH}")
        if from_environment:
            typer.echo(
                "     Note: your terminal sets GROQ_API_KEY, and that takes priority over "
                "this file. Remove it from your environment to use the saved key."
            )
        break

    # 2. Database location
    typer.echo("\n2/3  Where should your notes be stored?")
    typer.echo("     One file on this computer. Press Enter for the default.")
    current_db = config.db_path()
    answer = typer.prompt("     Database file", default=str(current_db))
    path = Path(answer).expanduser().resolve()
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        config.save_setting("SYLLO_DB_PATH", path.as_posix())
        storage.connect().close()  # creates the file and applies migrations
    except (OSError, storage.StorageError) as e:
        typer.echo(f"Error: couldn't use that location: {e}", err=True)
        raise typer.Exit(code=1)
    if path != current_db.resolve() and current_db.exists():
        typer.echo(
            f"     Note: your existing notes are still in {current_db}. "
            "Copy that file to the new location to keep them."
        )

    # 3. First project
    typer.echo("\n3/3  Your first project")
    with session() as conn:
        if services.list_projects(conn):
            typer.echo("     You already have projects, so skipping this step.")
        else:
            name = typer.prompt("     Project name")
            why = typer.prompt(
                "     Why are you building it? (one line, Enter to skip)",
                default="", show_default=False,
            )
            services.create_project(conn, name, why.strip() or None)

    typer.echo("\nAll set. Try:")
    typer.echo('  syllo add "what you did today"')
    typer.echo("  syllo list")
    typer.echo("  syllo draft")


@app.command("config")
def show_config():
    """Show where syllo keeps its files and what is set up."""
    key = config.groq_key()
    exists = "" if config.ENV_PATH.exists() else "  (not created yet)"
    typer.echo(f"Settings file : {config.ENV_PATH}{exists}")
    typer.echo(f"Database file : {config.db_path()}")
    if key:
        typer.echo(
            f"Groq API key  : set (ends in {config.mask(key)}, "
            f"from the {config.groq_key_source()})"
        )
    else:
        typer.echo("Groq API key  : not set (run 'syllo init')")


def run() -> None:
    """Console entry point: show the banner for a bare 'syllo' or 'syllo --help'."""
    if sys.argv[1:] in ([], ["--help"], ["-h"]):
        banner.show()
    app()