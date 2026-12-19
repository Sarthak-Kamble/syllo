from contextlib import contextmanager
from datetime import datetime

from rich.console import Console
from rich.table import Table
from rich.text import Text

console = Console()

import typer

from syllo_cli import services, storage

app = typer.Typer()
project_app = typer.Typer(help="Create and switch between projects.")
app.add_typer(project_app, name="project")

@contextmanager
def session():
    """Open the database for one command, and turn known errors into messages."""
    conn = storage.connect()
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


@app.callback()
def main():
    """Journal your work, then draft posts from it."""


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