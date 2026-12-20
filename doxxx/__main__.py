import json
import sys
import os
import tempfile
import time

from itertools import islice
from dataclasses import replace

from doxxx.cli.banner import print_banner, route_label
from doxxx.cli.args import build_parser
from doxxx.cli.module_list import print_email_domain_scopes, print_module_list
from doxxx.cli.targets import _csv_names, resolve_target  # noqa: F401  (re-exported for tests)
from doxxx.cli.theme import (
    DIM,
    EMERALD,
    FG,
    MUTED,
    Fore,
    Style,
    get_console,
    print_scan_summary,
    print_status_line,
)
from doxxx.cli.proxy_cli import (
    configure_scan_proxies,
    run_proxy_subcommand,
)
from doxxx.cli.tips import (
    print_loud_skip_tip,
    print_phone_exposure_summary,
    print_proxy_summary,
    print_proxy_tip,
    print_web_app_tip,
)
from doxxx.core import formatter
from doxxx.core.cross_scan import (
    CrossScanConfig,
    run_cross_scan,
)
from doxxx.core.email_orchestrator import (
    run_email_category_batch,
    run_email_full_batch,
    run_email_module_batch,
)
from doxxx.core.helpers import (
    ScanConfig,
    find_module,
    find_phone_module,
    load_phone_categories,
    get_site_name,
    is_loud,
    is_valid_email,
    load_categories,
    find_category,
    parse_email_domain_scopes,
)
from doxxx.core.output_path import export_path_for_target
from doxxx.core.orchestrator import (
    run_user_category,
    run_user_full,
    run_user_module,
)
from doxxx.core.result import Result, Status
from doxxx.core.version import load_local_version
from doxxx.core.hudson import run_hudson_scan
from doxxx.utils.update import update_self
from doxxx.utils.updater_logic import check_for_updates
from doxxx.core.loud_prompt import check_loud_module_permission
from doxxx.core import limits
from doxxx.core.patterns import expand_patterns_random, count_patterns
from doxxx.core.terminal import rich_safe, strip_terminal_controls
from doxxx.core.proxy import get_proxy_manager
from doxxx.core.phone import (
    normalize_phone,
    normalize_region,
)
from doxxx.core.phone_names import possible_names
from doxxx.core.phone_orchestrator import (
    run_phone_category_batch,
    run_phone_full_batch,
    run_phone_module_batch,
)

# Color configs
R = Fore.RED
G = Fore.GREEN
C = Fore.CYAN
Y = Fore.YELLOW
X = Fore.RESET



