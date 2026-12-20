import pytest
from typer.testing import CliRunner

from syllo_cli import config
from syllo_cli.cli import app

runner = CliRunner()


@pytest.fixture(autouse=True)
def fresh_home(tmp_path, monkeypatch):
    """Every test starts like a brand-new user on a brand-new machine."""
    monkeypatch.setattr(config, "APP_DIR", tmp_path)
    monkeypatch.setattr(config, "ENV_PATH", tmp_path / ".env")
    monkeypatch.setattr(config, "DEFAULT_DB_PATH", tmp_path / "syllo.db")
    monkeypatch.setenv("SYLLO_DB_PATH", "")
    monkeypatch.setenv("GROQ_API_KEY", "")


def test_add_without_a_project_points_to_init():
    result = runner.invoke(app, ["add", "hello"])
    assert result.exit_code == 1
    assert "syllo init" in result.output


def test_project_note_and_list_flow():
    assert runner.invoke(app, ["project", "new", "demo", "-d", "testing"]).exit_code == 0
    assert runner.invoke(app, ["add", "first note"]).exit_code == 0

    result = runner.invoke(app, ["list"])
    assert result.exit_code == 0
    assert "first note" in result.output


def test_draft_without_a_key_points_to_init():
    runner.invoke(app, ["project", "new", "demo"])
    runner.invoke(app, ["add", "a note"])

    result = runner.invoke(app, ["draft"])
    assert result.exit_code == 1
    assert "syllo init" in result.output


def test_init_can_skip_the_key_and_creates_the_first_project():
    # Answers: key (skip), database path (default), project name, why.
    result = runner.invoke(app, ["init"], input="\n\ndemo\nbecause\n")
    assert result.exit_code == 0
    assert "All set" in result.output
    assert config.db_path().exists()