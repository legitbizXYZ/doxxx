"""Streaming scan runner used by the native messaging bridge.

Each scan request walks categories one at a time and emits a native message
per finished category, so the extension can render hits while the rest of
the sweep is still running. Orchestrators print their terminal UI to
stdout; that output is redirected to stderr because stdout carries the
native messaging protocol.
"""

from __future__ import annotations

import contextlib
import json
import socket
import sys
import time
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlsplit

from doxxx.bridge.protocol import MAX_OUTGOING
from doxxx.cli.banner import route_label
from doxxx.core import limits
from doxxx.core.email_orchestrator import (
    run_email_category_batch,
    run_email_module_batch,
    set_concurrency as set_email_concurrency,
)
from doxxx.core.helpers import (
    ScanConfig,
    find_module,
    find_phone_module,
    is_valid_email,
    load_categories,
    load_phone_categories,
    set_global_timeout,
)
from doxxx.core.orchestrator import (
    run_user_category,
    run_user_module,
    set_concurrency as set_user_concurrency,
)
from doxxx.core.phone import detect_target_kind, normalize_phone, normalize_region
from doxxx.core.phone_names import possible_names
from doxxx.core.phone_orchestrator import run_phone_category_batch, run_phone_module_batch
from doxxx.core.proxy import TOR_DEFAULT_PROXY, load_saved_proxies, set_proxy_manager
from doxxx.core.result import Result, Status

KINDS = ("username", "email", "phone")
ROUTES = ("direct", "tor", "saved")

# A right-click can grab a whole paragraph. Past these bounds the selection is
# prose, and prose must not be sent to thousands of sites.
_MAX_USERNAME_LENGTH = 64
_MAX_USERNAME_WORDS = 3

_QUOTE_PAIRS = {
    '"': '"', "'": "'", "`": "`", "<": ">", "[": "]", "{": "}", "(": ")",
    "\u201c": "\u201d", "\u2018": "\u2019", "\u00ab": "\u00bb",
}

# Chrome drops the connection when a host message exceeds 1 MB.
_MESSAGE_LIMIT = MAX_OUTGOING - 1024
_MAX_ERROR_DETAILS = 200
_MAX_REASON_LENGTH = 300


def clean_selection(raw: str) -> str:
    """Trim a browser selection down to the likely target.

    Selections usually carry the surrounding quotes or the sentence's
    trailing punctuation; phone numbers keep their parentheses and dashes.
    """
    text = " ".join((raw or "").split())
    while True:
        before = text
        text = text.rstrip(".,;:!?").strip()
        if len(text) > 1 and text[-1] == _QUOTE_PAIRS.get(text[0]):
            text = text[1:-1].strip()
        if text == before:
            return text


def resolve_target(raw: str, requested: str, region: str) -> tuple[str, str]:
    """Turn a raw selection into ``(kind, target)`` by the same rules as the CLI."""
    text = clean_selection(raw)
    if not text:
        raise ValueError("Nothing to scan: the selection was empty.")

    kind: str
    if requested == "auto":
        kind, target = detect_target_kind(text, region=region)
    elif requested in KINDS:
        kind, target = requested, text
        if kind == "username":
            target = target.removeprefix("@")
    else:
        raise ValueError(f"Unknown kind '{requested}'. Use auto, username, email or phone.")

    if kind == "phone":
        normalized = normalize_phone(target, region=region)
        if not normalized:
            raise ValueError(f"'{target}' is not a valid phone number for region {region}.")
        return kind, normalized
    if kind == "email":
        if not is_valid_email(target):
            raise ValueError(f"'{target}' is not a valid email address.")
        return kind, target
    if not target:
        raise ValueError("Nothing to scan: the selection was empty.")
    if len(target) > _MAX_USERNAME_LENGTH or len(target.split()) > _MAX_USERNAME_WORDS:
        raise ValueError(
            "The selection doesn't look like a username, email or phone number. "
            "Highlight just the handle and try again."
        )
    return kind, target


