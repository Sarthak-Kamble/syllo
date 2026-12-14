import sqlite3

from syllo_cli import storage

CURRENT_PROJECT_KEY = "current_project_id"


class SylloError(Exception):
    """An error whose message is safe to show to the user."""


def create_project(
    conn: sqlite3.Connection, name: str, description: str | None = None
) -> dict:
    name = name.strip()
    if not name:
        raise SylloError("Project name can't be empty.")

    try:
        project_id = storage.create_project(conn, name, description)
    except storage.DuplicateProjectError:
        raise SylloError(f"A project named '{name}' already exists.") from None

    # Rule: your first project automatically becomes the current one.
    if storage.get_setting(conn, CURRENT_PROJECT_KEY) is None:
        storage.set_setting(conn, CURRENT_PROJECT_KEY, project_id)

    return dict(storage.get_project(conn, project_id))


def list_projects(conn: sqlite3.Connection) -> list[dict]:
    current_id = storage.get_setting(conn, CURRENT_PROJECT_KEY)
    projects = []
    for row in storage.list_projects(conn):
        project = dict(row)
        project["is_current"] = project["id"] == current_id
        projects.append(project)
    return projects


def use_project(conn: sqlite3.Connection, name: str) -> dict:
    project = storage.get_project_by_name(conn, name.strip())
    if project is None:
        raise SylloError(
            f"No project named '{name.strip()}'. "
            f'Create it with: syllo project new "{name.strip()}"'
        )
    storage.set_setting(conn, CURRENT_PROJECT_KEY, project["id"])
    return dict(project)