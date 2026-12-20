"""Argument parser for the main ``doxxx`` command."""

from doxxx.cli.help_formatter import MAIN_EXAMPLES, MAIN_USAGE_LINE, ResearchNoirArgumentParser
from doxxx.cli.proxy_cli import PROXY_STRATEGIES
from doxxx.core import limits
from doxxx.core.cross_scan import DEFAULT_DEPTH, DEFAULT_SWEEP, EMAIL_CHOICES, LINK_CHOICES
from doxxx.core.phone import DEFAULT_REGION

MAX_PERMUTATIONS_LIMIT = 100

_arg_type = limits.arg_type


def build_parser() -> ResearchNoirArgumentParser:
    parser = ResearchNoirArgumentParser(
        prog="doxxx",
        usage_line=MAIN_USAGE_LINE,
        examples=MAIN_EXAMPLES,
        description="find out how much of you is already out there — email, username & phone OSINT recon.",
    )

    parser.add_argument(
        "target",
        nargs="?",
        help="Email, phone number or username; the type is detected automatically "
        "(a leading @ forces username)",
    )

    target_section = parser.add_argument_group("targets")
    group = target_section.add_mutually_exclusive_group(required=False)

    group.add_argument("-u", "--username", help="Username to scan across platforms")
    group.add_argument("-e", "--email", help="Email to scan across platforms")
    group.add_argument("-ph", "--phone", help="Phone number to scan (E.164 or US national format)")

    group.add_argument(
        "-uf", "--username-file", help="File containing usernames (one per line)"
    )
    group.add_argument(
        "-ef", "--email-file", help="File containing emails (one per line)"
    )
    group.add_argument(
        "-pf", "--phone-file", help="File containing phone numbers (one per line)"
    )

    target_section.add_argument(
        "--region",
        default=DEFAULT_REGION,
        metavar="CC",
        help="Default ISO-2 country code for national-format phone numbers (default: US, e.g. GB, CA, DE)",
    )
    target_section.add_argument(
        "--phone-names",
        action="store_true",
        help="For phone scans, also fetch people-search listings to guess associated names "
        "(unverified personal data; off by default)",
    )
    target_section.add_argument(
        "--email-domains",
        help="Generate emails from username input using named provider scopes (comma-separated)",
    )

    scope_section = parser.add_argument_group("scope & filtering")
    scope_section.add_argument("-c", "--category", nargs="+", help="Scan all platforms in a category (comma-separated for multiple)")
    scope_section.add_argument("-m", "--module", nargs="+", help="Scan a specific module (comma-separated for multiple)")
    scope_section.add_argument(
        "--allow-loud",
        action="store_true",
        help="Enable scanning sites that may send emails/notifications (password resets, etc.)",
    )
    scope_section.add_argument(
        "--no-nsfw",
        action="store_true",
        help="Disable NSFW site scanning",
    )
    scope_section.add_argument(
        "-s",
        "--stop",
        type=_arg_type(limits.check_stop),
        default=MAX_PERMUTATIONS_LIMIT,
        help="Limit permutations",
    )

    output_section = parser.add_argument_group("output & exports")
    output_section.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="Enable verbose output to show urls of the websites",
    )
    output_section.add_argument(
        "--all",
        action="store_true",
        help="Show all results including Not Found/Not Registered/Error/Skipped",
    )
    output_section.add_argument(
        "--no-banner",
        action="store_true",
        help="Suppress the startup header banner",
    )
    output_section.add_argument("-f", "--format", choices=["csv", "json", "pdf"], help="Output format")
    output_section.add_argument("-o", "--output", type=str, help="Output file path")
    output_section.add_argument(
        "--no-pdf-media",
        action="store_true",
        help="Disable profile photo media fetching in PDF report generation",
    )

    network_section = parser.add_argument_group("network & runtime")
    network_section.add_argument(
        "-t",
        "--timeout",
        type=_arg_type(limits.check_timeout),
        help="Override default request timeout in seconds",
    )
    network_section.add_argument(
        "-C",
        "--concurrency",
        type=_arg_type(limits.check_concurrency),
        help="Override default concurrency limit (1-500, default: 60 user / 25 email)",
    )
    network_section.add_argument(
        "-d", "--delay", type=_arg_type(limits.check_delay), default=0,
        help="Seconds to wait between targets (bulk files, permutations, --email-domains)"
    )
    network_section.add_argument(
        "--proxy",
        action="append",
        metavar="URL",
        help="Proxy URL or host:port[:user:pass] (repeatable or comma-separated)",
    )
    network_section.add_argument(
        "-P",
        "--proxy-file",
        type=str,
        help="Path to proxy list file (one proxy per line; supports host:port:user:pass)",
    )
    network_section.add_argument(
        "--use-proxies",
        action="store_true",
        help="Use saved proxy pool from ~/.config/doxxx/proxies.txt (manage via 'doxxx proxy')",
    )
    network_section.add_argument(
        "--tor",
        action="store_true",
        help="Route scans through local Tor SOCKS5 proxy (socks5h://127.0.0.1:9050)",
    )
    network_section.add_argument(
        "--validate-proxies",
        action="store_true",
        help="Test proxies before scanning, drop dead ones, and sort fastest-first",
    )
    network_section.add_argument(
        "--proxy-retries",
        type=_arg_type(limits.check_proxy_retries),
        default=None,
        metavar="N",
        help=f"Retry blocked/errored modules on a different proxy (0-{limits.MAX_PROXY_RETRIES}, default: 2 for pools / 1 for single)",
    )
    network_section.add_argument(
        "--proxy-strategy",
        choices=list(PROXY_STRATEGIES),
        default="smart",
        help="Proxy selection strategy: smart (latency + cooldown), round-robin, or random",
    )
    network_section.add_argument(
        "--proxy-fallback",
        action="store_true",
        help="Fall back to direct IP if all proxies fail for a module (off by default: fail-closed)",
    )

    pivot_section = parser.add_argument_group("cross-scan & intelligence")
    pivot_section.add_argument(
        "--cross-scan",
        action="store_true",
        help="Follow usernames, links, and email addresses exposed by results and scan them too",
    )
    pivot_section.add_argument(
        "--cross-links",
        choices=list(LINK_CHOICES),
        default="all",
        help="Which links a cross-scan may pivot from: all, verified, or none",
    )
    pivot_section.add_argument(
        "--cross-emails",
        choices=list(EMAIL_CHOICES),
        default="verified",
        help="Which exposed addresses a cross-scan may scan as emails: all, verified, or none (default: verified)",
    )
    pivot_section.add_argument(
        "--cross-depth",
        type=_arg_type(limits.check_cross_depth),
        default=DEFAULT_DEPTH,
        help=f"Rounds of link-following (default: {DEFAULT_DEPTH}, max: {limits.MAX_CROSS_DEPTH})",
    )
    pivot_section.add_argument(
        "--cross-sweep",
        type=_arg_type(limits.check_cross_sweep),
        default=DEFAULT_SWEEP,
        metavar="N",
        help=f"Max targets swept across all modules during cross-scan; 0 disables sweeping (default: {DEFAULT_SWEEP}, max: {limits.MAX_CROSS_SWEEP})",
    )
    pivot_section.add_argument(
        "--hudson", "--hudson-scan",
        action="store_true",
        dest="hudson_scan",
        help="Check for infostealer intelligence using Hudson Rock's API",
    )

    util_section = parser.add_argument_group("utility")
    util_section.add_argument(
        "-lu",
        "--list-user",
        action="store_true",
        help="List all available modules for username scanning",
    )
    util_section.add_argument(
        "-le",
        "--list-email",
        action="store_true",
        help="List all available modules for email scanning",
    )
    util_section.add_argument(
        "-lp",
        "--list-phone",
        action="store_true",
        help="List all available modules for phone scanning",
    )
    util_section.add_argument(
        "--list-email-domains",
        action="store_true",
        help="List available email provider domain scopes",
    )
    util_section.add_argument("-U", "--update", action="store_true", help="Update the tool")
    util_section.add_argument("--version", action="store_true", help="Print version")

    return parser
