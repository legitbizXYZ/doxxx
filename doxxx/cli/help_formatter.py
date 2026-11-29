"""Research Noir Rich help renderer for doxxx CLI."""

from __future__ import annotations

import argparse
from typing import Any

from rich.rule import Rule
from rich.table import Table
from rich.text import Text

from doxxx.cli.banner import BRAND_TAG
from doxxx.cli.theme import BORDER, DIM, EMERALD, FG, MUTED, get_console
from doxxx.core.version import load_local_version


def _format_option_strings(action: argparse.Action) -> str:
    parts = list(action.option_strings)
    if action.nargs != 0:
        metavar = action.metavar
        if metavar is None:
            if action.choices:
                metavar = "{" + ",".join(str(c) for c in action.choices) + "}"
            else:
                metavar = action.dest.upper()
        if isinstance(metavar, tuple):
            metavar = " ".join(metavar)
        return f"{', '.join(parts)} {metavar}"
    return ", ".join(parts)


class ResearchNoirArgumentParser(argparse.ArgumentParser):
    """ArgumentParser that renders --help in the legit{biz} Research Noir style."""

    def print_help(self, file: Any = None) -> None:
        if file is not None:
            super().print_help(file)
            return

        console = get_console()
        version, _ = load_local_version()

        # Header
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

        if self.description:
            console.print(f"  [{MUTED}]{self.description}[/{MUTED}]")
            console.print()

        # Usage line
        usage = Text()
        usage.append("  usage  ", style=f"bold {DIM}")
        usage.append("doxxx ", style=f"bold {EMERALD}")
        usage.append("(-u USER | -e EMAIL | -uf FILE | -ef FILE) ", style=FG)
        usage.append("[options]", style=MUTED)
        console.print(usage)
        console.print()

        # Render argument groups
        for group in self._action_groups:
            actions = [
                a for a in group._group_actions if a.help is not argparse.SUPPRESS
            ]
            if not actions:
                continue

            title = (group.title or "options").lower()
            if title == "options":
                title = "general"

            sec = Text()
            sec.append("  ── ", style=BORDER)
            sec.append(title.upper(), style=f"bold {FG}")
            sec.append(" ", style=BORDER)
            console.print(sec)

            table = Table.grid(padding=(0, 2), expand=True)
            table.add_column(width=4)
            table.add_column(width=30, no_wrap=False)
            table.add_column(ratio=1)

            for action in actions:
                opt_str = _format_option_strings(action)
                help_text = (action.help or "").strip()
                table.add_row(
                    "",
                    Text(opt_str, style=f"bold {EMERALD}"),
                    Text(help_text, style=MUTED),
                )

            console.print(table)
            console.print()

        # Quick examples footer
        ex_head = Text()
        ex_head.append("  ── ", style=BORDER)
        ex_head.append("EXAMPLES", style=f"bold {FG}")
        console.print(ex_head)

        examples = [
            ("doxxx -u johndoe", "Scan username across all platforms"),
            ("doxxx -e user@example.com -c dev", "Scan email across developer platforms"),
            ("doxxx -u johndoe --cross-scan", "Scan and recursively pivot on exposed links"),
            ("doxxx -u johndoe -f pdf -o dossier.pdf", "Export a Research Noir PDF dossier"),
        ]
        ex_table = Table.grid(padding=(0, 2))
        ex_table.add_column(width=42)
        ex_table.add_column()
        for cmd, desc in examples:
            ex_table.add_row(
                Text(f"    {cmd}", style=FG),
                Text(desc, style=DIM),
            )
        console.print(ex_table)
        console.print()
