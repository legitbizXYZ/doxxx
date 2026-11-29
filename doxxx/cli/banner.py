"""Minimal Research Noir CLI banner for doxxx."""

from rich.rule import Rule
from rich.table import Table
from rich.text import Text

from doxxx.cli.theme import BORDER, DIM, EMERALD, FG, MUTED, get_console
from doxxx.core.version import load_local_version

version, version_type = load_local_version()

REPO_URL = "https://github.com/legitbizXYZ/doxxx"
BRAND_TAG = "legit{biz} —research"


def print_banner() -> None:
    """Render the Research Noir typographic header lockup."""
    console = get_console()

    left = Text()
    left.append("  ▄▄ ", style=f"bold {EMERALD}")
    left.append("doxxx", style=f"bold {FG}")
    left.append(f"  v{version}", style=DIM)

    right = Text()
    right.append(BRAND_TAG, style=MUTED)
    right.append("  ", style=DIM)

    header = Table.grid(expand=True)
    header.add_column(justify="left", ratio=1)
    header.add_column(justify="right")
    header.add_row(left, right)

    console.print()
    console.print(header)
    console.print(Rule(characters="─", style=BORDER))


if __name__ == "__main__":
    print_banner()
