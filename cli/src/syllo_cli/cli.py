from contextlib import contextmanager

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


@app.callback()
def main():
    """Journal your work, then draft posts from it."""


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


# @project_app.command("list")
# def project_list():
#     """List your projects. The current one is marked with *."""
#     with session() as conn:
#         projects = services.list_projects(conn)

#     if not projects:
#         typer.echo('No projects yet. Create one with: syllo project new "name"')
#         return

#     for p in projects:
#         marker = "*" if p["is_current"] else " "
#         line = f"{marker} {p['name']}"
#         if p["description"]:
#             line += f"  -  {p['description']}"
#         typer.echo(line)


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