_arg_type = limits.arg_type


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "proxy":
        sys.exit(run_proxy_subcommand(sys.argv[2:]))

    if "--only-found" in sys.argv:
        print(f"{Fore.YELLOW}[!] The '--only-found' flag is deprecated and has been removed.{Style.RESET_ALL}")
        print(f"{Fore.YELLOW}[!] Showing only found modules is now the DEFAULT behavior.{Style.RESET_ALL}")
        print(f"{Fore.YELLOW}[!] To show all results, use the '--all' flag.{Style.RESET_ALL}")
        sys.exit(1)

    parser = build_parser()
    args = parser.parse_args()

    if args.concurrency is not None:
        from doxxx.core.email_orchestrator import set_concurrency as set_email_concurrency
        from doxxx.core.orchestrator import set_concurrency as set_user_concurrency
        set_email_concurrency(args.concurrency)
        set_user_concurrency(args.concurrency)

    if args.update:
        if not update_self():
            sys.exit(1)
        print(f"[{G}+{X}] {G}Update successful. Please restart the tool.{X}")
        sys.exit(0)

    if args.version:
        version, _ = load_local_version()
        console = get_console()
        console.print(f"  [bold {EMERALD}]doxxx[/bold {EMERALD}] [{DIM}]v{version}[/{DIM}] [{MUTED}]· legit{{biz}} —research[/{MUTED}]")
        sys.exit(0)

    if args.list_email_domains:
        print_email_domain_scopes()
        return

    if args.list_user or args.list_email or args.list_phone:
        print_module_list(args)
        return

    try:
        phone_region = normalize_region(args.region)
        target_kind, target_value = resolve_target(args)
    except ValueError as e:
        print(f"{R}[✘] Error: {e}{X}")
        sys.exit(1)
    if args.target and (args.username_file or args.email_file or args.phone_file):
        print(f"{R}[✘] Error: use either a positional target or a target flag, not both{X}")
        sys.exit(1)
    args.username = target_value if target_kind == "username" else None
    args.email = target_value if target_kind == "email" else None
    is_phone = target_kind == "phone" or bool(args.phone_file)

    if is_phone and args.email_domains:
        print(f"{R}[✘] Error: --email-domains can only be used with username input.{X}")
        sys.exit(1)
    if is_phone and args.hudson_scan:
        print(f"{R}[✘] Error: --hudson does not support phone numbers.{X}")
        sys.exit(1)
    if is_phone and args.cross_scan:
        print(f"{Y}[!] --cross-scan does not support phone numbers yet; ignoring it.{X}")
        args.cross_scan = False

    if args.email_domains and (args.email or args.email_file):
        print(f"{R}[✘] Error: --email-domains can only be used with username input.{X}")
        sys.exit(1)

    email_domains: tuple[str, ...] = ()
    if args.email_domains:
        try:
            email_domains = parse_email_domain_scopes(args.email_domains)
        except ValueError as e:
            print(f"{R}[✘] Error: {e}{X}")
            sys.exit(1)
        if not email_domains:
            print(f"{R}[✘] Error: --email-domains requires at least one scope.{X}")
            sys.exit(1)

    if not (args.username or args.email or args.username_file or args.email_file or is_phone):
        parser.print_help()
        return

    if args.output and not args.format:
        ext = args.output.lower()
        if ext.endswith('.json'):
            args.format = 'json'
        elif ext.endswith('.csv'):
            args.format = 'csv'
        elif ext.endswith('.pdf'):
            args.format = 'pdf'
        else:
            print(f"\n{Fore.RED}[✘] Specify output format using -f (json, csv, pdf) or use a known file extension.{Style.RESET_ALL}")
            sys.exit(1)

    # Initialize proxy manager before applying global scan timeout so
    # --validate-proxies keeps its own capped probe timeout.
    has_proxy = configure_scan_proxies(args)

    if args.timeout is not None:
        from doxxx.core.helpers import set_global_timeout
        set_global_timeout(args.timeout)

    check_for_updates()
    if not args.no_banner:
        manager = get_proxy_manager() if has_proxy else None
        print_banner(route=route_label(
            tor=bool(getattr(args, "tor", False)),
            proxy_count=manager.count() if manager else 0,
        ))


    # Handle phone targets (no permutations)
    if is_phone:
        phone_targets = [target_value] if target_kind == "phone" else []
        if args.phone_file:
            try:
                with open(args.phone_file, "r", encoding="utf-8") as f:
                    for line in f:
                        line = line.strip()
                        if not line or line.startswith("#"):
                            continue
                        normalized = normalize_phone(line, region=phone_region)
                        if normalized:
                            phone_targets.append(normalized)
                        else:
                            print(f"{Y}[!] Skipping invalid phone number: {line}{X}")
            except FileNotFoundError:
                print(f"{R}[✘] Error: File not found: {args.phone_file}{X}")
                sys.exit(1)
            except Exception as e:
                print(f"{R}[✘] Error reading phone file: {e}{X}")
                sys.exit(1)
            if not phone_targets:
                print(f"{R}[✘] Error: No valid phone numbers found in {args.phone_file}{X}")
                sys.exit(1)
            print(f"{C}[+] Loaded {len(phone_targets)} phone numbers from {args.phone_file}{X}")
        is_email = False
        targets_found = phone_targets
    # Handle bulk email file
    elif args.email_file:
        try:
            with open(args.email_file, "r", encoding="utf-8") as f:
                emails = [
                    line.strip()
                    for line in f
                    if line.strip() and not line.strip().startswith("#")
                ]

            # Validate email formats
            valid_emails = []
            for email in emails:
                if is_valid_email(email):
                    valid_emails.append(email)
                else:
                    print(f"{Y}[!] Skipping invalid email format: {email}{X}")

            if not valid_emails:
                print(f"{R}[✘] Error: No valid emails found in {args.email_file}{X}")
                sys.exit(1)

            print(
                f"{C}[+] Loaded {len(valid_emails)} {'email' if len(valid_emails) == 1 else 'emails'} from {args.email_file}{X}"
            )
            is_email = True
            targets_found = valid_emails
        except FileNotFoundError:
            print(f"{R}[✘] Error: File not found: {args.email_file}{X}")
            sys.exit(1)
        except Exception as e:
            print(f"{R}[✘] Error reading email file: {e}{X}")
            sys.exit(1)
    # Handle bulk username file
    elif args.username_file:
        try:
            with open(args.username_file, "r", encoding="utf-8") as f:
                usernames = [
                    line.strip()
                    for line in f
                    if line.strip() and not line.strip().startswith("#")
                ]
            if not usernames:
                print(
                    f"{R}[✘] Error: No valid usernames found in {args.username_file}{X}"
                )
                sys.exit(1)
            print(
                f"{C}[+] Loaded {len(usernames)} {'username' if len(usernames) == 1 else 'usernames'} from {args.username_file}{X}"
            )
            is_email = bool(email_domains)
            targets_found = usernames
        except FileNotFoundError:
            print(f"{R}[✘] Error: File not found: {args.username_file}{X}")
            sys.exit(1)
        except Exception as e:
            print(f"{R}[✘] Error reading username file: {e}{X}")
            sys.exit(1)
    else:
        is_email = args.email is not None or bool(email_domains)
        if args.email and not is_valid_email(args.email):
            print(R + "[✘] Error: Invalid email format." + X)
            sys.exit(1)

        target_name = args.username or args.email
        targets_found = [target_name]

    # Handle permutations (only for single username/email)

    targets = list(targets_found) if is_phone else []
    from_file = bool(args.username_file or args.email_file)
    for target_name in ([] if is_phone else targets_found):
        shown_name = strip_terminal_controls(target_name)
        try:
            username_targets = list(islice(expand_patterns_random(target_name), args.stop))
            problem = "" if username_targets else "expands to no targets (empty or reversed [...] range)"
        except ValueError as e:
            username_targets, problem = [], f"is not a valid pattern: {e}"
        if problem:
            if not from_file:
                print(f"{R}[✘] Error: '{shown_name}' {problem}{X}")
                print(f"{Y}[i] Escape literal brackets as \\[ and \\] (see docs/PATTERNS.md){X}")
                sys.exit(1)
            print(f"{Y}[!] Skipping '{shown_name}': {problem}{X}")
            continue
        temp_targets = username_targets
        if email_domains:
            temp_targets = [
                f"{username}@{domain}"
                for username in username_targets
                for domain in email_domains
            ]
        targets.extend(temp_targets)
        if len(username_targets) > 1:
            total = count_patterns(target_name)
            if total > len(username_targets):
                print(
                    C + f"[+] Scanning {len(username_targets)} of {total} permutations" + Style.RESET_ALL
                )
            else:
                print(
                    C + f"[+] Scanning {len(username_targets)} permutations" + Style.RESET_ALL
                )

    if not targets:
        print(f"{R}[✘] Error: No valid targets to scan.{X}")
        sys.exit(1)

    if email_domains:
        valid_targets = []
        for target in targets:
            if is_valid_email(target):
                valid_targets.append(target)
            else:
                print(f"{Y}[!] Skipping invalid generated email: {target}{X}")
        targets = valid_targets
        if not targets:
            print(f"{R}[✘] Error: No valid generated emails found.{X}")
            sys.exit(1)

    results = []
    show_all = args.all
    if args.module and not args.all:
        raw_module_str = ",".join(args.module) if isinstance(args.module, list) else args.module
        requested_modules = [m.strip() for m in raw_module_str.split(",") if m.strip()]
        if len(requested_modules) <= 10:
            show_all = True

    config = ScanConfig(
        allow_loud=args.allow_loud,
        show_all=show_all,
        no_nsfw=args.no_nsfw,
        verbose=args.verbose,
        timeout=args.timeout,
    )

    validated_modules = []
    validated_categories = []

    if args.hudson_scan:
        if args.cross_scan:
            print(f"{R}[✘] Error: --cross-scan cannot be used with --hudson {X}")
            sys.exit(1)
        if args.category or args.module:
            print(f"{R}[✘] Error: --hudson cannot be used with -m or -c {X}")
            print(f"{Y}[i] Use it independently{X}")
            sys.exit(1)
    else:
        kind_label = "Phone" if is_phone else ("Email" if is_email else "User")
        kind_lower = kind_label.lower()
        if args.module:
            raw_module_str = ",".join(args.module) if isinstance(args.module, list) else args.module
            requested_modules = [m.strip() for m in raw_module_str.split(",") if m.strip()]
            
            if not requested_modules:
                print(R + f"[✘] Error: No valid {kind_lower} modules specified." + Style.RESET_ALL)
                sys.exit(1)

            for m in requested_modules:
                if is_phone:
                    found = find_phone_module(m.replace(".", "_"), args.no_nsfw)
                else:
                    found = find_module(m.replace(".", "_"), is_email, args.no_nsfw)
                if not found:
                    print(
                        R
                        + f"[✘] Error: {kind_label} module '{m}' not found."
                        + Style.RESET_ALL
                    )
                    sys.exit(1)
                validated_modules.extend(found)
        elif args.category:
            raw_category_str = ",".join(args.category) if isinstance(args.category, list) else args.category
            requested_categories = [c.strip() for c in raw_category_str.split(",") if c.strip()]
            
            if not requested_categories:
                print(R + f"[✘] Error: No valid {kind_lower} categories specified." + Style.RESET_ALL)
                sys.exit(1)

            categories_dict = (
                load_phone_categories(args.no_nsfw)
                if is_phone
                else load_categories(is_email, args.no_nsfw)
            )
            for c in requested_categories:
                cat_path = categories_dict.get(c)
                if not cat_path:
                    print(
                        R
                        + f"[✘] Error: {kind_label} category '{c}' not found."
                        + Style.RESET_ALL
                    )
                    sys.exit(1)
                validated_categories.append(cat_path)

    scan_started = time.monotonic()
    for i, target in enumerate(targets):
        target_results = []
        if i != 0 and args.delay:
            time.sleep(args.delay)

        shown_target = strip_terminal_controls(target)
        mode_label = "phone" if is_phone else ("email" if is_email else "username")
        console = get_console()
        console.print(
            f"\n  [bold {EMERALD}]›[/bold {EMERALD}] [{DIM}]target[/{DIM}]  "
            f"[bold {FG}]{shown_target}[/bold {FG}]  [{DIM}]· {mode_label}[/{DIM}]"
        )


        if args.hudson_scan:
            target_results.extend(run_hudson_scan(target, is_email))


        elif args.module:
            fn_module = (
                run_phone_module_batch
                if is_phone
                else run_email_module_batch if is_email else run_user_module
            )
            modules_to_run = []
            scan_kind = "phone" if is_phone else ("email" if is_email else "user")
            for module in validated_modules:
                site_name = get_site_name(module)
                if not config.allow_loud and is_loud(site_name, kind=scan_kind):
                    if not check_loud_module_permission(site_name, target):
                        skipped = Result.skipped().update(
                            site_name=site_name,
                            username=target,
                            category=find_category(module) or "Unknown",
                            is_email=is_email,
                            is_phone=is_phone,
                        )
                        skipped.show(config, console=get_console())
                        target_results.append(skipped)
                        continue
                    per_module_config = replace(config, allow_loud=True)
                    target_results.extend(fn_module(module, target, per_module_config))
                else:
                    modules_to_run.append(module)

            if modules_to_run:
                target_results.extend(fn_module(modules_to_run, target, config))

        elif args.category:
            fn_category = (
                run_phone_category_batch
                if is_phone
                else run_email_category_batch if is_email else run_user_category
            )
            for cat_path in validated_categories:
                target_results.extend(
                    fn_category(
                        cat_path,
                        target,
                        config,
                    )
                )
        else:
            fn_full = (
                run_phone_full_batch
                if is_phone
                else run_email_full_batch if is_email else run_user_full
            )
            target_results.extend(fn_full(target, config))



        if args.cross_scan:
            target_results.extend(
                run_cross_scan(
                    target_results,
                    config,
                    CrossScanConfig(
                        links=args.cross_links,
                        emails=args.cross_emails,
                        sweep=args.cross_sweep,
                        depth=args.cross_depth,
                        modules=_csv_names(args.module),
                        categories=_csv_names(args.category),
                    ),
                )
            )
            
        if is_phone:
            name_entries = possible_names(
                target_results, include_listings=args.phone_names
            )
            if name_entries:
                console.print(
                    f"\n  [bold {EMERALD}]possible names[/bold {EMERALD}] "
                    f"[{DIM}](leads, not identities)[/{DIM}]"
                )
                for entry in name_entries:
                    origin = (
                        "unverified listing"
                        if entry["origin"] == "listing"
                        else "label"
                    )
                    console.print(
                        f"  [{FG}]{rich_safe(entry['name'])}[/{FG}] "
                        f"[{DIM}]· {rich_safe(entry['source'])} · {origin}[/{DIM}]"
                    )

        for r in target_results:
            r.seed_target = target
            
        results.extend(target_results)
    is_pdf_export = args.format == "pdf" or (args.output and args.output.lower().endswith(".pdf"))

    if args.output or args.format:
        default_ext = args.format if args.format else "pdf"
        if is_pdf_export:
            default_ext = "pdf"

        target_to_results: dict[str, list[Result]] = {}
        for r in results:
            t = getattr(r, "seed_target", None)
            if not t:
                t = getattr(r, "username", None)
            if not t:
                t = targets_found[0] if targets_found else "Target"
            if t not in target_to_results:
                target_to_results[t] = []
            target_to_results[t].append(r)

        multiple_targets = len(target_to_results) > 1
        for index, (t, t_results) in enumerate(target_to_results.items(), start=1):
            try:
                t_output = os.fspath(
                    export_path_for_target(
                        requested=args.output,
                        target=str(t),
                        index=index,
                        multiple=multiple_targets,
                        default_ext=default_ext,
                    )
                )
            except ValueError as e:
                print(f"\n{R}[✘] {e}{X}")
                continue

            if is_pdf_export:
                version_str, _ = load_local_version()
                scan_type_str = "Phone" if is_phone else ("Email" if is_email else "Username")
                if args.cross_scan:
                    scan_type_str = f"Cross-Scan ({scan_type_str})"
                elif args.hudson_scan:
                    scan_type_str = f"Infostealer ({scan_type_str})"

                try:
                    pdf_bytes = formatter.into_pdf(
                        t_results,
                        target=t,
                        scan_type=scan_type_str,
                        total_modules=len(t_results),
                        include_media=not args.no_pdf_media,
                        version=version_str,
                    )
                    os.makedirs(os.path.dirname(os.path.abspath(t_output)), exist_ok=True)
                    with open(t_output, "wb") as f:
                        f.write(pdf_bytes)
                    print_status_line("ok", f"PDF dossier saved → {t_output}")
                except ImportError as e:
                    print_status_line("error", f"PDF export failed for {t}: {e}")
                except Exception as e:
                    print_status_line("error", f"Failed to generate PDF report for {t}: {e}")

            elif args.format == "json":
                new_items = formatter.get_json_data(t_results)
                data = []

                if os.path.exists(t_output):
                    try:
                        with open(t_output, "r", encoding="utf-8") as f:
                            content = f.read().strip()
                            if content:
                                old = json.loads(content)
                                if not isinstance(old, list):
                                    raise ValueError(
                                        f"Expected JSON array, got {type(old).__name__}"
                                    )
                                data = old
                    except Exception as e:
                        print_status_line("error", f"Failed to append to existing JSON file at {t_output}: {e}")
                        continue

                data.extend(new_items)
                try:
                    dir_name = os.path.dirname(os.path.abspath(t_output))
                    os.makedirs(dir_name, exist_ok=True)
                    temp_file = tempfile.NamedTemporaryFile(
                        "w", dir=dir_name, delete=False, encoding="utf-8"
                    )
                    try:
                        with temp_file as f:
                            json.dump(data, f, indent=2, ensure_ascii=False)
                        os.replace(temp_file.name, t_output)
                    except Exception:
                        if os.path.exists(temp_file.name):
                            os.remove(temp_file.name)
                        raise
                    print_status_line("ok", f"JSON results saved → {t_output}")
                except Exception as e:
                    print_status_line("error", f"Failed to save JSON report to {t_output}: {e}")

            elif args.format == "csv":
                try:
                    os.makedirs(os.path.dirname(os.path.abspath(t_output)), exist_ok=True)
                    try:
                        with open(t_output, "r", encoding="utf-8") as init_file:
                            has_content = init_file.read().strip() != ""
                    except FileNotFoundError:
                        has_content = False

                    content_csv = formatter.into_csv(t_results, include_header=not has_content)

                    with open(t_output, "a", encoding="utf-8") as f:
                        if has_content:
                            f.write("\n")
                        f.write(content_csv)
                    print_status_line("ok", f"CSV results saved → {t_output}")
                except Exception as e:
                    print_status_line("error", f"Failed to save CSV report to {t_output}: {e}")


    total_found = len([r for r in results if r.is_found()])
    total_skipped = len([r for r in results if r.status == Status.SKIPPED])
    total_errors = len([r for r in results if r.status == Status.ERROR])
    elapsed = time.monotonic() - scan_started

    print_scan_summary(
        total_found=total_found,
        total_skipped=total_skipped,
        total_errors=total_errors,
        total_checked=len(results),
        elapsed_seconds=elapsed,
        show_all=config.show_all,
    )
    if is_phone:
        print_phone_exposure_summary(results)
    # Skips that carry a reason are not loud ones (a missing optional dependency).
    print_loud_skip_tip(
        len([r for r in results if r.status == Status.SKIPPED and not r.has_reason()])
    )
    proxy_mgr = get_proxy_manager()
    if proxy_mgr is not None:
        print_proxy_summary(proxy_mgr.stats())
    print_proxy_tip(results, has_proxy=has_proxy)
    print_web_app_tip()

if __name__ == "__main__":
    main()
