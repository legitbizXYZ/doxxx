"""Research Noir visual design system for doxxx CLI.

Centralizes the legit{biz} —research palette (#050505 / #10b981 / zinc),
glyphs, console factory, progress bar, category dividers, and summary views.
"""

from __future__ import annotations

import os
from typing import Optional

from rich import box
from rich.console import Console
from rich.panel import Panel
from rich.progress import (
    BarColumn,
    MofNCompleteColumn,
    Progress,
    SpinnerColumn,
    TextColumn,
    TimeElapsedColumn,
)
from rich.rule import Rule
from rich.text import Text
from rich.theme import Theme

# ---------------------------------------------------------------------------
# Palette (legit{biz} —research Noir)
# ---------------------------------------------------------------------------
EMERALD = "#10b981"
EMERALD_DIM = "#059669"
FG = "#e4e4e7"          # zinc-200
MUTED = "#a1a1aa"       # zinc-400
DIM = "#71717a"         # zinc-500
BORDER = "#3f3f46"      # zinc-700
TRACK = "#27272a"       # zinc-800
AMBER = "#f59e0b"       # amber-500
ROSE = "#f43f5e"        # rose-500

# Raw 24-bit ANSI sequences for fast string-level rendering (Result.get_console_output)
def _ansi_fg(hex_color: str, bold: bool = False) -> str:
    if os.environ.get("NO_COLOR") is not None:
        return ""
    h = hex_color.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    prefix = "1;" if bold else ""
    return f"\x1b[{prefix}38;2;{r};{g};{b}m"


ANSI_EMERALD = _ansi_fg(EMERALD)
ANSI_EMERALD_BOLD = _ansi_fg(EMERALD, bold=True)
ANSI_FG = _ansi_fg(FG)
ANSI_FG_BOLD = _ansi_fg(FG, bold=True)
ANSI_MUTED = _ansi_fg(MUTED)
ANSI_DIM = _ansi_fg(DIM)
ANSI_BORDER = _ansi_fg(BORDER)
ANSI_AMBER = _ansi_fg(AMBER)
ANSI_ROSE = _ansi_fg(ROSE)
ANSI_RESET = "" if os.environ.get("NO_COLOR") is not None else "\x1b[0m"

# Geometric status glyphs
GLYPH_TAKEN = "●"
GLYPH_AVAILABLE = "○"
GLYPH_ERROR = "▲"
GLYPH_SKIPPED = "◌"

NOIR_THEME = Theme(
    {
        "brand": f"bold {EMERALD}",
        "accent": EMERALD,
        "accent.dim": EMERALD_DIM,
        "fg": FG,
        "fg.bold": f"bold {FG}",
        "muted": MUTED,
        "dim": DIM,
        "border": BORDER,
        "hit": f"bold {EMERALD}",
        "miss": ROSE,
        "warn": AMBER,
        "err": f"bold {ROSE}",
        "skip": DIM,
        "flag": f"bold {EMERALD}",
        "section": f"bold {FG}",
    }
)


_STDOUT_CONSOLE: Optional[Console] = None
_STDERR_CONSOLE: Optional[Console] = None


def get_console(*, stderr: bool = False) -> Console:
    """Return a shared Console configured with the Research Noir theme."""
    global _STDOUT_CONSOLE, _STDERR_CONSOLE
    if stderr:
        if _STDERR_CONSOLE is None:
            _STDERR_CONSOLE = Console(theme=NOIR_THEME, stderr=True, highlight=False)
        return _STDERR_CONSOLE
    if _STDOUT_CONSOLE is None:
        _STDOUT_CONSOLE = Console(theme=NOIR_THEME, stderr=False, highlight=False)
    return _STDOUT_CONSOLE


def print_category_header(category: str, *, console: Optional[Console] = None) -> None:
    """Print a subtle hairline category divider for grouped scan output."""
    label = category.strip().upper()
    out = console or get_console()
    title = Text()
    title.append("── ", style=BORDER)
    title.append(label, style=f"bold {FG}")
    out.print()
    out.print(Rule(title=title, align="left", characters="─", style=BORDER))