def configure_route(route: str) -> str:
    """Send every module through ``route`` and return its display label.

    Raises instead of falling back: a scan that was meant to be hidden must
    never go out from the user's own address.
    """
    if route == "direct":
        set_proxy_manager()
        return route_label(tor=False, proxy_count=0)[0]
    if route == "tor":
        tor = urlsplit(TOR_DEFAULT_PROXY)
        try:
            socket.create_connection((tor.hostname or "", tor.port or 0), timeout=3).close()
        except OSError as exc:
            raise ValueError(
                f"Tor isn't running on {tor.hostname}:{tor.port}, so nothing was scanned. "
                "Start Tor, or change the route in the extension's settings."
            ) from exc
        proxies = [TOR_DEFAULT_PROXY]
    elif route == "saved":
        proxies = load_saved_proxies()
        if not proxies:
            raise ValueError(
                "Your saved proxy pool is empty, so nothing was scanned. "
                "Add proxies with: doxxx proxy add <proxy_or_file>"
            )
    else:
        raise ValueError(f"Unknown route '{route}'. Use {', '.join(ROUTES)}.")
    set_proxy_manager(proxies=proxies)
    return route_label(tor=route == "tor", proxy_count=len(proxies))[0]


def _count_modules(category_path: Path) -> int:
    return sum(1 for file in category_path.glob("*.py") if file.name != "__init__.py")


def _categories(kind: str, no_nsfw: bool) -> dict[str, Any]:
    if kind == "phone":
        return dict(sorted(load_phone_categories(no_nsfw).items()))
    return dict(sorted(load_categories(is_email=kind == "email", no_nsfw=no_nsfw).items()))


def _run_category(kind: str, path: Any, target: str, config: ScanConfig) -> list[Result]:
    if kind == "phone":
        return run_phone_category_batch(path, target, config)
    if kind == "email":
        return run_email_category_batch(path, target, config)
    return run_user_category(path, target, config)


def _run_module(kind: str, modules: list[Any], target: str, config: ScanConfig) -> list[Result]:
    if kind == "phone":
        return run_phone_module_batch(modules, target, config)
    if kind == "email":
        return run_email_module_batch(modules, target, config)
    return run_user_module(modules, target, config)


def _find_modules(kind: str, name: str, no_nsfw: bool) -> list[Any]:
    if kind == "phone":
        return find_phone_module(name, no_nsfw=no_nsfw)
    return find_module(name, is_email=kind == "email", no_nsfw=no_nsfw)


def result_payload(result: Result) -> dict[str, Any]:
    """A Result as the plain JSON object the results page renders."""
    data = result.to_dict()
    data["status"] = str(result.status)
    return data


def _size(payload: dict[str, Any]) -> int:
    return len(json.dumps(payload, ensure_ascii=False).encode("utf-8", "replace"))


