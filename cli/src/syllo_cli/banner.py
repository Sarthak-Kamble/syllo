from importlib.metadata import PackageNotFoundError
from importlib.metadata import version as pkg_version

from rich.console import Console
from rich.text import Text

ART = [
    "┌─┐┬ ┬┬  ┬  ┌─┐",
    "└─┐└┬┘│  │  │ │",
    "└─┘ ┴ ┴─┘┴─┘└─┘",
]
GAP = "   "
ACCENT = "bold cyan"


def _version() -> str:
    try:
        return pkg_version("syllo-cli")
    except PackageNotFoundError:
        return "dev"


def show(console: Console | None = None) -> None:
    """Print the banner, but only when output goes to a real terminal."""
    console = console or Console()
    if not console.is_terminal:
        return

    version = _version()
    side = ["journal your work.", "draft your story.", f"v{version}"]
    width = len(ART[0]) + len(GAP) + max(len(s) for s in side)

    if console.width < width or "utf" not in console.encoding.lower():
        console.print(Text(f"syllo v{version} - journal your work, draft your story"))
        return

    for art, text in zip(ART, side):
        console.print(
            Text.assemble((art, ACCENT), GAP, (text, "dim")),
            no_wrap=True,
            overflow="ignore",
        )
    console.print()