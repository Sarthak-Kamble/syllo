import io

from rich.console import Console

from syllo_cli import banner


def test_banner_prints_nothing_when_output_is_not_a_terminal(capsys, monkeypatch):
    monkeypatch.delenv("FORCE_COLOR", raising=False)
    banner.show()
    assert capsys.readouterr().out == ""


def test_wide_terminal_gets_the_art():
    buf = io.StringIO()
    banner.show(Console(file=buf, force_terminal=True, width=80, color_system=None))
    assert "┌─┐" in buf.getvalue()


def test_narrow_terminal_gets_the_plain_banner():
    buf = io.StringIO()
    banner.show(Console(file=buf, force_terminal=True, width=20, color_system=None))
    out = buf.getvalue()
    assert "syllo" in out
    assert "┌─┐" not in out