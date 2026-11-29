"""CLI tips, intelligence service recommendations, and operational hints."""

from typing import Sequence

from doxxx.cli.theme import AMBER, DIM, EMERALD, FG, MUTED, print_callout, print_status_line
from doxxx.core.result import Result, Status

_BLOCKED_KEYWORDS = (
    "403",
    "429",
    "waf",
    "cloudflare",
    "timed out",
    "timeout",
    "curl: (28)",
    "connection closed",
    "rate limit",
)


def print_web_app_tip() -> None:
    """No-op: upstream web-app promo removed in doxxx."""
    return None


def print_proxy_tip(results: Sequence[Result], has_proxy: bool = False) -> None:
    """Surface regional / WAF blocks and recommend proxy routing if not already configured."""
    if has_proxy:
        return

    blocked_count = sum(
        1
        for r in results
        if r.status == Status.ERROR
        and any(kw in str(r.reason or "").lower() for kw in _BLOCKED_KEYWORDS)
    )

    if blocked_count > 0:
        body = (
            f"[{FG}]{blocked_count} site(s) were unreachable[/{FG}] "
            f"[{DIM}]due to regional blocks or rate limits (403/timeout).[/{DIM}]\n"
            f"[{MUTED}]Route scans with[/{MUTED}] [bold {EMERALD}]-P / --proxy-file[/bold {EMERALD}] "
            f"[{MUTED}]to recover verdicts from blocked sites.[/{MUTED}]"
        )
        print_callout("rate-limit / waf notice", body, accent=AMBER)


def print_hudson_remediation_tip() -> None:
    """Print security guidance when infostealer compromises are detected."""
    body = (
        f"[{FG}]All credentials saved on infected computers are at risk.[/{FG}]\n"
        f"[{MUTED}]Remediation tools:[/{MUTED}] [{EMERALD}]https://www.hudsonrock.com/free-tools[/{EMERALD}]"
    )
    print_callout("security notice", body, accent=AMBER)


def print_loud_skip_tip(skipped_count: int) -> None:
    """Explain why loud modules were skipped and how to enable them."""
    if skipped_count <= 0:
        return

    print_status_line(
        "warn",
        f"{skipped_count} loud module(s) skipped (may notify target via reset email). "
        "Pass --allow-loud to include them.",
    )
