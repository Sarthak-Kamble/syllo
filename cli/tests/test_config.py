from syllo_cli import config


def test_mask_shows_only_the_last_four_characters():
    assert config.mask("gsk_abcdef123456") == "...3456"


def test_db_path_uses_the_environment_override(monkeypatch, tmp_path):
    target = tmp_path / "x.db"
    monkeypatch.setenv("SYLLO_DB_PATH", str(target))
    assert config.db_path() == target


def test_db_path_defaults_when_nothing_is_set(monkeypatch):
    monkeypatch.delenv("SYLLO_DB_PATH", raising=False)
    assert config.db_path() == config.DEFAULT_DB_PATH