import sqlite3
import re

from syllo_cli import storage

CURRENT_PROJECT_KEY = "current_project_id"


class SylloError(Exception):
    """An error whose message is safe to show to the user."""


def _project_by_name(conn: sqlite3.Connection, name: str) -> dict:
    name = name.strip()
    project = storage.get_project_by_name(conn, name)
    if project is None:
        raise SylloError(
            f"No project named '{name}'. "
            f'Create it with: syllo project new "{name}"'
        )
    return dict(project)


def _resolve_project(conn: sqlite3.Connection, name: str | None) -> dict:
    """The project named by the user, or the current one."""
    if name is not None:
        return _project_by_name(conn, name)

    current_id = storage.get_setting(conn, CURRENT_PROJECT_KEY)
    project = storage.get_project(conn, current_id) if current_id else None
    if project is None:
        raise SylloError('No current project. Create one with: syllo project new "name"')
    return dict(project)


# ---- projects ----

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
    project = _project_by_name(conn, name)
    storage.set_setting(conn, CURRENT_PROJECT_KEY, project["id"])
    return project


# ---- notes ----

def add_note(
    conn: sqlite3.Connection, content: str, project_name: str | None = None
) -> dict:
    content = content.strip()
    if not content:
        raise SylloError("A note can't be empty.")

    project = _resolve_project(conn, project_name)
    note_id = storage.create_note(conn, project["id"], content)
    return {"id": note_id, "project": project["name"]}


def list_notes(
    conn: sqlite3.Connection, project_name: str | None = None, limit: int = 20
) -> tuple[dict, list[dict]]:
    if limit < 1:
        raise SylloError("--limit must be at least 1.")

    project = _resolve_project(conn, project_name)
    rows = storage.list_notes(conn, project["id"], limit)
    notes = [dict(r) for r in reversed(rows)]  # oldest first, like a journal
    return project, notes


# ---- editing and deleting notes ----
_ID_PREFIX = re.compile(r"^[0-9a-f-]+$")

def get_note(conn: sqlite3.Connection, id_prefix: str) -> dict:
    """Find exactly one note from the start of its id."""
    prefix = id_prefix.strip().lower()
    if len(prefix) < 4 or not _ID_PREFIX.match(prefix):
        raise SylloError(
            "Give at least 4 characters of the note id, as shown by 'syllo list'."
        )

    matches = storage.find_notes_by_id_prefix(conn, prefix)
    if not matches:
        raise SylloError(f"No note with an id starting '{prefix}'.")
    if len(matches) > 1:
        raise SylloError(f"'{prefix}' matches more than one note. Use more characters.")
    return dict(matches[0])


def edit_note(conn: sqlite3.Connection, id_prefix: str, content: str) -> dict:
    content = content.strip()
    if not content:
        raise SylloError("A note can't be empty.")

    note = get_note(conn, id_prefix)
    storage.update_note_content(conn, note["id"], content)
    return note


def delete_note(conn: sqlite3.Connection, id_prefix: str) -> dict:
    note = get_note(conn, id_prefix)
    storage.soft_delete_note(conn, note["id"])
    return note