def _fit_payload(payload: dict[str, Any], limit: int) -> dict[str, Any]:
    """Shrink an oversized message by dropping the least important fields."""
    if _size(payload) <= limit:
        return payload

    payload["truncated"] = True
    details = payload.get("error_details")
    if isinstance(details, list):
        payload["error_details"] = details = [
            {**error, "reason": str(error.get("reason") or "")[:_MAX_REASON_LENGTH]}
            for error in details
        ]
        while details and _size(payload) > limit:
            del details[len(details) // 2:]

    hits = payload.get("hits")
    if not isinstance(hits, list):
        return payload

    for field in ("media", "extra", "reason"):
        for hit in hits:
            hit.pop(field, None)
        if _size(payload) <= limit:
            return payload

    # Last resort: keep only identity fields for as many hits as fit.
    slim = [
        {k: h.get(k) for k in ("site_name", "category", "url", "status") if h.get(k)}
        for h in hits
    ]
    payload["hits"] = []
    for hit in slim:
        candidate = payload["hits"] + [hit]
        probe = dict(payload, hits=candidate)
        if _size(probe) > limit:
            break
        payload["hits"] = candidate
    return payload


def _opt_bool(options: dict[str, Any], key: str, default: bool = False) -> bool:
    value = options.get(key)
    return default if value is None else bool(value)


def scan(request: dict[str, Any], emit: Callable[[dict[str, Any]], None]) -> None:
    """Run one scan request, emitting started/progress/done messages."""
    request_id = request.get("id")
    started_at = time.time()

    def send(payload: dict[str, Any]) -> None:
        payload.setdefault("id", request_id)
        emit(_fit_payload(payload, _MESSAGE_LIMIT))

    options = request.get("options") or {}
    kind, target = resolve_target(
        str(request.get("target") or ""),
        str(request.get("kind") or "auto").lower(),
        normalize_region(options.get("region") or None),
    )
    route = str(options.get("route") or "direct").lower()
    allow_loud = _opt_bool(options, "allow_loud")
    no_nsfw = _opt_bool(options, "no_nsfw")
    timeout = options.get("timeout")
    timeout = limits.check_timeout(timeout) if timeout not in (None, "") else None
    concurrency = options.get("concurrency")
    concurrency = (
        limits.check_concurrency(concurrency) if concurrency not in (None, "") else None
    )

    active_route = configure_route(route)
    config = ScanConfig(allow_loud=allow_loud, no_nsfw=no_nsfw, timeout=timeout)
    set_global_timeout(timeout)
    set_user_concurrency(concurrency or 60)
    set_email_concurrency(concurrency or 25)

    scope = str(options.get("scope") or "").strip()
    module_name = str(options.get("module") or "").strip().replace(".", "_")

    if module_name:
        modules = _find_modules(kind, module_name, no_nsfw)
        if not modules:
            raise ValueError(f"Unknown {kind} module '{module_name}'.")
        plan: list[tuple[str, Any]] = [(f"module: {module_name}", modules)]
    else:
        categories = _categories(kind, no_nsfw)
        if scope:
            match = next((name for name in categories if name.lower() == scope.lower()), None)
            if not match:
                raise ValueError(
                    f"Unknown {kind} category '{scope}'. Options: {', '.join(categories)}"
                )
            categories = {match: categories[match]}
        plan = [(name, path) for name, path in categories.items()]

    total_modules = 0
    for _, item in plan:
        total_modules += len(item) if isinstance(item, list) else _count_modules(item)

    send(
        {
            "type": "started",
            "kind": kind,
            "target": target,
            "route": route,
            "route_label": active_route,
            "categories": [name for name, _ in plan],
            "total_categories": len(plan),
            "total_modules": total_modules,
        }
    )

    hits: list[dict[str, Any]] = []
    errors: list[dict[str, Any]] = []
    scanned_modules = 0
    skipped_modules = 0  # loud modules, or ones missing an optional dependency
    all_results: list[Result] = []

    for index, (name, item) in enumerate(plan, start=1):
        category_hits: list[dict[str, Any]] = []
        category_errors: list[dict[str, Any]] = []
        try:
            with contextlib.redirect_stdout(sys.stderr):
                results = (
                    _run_module(kind, item, target, config)
                    if isinstance(item, list)
                    else _run_category(kind, item, target, config)
                )
            for result in results:
                if result.status == Status.TAKEN:
                    category_hits.append(result_payload(result))
                elif result.status == Status.ERROR:
                    category_errors.append(result_payload(result))
            all_results.extend(results)
            skipped = sum(result.status == Status.SKIPPED for result in results)
            skipped_modules += skipped
            scanned_modules += len(results) - skipped
        except Exception as exc:  # keep the sweep alive, report the category
            category_errors.append(
                {"site_name": name, "category": name, "status": "Error", "reason": str(exc)}
            )
        finally:
            set_global_timeout(timeout)

        hits.extend(category_hits)
        errors.extend(category_errors)
        send(
            {
                "type": "progress",
                "category": name,
                "index": index,
                "total_categories": len(plan),
                "scanned_modules": scanned_modules,
                "skipped_modules": skipped_modules,
                "total_modules": total_modules,
                "hits": category_hits,
                "hit_count": len(hits),
                "error_count": len(errors),
                "elapsed": round(time.time() - started_at, 1),
            }
        )

    names: list[dict[str, str]] = []
    if kind == "phone":
        names = possible_names(
            all_results, include_listings=_opt_bool(options, "phone_names")
        )
        send({"type": "names", "names": names})

    send(
        {
            "type": "done",
            "summary": {
                "hit_count": len(hits),
                "error_count": len(errors),
                "scanned_modules": scanned_modules,
                "skipped_modules": skipped_modules,
                "elapsed": round(time.time() - started_at, 1),
            },
            "possible_names": names,
            "errored_sites": sorted({e.get("site_name") or "unknown" for e in errors}),
            "error_details": errors[:_MAX_ERROR_DETAILS],
        }
    )