def make_scan_progress(*, transient: bool = True) -> Progress:
    """Build a Research Noir Rich Progress bar with live hit counter and timer."""
    return Progress(
        SpinnerColumn(spinner_name="dots", style=EMERALD),
        TextColumn("{task.description}"),
        BarColumn(
            bar_width=24,
            style=TRACK,
            complete_style=EMERALD,
            finished_style=EMERALD,
            pulse_style=EMERALD_DIM,
        ),
        MofNCompleteColumn(),
        TextColumn(f"[{DIM}]·[/{DIM}]"),
        TextColumn(f"[{EMERALD}]{{task.fields[hits]}} hits[/{EMERALD}]"),
        TextColumn(f"[{DIM}]·[/{DIM}]"),
        TimeElapsedColumn(),
        transient=transient,
        console=get_console(),
    )


def make_media_progress(*, transient: bool = True) -> Progress:
    """Build a Research Noir Rich Progress bar for media/asset downloads."""
    return Progress(
        SpinnerColumn(spinner_name="dots", style=EMERALD),
        TextColumn("{task.description}"),
        BarColumn(
            bar_width=24,
            style=TRACK,
            complete_style=EMERALD,
            finished_style=EMERALD,
        ),
        MofNCompleteColumn(),
        TextColumn(f"[{DIM}]{{task.percentage:>3.0f}}%[/{DIM}]"),
        transient=transient,
        console=get_console(),
    )


def print_scan_summary(
    *,
    total_found: int,
    total_skipped: int = 0,
    total_errors: int = 0,
    total_checked: int = 0,
    elapsed_seconds: Optional[float] = None,
    show_all: bool = False,
) -> None:
    """Render the end-of-scan Research Noir summary footer."""
    console = get_console()
    console.print()
    console.print(Rule(characters="─", style=BORDER))

    line = Text()
    if not show_all and total_found == 0 and total_skipped == 0:
        line.append(f"  {GLYPH_AVAILABLE} ", style=ROSE)
        line.append("no hits found", style=f"bold {FG}")
        if total_checked:
            line.append(f"  ·  {total_checked} checked", style=DIM)
    else:
        line.append(f"  {GLYPH_TAKEN} ", style=EMERALD)
        line.append("scan complete", style=f"bold {FG}")
        line.append("   ", style=DIM)
        line.append(f"{total_found}", style=f"bold {EMERALD}")
        line.append(" hits", style=MUTED)
        if total_checked:
            line.append(f" · {total_checked} checked", style=DIM)
        if total_skipped:
            line.append(f" · {total_skipped} skipped", style=DIM)
        if total_errors:
            line.append(f" · {total_errors} errors", style=AMBER)

    if elapsed_seconds is not None:
        line.append(f"   {elapsed_seconds:.1f}s", style=DIM)

    console.print(line)


def print_status_line(kind: str, message: str) -> None:
    """Print a consistent Research Noir status/notice line."""
    console = get_console()
    glyph_map = {
        "ok": (GLYPH_TAKEN, EMERALD, FG),
        "info": ("›", EMERALD, MUTED),
        "warn": (GLYPH_ERROR, AMBER, AMBER),
        "error": (GLYPH_AVAILABLE, ROSE, ROSE),
    }
    glyph, g_style, m_style = glyph_map.get(kind, ("›", DIM, FG))
    text = Text()
    text.append(f"  {glyph} ", style=f"bold {g_style}")
    text.append(message, style=m_style)
    console.print(text)


def print_callout(title: str, body: str, *, accent: str = AMBER) -> None:
    """Print a compact left-accented callout panel for tips or warnings."""
    console = get_console()
    console.print()
    console.print(
        Panel(
            body,
            title=f"[bold {accent}]{title}[/bold {accent}]",
            title_align="left",
            border_style=BORDER,
            box=box.ROUNDED,
            padding=(0, 1),
        )
    )
