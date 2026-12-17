# chlorine: a standalone proxy pool with a doxxx plugin — design

status: draft for owner approval (2026-12-17)
scope: a new repository (`chlorine`) plus a change to doxxx. This document lives in doxxx for now
and moves to the chlorine repo once that repo exists.

## 1. Intent

doxxx has a proxy pool that only doxxx can use: `doxxx/core/proxy.py` (about 1,000 lines) holds the
pool, rotation, health tracking and testing inside the Python package. The owner wants that pool to
be a program of its own: one binary that organises a pool of proxies and hands the pool to any tool
as a local proxy. doxxx becomes a plug-and-play client of it and makes the binary easy to acquire.
The program has a CLI for setup and a TUI for monitoring the pool.

Why: the pool logic is useful beyond doxxx (nuclei, curl, scrapers, browsers), a single binary fits
the legit{biz} research tool family (`keyhound`), and a later reseller layer could sit on top of it.
The reseller layer is out of scope here.

Decisions the owner made:

- Single binary, not a Python library or package.
- Published binaries, not source-only.
- The name is `chlorine` (it keeps the pool clean). The crate name `chlorine` is taken on crates.io,
  so the crate is published under a different name (section 5).
- Proxies can be chained into named routes, and a hop in a chain can be a whole pool, not only a
  fixed proxy (section 5.4.1).
- Tor is built into the binary (the arti Rust client), so `tor` is a hop that works with nothing
  else installed (section 5.4.2). A system tor still works as a plain hop.

## 2. Goals, non-goals, anti-goals

### Goals

- One binary, `chlorine`, that owns a pool of upstream proxies.
- A local proxy endpoint that speaks SOCKS5 and HTTP proxy on one port, so any tool that accepts a
  proxy can use it with one setting.
- Pool management moved out of doxxx: proxy formats, rotation strategies, latency scoring,
  quarantine, per-site cooldowns, connection testing, the public list feeds, the saved pool.
- Chained routes: a named, ordered list of hops where each hop is a fixed proxy, a pool or Tor, so
  the destination site never sees an earlier hop's address.
- Tor built into the binary, usable as a hop in any route.
- Remote DNS on every route: hostnames resolve at the exit hop, never locally.
- Per-route listener ports, for tools that take only host:port and no proxy credentials.
- Sticky sessions that work for any client, through the proxy username.
- A CLI for adding, testing and removing proxies and for controlling the running pool.
- A TUI for monitoring the pool, sessions and live events.
- doxxx uses chlorine automatically when pool features are requested, and can install it in one
  command.
- Published binaries for macOS and Linux.

### Non-goals (first release)

- Selling proxies, billing, quotas or a customer portal.
- Provider-specific APIs (balance, quota, IP allowlists). A provider endpoint that returns proxy
  lines is just a URL source.
- Reading or modifying traffic. chlorine tunnels bytes; it does not terminate TLS.
- Automatic proxy configuration, Windows support, a GUI.
- Geo or ASN exit targeting (choosing an exit by country or network). Planned as a fast-follow once
  the opt-in exit-IP lookup is in place; the route syntax `pool:res@us` is reserved for it now so it
  can be added without a breaking change.
- Intercepting, decrypting or tampering with traffic (TLS MITM, request rewriting, credential
  capture). chlorine stays a transport; that is a different tool.
- Configuring other tools to use chlorine. chlorine prints the settings; the user applies them.

### Anti-goals (a failure even if the code works)

- Sending traffic directly from the user's real address when the pool fails. chlorine fails closed
  by default, as doxxx does today.
- Writing proxy credentials to a log, an error message or the TUI unmasked.
- Listening on a non-loopback address without a password.
- Network calls other than the ones the user asked for (fetching a list, testing a proxy, carrying
  their traffic). No telemetry.
- Breaking doxxx's single `--proxy` and `--tor` behaviour for users who do not have chlorine.
- Two pool implementations kept alive in parallel (one in chlorine, one left in doxxx).

## 3. What exists today (doxxx)

All of this is in `doxxx/core/proxy.py` unless noted.

- `normalize_proxy` / `parse_proxy_lines`: accepts full URLs (`http`, `https`, `socks4`, `socks4a`,
  `socks5`, `socks5h`, with or without `user:pass@`), `host:port` and `host:port:user:pass`. A bare
  entry defaults to `http://`.
- `mask_proxy` / `sanitize_proxy_text`: credentials are masked wherever a proxy is printed.
- `ProxyManager` (strategies `smart`, `round-robin`, `random`):
  - `acquire(site, exclude)` picks in three tiers: healthy for this site; then not quarantined but
    cooled for this site (soonest-expiring first); then, if everything is quarantined, the
    soonest-recovering proxy, or `None` when direct fallback is allowed.
  - `smart` prefers the faster half of measured proxies and still rotates, probing a slower one every
    fifth pick.
  - `record_success` keeps a latency moving average (70% old, 30% new).
  - `record_failure` counts toward quarantine (threshold 3 failures, 60 s) and a per-site cooldown
    (30 s).
- Sticky binding per module attempt with `bind_proxy` and a `contextvars` value, so a multi-step
  module stays on one IP.
- `run_with_proxy_retry`: retries a module attempt on a different proxy after a retryable error.
  `classify_retryable_error` tells a block (403, 429, "captcha", ...) from a transport error
  (timeout, connection reset, ...). This code reads HTTP results, so it needs doxxx's view.
- `validate_proxies*`: probes each proxy against `https://www.gstatic.com/generate_204` and measures
  latency.
- `fetch_public_proxies`: nine public list feeds (ProxyScrape, TheSpeedX, monosans; http, socks5,
  socks4).
- The saved pool: `~/.config/doxxx/proxies.txt`, mode 0600.
- CLI flags (`doxxx/cli/args.py`): `--proxy` (repeatable), `-P/--proxy-file`, `--use-proxies`,
  `--tor`, `--validate-proxies`, `--proxy-retries`, `--proxy-strategy`, `--proxy-fallback`.
- `doxxx proxy` subcommands (`doxxx/cli/proxy_cli.py`): `add`, `fetch`, `list`, `test`, `remove`,
  `clear`.
- `--tor` routes through `socks5h://127.0.0.1:9050`.
- The compact banner shows the route (`tor`, `proxy ×N`, `direct`).
- Eleven files import from the proxy module: `doxxx/__main__.py`, `doxxx/cli/proxy_cli.py`,
  `doxxx/cli/tips.py`, `doxxx/core/email_orchestrator.py`, `doxxx/core/helpers.py`,
  `doxxx/core/orchestrator.py`, `doxxx/core/result.py`, `doxxx/core/version.py`,
  `doxxx/email_scan/social/tumblr.py`, `doxxx/user_scan/creator/threadless_shop.py`,
  `doxxx/user_scan/creator/threadless.py`.
- HTTP clients: `httpx` (with `socksio`) and `curl_cffi` for browser TLS impersonation
  (`doxxx/core/impersonate.py`, `proxies=` argument). Both accept a proxy URL.

Consequence for the design: chlorine tunnels encrypted traffic and cannot see a 403 or 429 inside
it. It can observe whether an upstream proxy connected. Recognising that a site blocked a request
stays in doxxx, and doxxx tells chlorine about it.

## 4. Approaches considered

### 4.1 What to build

- **Standalone Rust binary exposing a local proxy (chosen).** Any tool can use it. The pool logic is
  rewritten in Rust. It becomes the base for a later reseller layer. TLS impersonation stays in each
  client tool, because it belongs to the client's handshake.
- **Python library inside doxxx (rejected).** Fast to build, since the code already exists, but only
  Python programs could use it and there would be nothing to offer other tools.
- **Python package that runs as its own gateway (rejected).** Keeps the quick build and a one-command
  pip install, but loses the low memory use and the single-binary story. The owner chose the binary.

### 4.2 How doxxx talks to chlorine

- **Local proxy plus a control socket (chosen).** Every tool gets the proxy port. Tools that can
  recognise blocks (doxxx) also send a short report over a local socket, which lets chlorine apply
  per-site cooldowns as it does today. Tools that do not report still work, with health based on
  connection failures.
- **Local proxy only (rejected).** Simpler, but per-site cooldowns could not work: chlorine cannot
  see which site blocked a request.

### 4.3 How doxxx acquires chlorine

- **One install command with checksum verification (chosen).** `doxxx proxy install` downloads the
  release binary for the user's platform, checks its SHA-256 against the published checksums file,
  and installs it. When chlorine is missing, doxxx prints that one command.
- **Download silently during a scan (rejected).** A scan that fetches and installs a binary without
  being asked is a surprise, and it breaks on air-gapped machines.
- **Print a hint only (rejected).** This is what a source-only policy forces, and the owner chose
  published binaries so the install can be done for the user.

### 4.4 What happens to the pool code in doxxx

- **Remove it and keep a thin client (chosen).** doxxx keeps block detection, the retry loop and
  single-proxy passthrough; everything else calls chlorine. This is what the owner asked for
  ("take it out of doxxx").
- **Keep the built-in pool as a fallback (rejected).** Two implementations of the same pool would
  drift apart, and it keeps the code the owner wants removed.

## 5. chlorine: the binary

- Language Rust, MIT licence, same toolchain baseline as keyhound.
- Repository `legitbizXYZ/chlorine`. Binary name `chlorine`. Crate published as `chlorine-proxy`
  (the name `chlorine` is taken on crates.io by an unrelated crate). `cargo install chlorine-proxy`
  installs a binary called `chlorine`. AUR packages `chlorine` and `chlorine-bin`; a `chlorine`
  formula in the owner's Homebrew tap.

### 5.1 Commands

| Command | Does |
|---|---|
| `chlorine` (no arguments) | Opens the TUI |
| `chlorine serve` | Runs the pool and the proxy in the foreground |
| `chlorine stop` | Stops the running chlorine |
| `chlorine add <proxy \| file \| url>` | Adds proxies to the saved pool |
| `chlorine fetch [feed...]` | Pulls the public list feeds |
| `chlorine import <file>` | Adds proxies from a file (used for the doxxx migration) |
| `chlorine list` | Lists the pool with credentials masked |
| `chlorine test` | Tests every proxy for reachability and latency |
| `chlorine remove <n \| text>` | Removes proxies from the pool |
| `chlorine clear` | Empties the pool |
| `chlorine strategy <smart \| round-robin \| random>` | Sets the selection strategy |
| `chlorine route <add \| list \| remove>` | Manages named routes (chains of hops) |
| `chlorine sessions` | Lists active sessions and their exits |
| `chlorine env` | Prints the `ALL_PROXY`, `HTTP_PROXY`, `HTTPS_PROXY` settings |
| `chlorine doctor` | Checks the listener, the control socket and pool health |
| `chlorine completion <shell>` | Shell completion |

### 5.2 Local proxy endpoint

- Listens on `127.0.0.1:1080` by default. Loopback only by default. Binding to another address
  requires a password; without one, chlorine refuses to start.
- SOCKS5 and HTTP proxy on the same port. chlorine tells them apart from the first bytes of a
  connection. HTTP support covers plain forwarding requests and `CONNECT` tunnels.
- Fail closed: when no upstream proxy is usable for a request, the connection is refused. A config
  option allows direct fallback, off by default.
- Proxies given on the command line for one run (`chlorine serve --proxy ...`) form a pool for that
  run only. They are not written into the saved pool.

### 5.3 Upstream proxies

- Schemes: `http`, `https`, `socks4`, `socks4a`, `socks5`, `socks5h`. Entries are parsed with the
  same rules as doxxx's `normalize_proxy`, including `host:port` and `host:port:user:pass`.
- chlorine adds the upstream credentials itself, so clients never see them.
- For HTTP (non-`CONNECT`) requests, chlorine forwards the request through the upstream proxy and
  adds the upstream's `Proxy-Authorization`.

### 5.4 Pool behaviour

Port the behaviour in section 3:

- Strategies `smart`, `round-robin`, `random`, with the same selection tiers.
- Per-proxy state: successes, failures, consecutive failures, quarantine (3 failures, 60 s), latency
  (moving average), per-site cooldown (30 s). Thresholds and durations are configurable.
- **Selection inputs:** the destination host (from the `CONNECT` request or SOCKS5 request) selects
  the per-site cooldown, and the session name selects a sticky exit.
- **Health signals, in order of what chlorine can see:**
  1. Upstream connect failure or timeout: counts as a failure.
  2. Upstream connected and bytes flowed: counts as a success, with the connect time as latency.
  3. A block report from a client (section 5.6): starts the per-site cooldown for that proxy and
     counts as a block. A block does not count toward the failure quarantine, as in doxxx today. A
     proxy with zero successes that is blocked on five or more different sites is quarantined, as in
     doxxx today.
  4. Active probes: when a proxy is added, on `chlorine test`, and periodically in the background.
     The probe target is configurable; doxxx's scan uses `https://www.gstatic.com/generate_204`.

A connection that a client later reports as blocked must not count as a success for that proxy,
because the zero-success rule above depends on it. How chlorine holds or cancels that success is
left to the builder (section 10).

### 5.4.1 Routes and chaining

- A **route** is a named, ordered list of **hops**. Each hop is a fixed proxy (a saved or a run
  proxy), a **pool** (every proxy with a tag, `pool:res`, or the whole pool, `pool`), or **tor**.
- chlorine builds the chain hop by hop: it connects to hop 1, tunnels to hop 2 through it, and so
  on, so the destination site sees only the last hop's exit and never an earlier hop's address. For
  example, `tor → pool:res` never shows the site a Tor exit.
- Named routes ship in config: `plain = pool` (the default; today's single-pool behaviour),
  `stealth = tor → pool:res`, `vps = my-vps → pool:dc`.
- A client picks a route through the proxy username alongside the session name, for example
  `route.stealth-s-scan42`. With no route, the default `plain` route is used. A route can also own
  its own listener port (section 5.4.3) for tools that take only host:port.
- **Sticky sessions pin every rotating hop** in the route, so a multi-step module keeps the same
  full path. `rotate` rebuilds the route, moving each rotating hop (and each Tor hop) to a new
  choice and honouring `exclude` for the exit.
- **Health along a chain:** each hop is tried in turn, so a failure is attributed to the hop that
  failed and counts against that proxy only. A fixed hop that is down marks the whole route down in
  the TUI. A block report (section 5.6) applies to the **last** hop, the one the site sees.
- **Fail closed holds per hop:** if any hop cannot be filled from its pool, the connection is
  refused. Direct fallback, when enabled, applies only to a single-pool route like `plain`, never to
  a chain.
- Commands: `chlorine route add <name> <hop...>`, `chlorine route list`, `chlorine route remove
  <name>`. Routes are also editable in the TUI.

### 5.4.2 Tor

- chlorine embeds a Tor client (arti, the Rust implementation), so `tor` works as a hop with nothing
  else installed.
- Each sticky session that uses a Tor hop gets its own circuit; `rotate` builds a fresh circuit
  immediately, with no control-port rate limit.
- A system Tor still works as an ordinary `socks5h://127.0.0.1:9050` fixed hop, so users who prefer
  the C implementation lose nothing.
- Tor is a hop type only. chlorine does not run a relay or an onion service.

### 5.4.3 Red-team conveniences

- **Remote DNS, always.** Destination hostnames resolve at the exit hop, never locally, for every
  route including Tor (as doxxx's `socks5h` does today). chlorine refuses to leak DNS to the local
  resolver.
- **Per-route listener ports.** A route can be bound to its own loopback port
  (`chlorine route add fast pool:dc --port 1081`), so tools that take only host:port and no proxy
  credentials (Burp, some scanners) can select a route. The default port (1080) serves the
  username-selected routes. Non-loopback still requires a password, per section 5.2.
- **Burn-on-block exits.** A route or pool can be marked one-shot (`--burn`): an exit is used for a
  single connection, or dropped from reuse the moment it is reported blocked, instead of being
  cooled and retried. For spraying against per-IP rate limits.

### 5.5 Sticky sessions

- A client asks for a sticky session by putting a session name in the proxy username, for example
  `s-scan42`. Password may be empty. The same convention works for SOCKS5 username/password
  authentication and for HTTP `Proxy-Authorization`.
- A session keeps one exit. If that exit is quarantined, cooled for the site being requested, or
  removed, the session moves to a new exit and keeps it from then on.
- A session with no requests for 10 minutes (configurable) is forgotten.
- A client that sends no username gets a fresh pick for each connection.
- When the listener has a password, clients send it as the proxy password. The username stays free
  for the session name.

### 5.6 Control socket

- A Unix domain socket at `~/.config/chlorine/control.sock`, mode 0600, one JSON request per
  connection, one JSON reply. Local only.
- Every reply carries the chlorine version and a protocol version. A client that needs a newer
  protocol stops and says so, instead of guessing.
- Operations:
  - `status`: chlorine and protocol version, listener address and listener password, strategy,
    counts per state, bytes.
  - `list`: proxies with masked credentials and their state.
  - `report`: `{session, site, outcome}` where `outcome` is `block`, `fail` or `ok`. Optional
    latency in ms.
  - `rotate`: `{session, exclude}` moves a session to a new exit now, avoiding the exits in
    `exclude` when others are available.
  - `begin_run` / `end_run`: a client starts a run with its own proxies and settings (strategy,
    fallback, retry count) and gets a run id. The run's proxies and settings apply only to sessions
    created with that run id, and are discarded at `end_run`.
  - `add`, `remove`, `strategy`: same as the commands of the same name.
- A client can only report for a session or exit it is using; a report for an unknown session or
  exit is ignored.

### 5.6.1 One chlorine per user

- There is one chlorine per user, started on demand, that keeps running until the user stops it
  (`chlorine stop`) or the machine restarts. doxxx and the TUI are clients of it. doxxx never stops
  chlorine, because another doxxx scan or the TUI may be using it.
- Two doxxx scans at the same time, each with its own run, do not see each other's proxies or
  settings.
- A run that ends without `end_run` (doxxx crashed) is discarded when its last session expires.

### 5.7 Storage and privacy

- State lives in `~/.config/chlorine/`. Files that contain credentials are mode 0600.
- Credentials are masked in every command's output, in the TUI and in errors.
- chlorine does not write destination hostnames or traffic to disk. Hostnames and byte counts exist
  in memory for the TUI and the per-site cooldowns, and are gone when chlorine stops.

### 5.8 TUI

Opened by `chlorine` with no arguments. It shows the pool, the sessions and a live event feed.

```
 chlorine v0.1.0                              legitbiz[research]
 pool  412 loaded · 187 ok · 203 cooling · 22 down       strategy smart
 exit  127.0.0.1:1080 (socks5 + http)     sessions 14       out 3.1 GB
---------------------------------------------------------------------------
  PROXY (MASKED)         TAG     MS    OK   FAIL  STATE
▌203.0.113.7:8080      res     412   918     1   ok
 198.51.100.4:3128     dc       88  1204     3   ok     github.com cooled 12s
 192.0.2.44:1080                —     0     4   down   retry in 48s
---------------------------------------------------------------------------
 / filter   g group by state   s strategy   t test all   r reports   q quit
```

- The list shows each proxy's address with credentials masked, not the exit IP. chlorine does not
  call an IP lookup service for every proxy on its own.
- The tag (`res`, `dc`, `mob`, or anything the user chooses) is set by the user when adding a proxy
  (`chlorine add --tag res ...`). chlorine ships no database of proxy types.
- After `chlorine test`, each proxy also shows the exit IP reported by an IP echo service. The echo
  URL is configurable and this lookup can be turned off.
- The list can be filtered by text and sorted by address, tag, latency, successes, failures or state.
- The reports view lists recent client reports (time, session, site, outcome).
- The routes view shows each route's hops live, with latency per hop and the sessions on it:
  ```
  stealth  tor ─340ms─▶ res 203.0.113.7:8080 ─412ms─▶ exit     ok    14 sessions
  vps      my-vps ─88ms─▶ dc (rotating) ─—─▶ exit               down  hop 1 unreachable
  ```
- Look follows the keyhound TUI conventions: a header with the version and the
  `legitbiz[research]` tag, severity colours from one place, a one-line key guide at the bottom.
- Values shown for exits in this document are example addresses.

## 6. doxxx changes

### 6.1 What is removed and what stays

- Removed from doxxx: `ProxyManager`, the pool state and selection code, the validators, the public
  feeds, the saved-pool file handling, and pool persistence.
- Kept in doxxx:
  - Block and transport-error classification (`classify_retryable_error` and the keyword lists).
  - The retry loop (`run_with_proxy_retry`), including its fail-closed behaviour.
  - Direct passthrough for exactly one `--proxy` URL and for `--tor`.

### 6.2 New thin client

A small module in `doxxx/core/` replaces most of `proxy.py`:

- **Finding chlorine:** if the control socket answers, use it. Else, if the `chlorine` binary is on
  `PATH`, start `chlorine serve` in the background and wait for the socket. Else, chlorine is
  unavailable.
- **When chlorine is unavailable:** `--tor` and a single `--proxy` still work as today. Any pool
  feature (section 6.3) stops the scan before any request, with one line naming
  `doxxx proxy install`. This keeps the fail-closed rule.
- **Runs:** at scan start, doxxx calls `begin_run` with the proxies and settings for this scan and
  calls `end_run` when the scan ends. doxxx never stops chlorine.
- **Sessions:** each module attempt gets a session (`d-<scan id>-<module>`), so multi-step modules
  stay on one IP. A retry calls `rotate` with the exits already tried in `exclude`, so the retry
  uses a different exit when another one is available.
- **Reports:** when a module attempt ends in a retryable block, doxxx sends `report` with the
  session, the site's hostname and `block` before it retries. A transport error is reported as `fail`.
  The hostname comes from the request the module made.
- **Single-proxy mode keeps today's behaviour exactly.** With `--tor` alone or exactly one
  `--proxy`, no chlorine is used and doxxx keeps the current rules: one retry on the same proxy,
  direct connection on retry when `--proxy-fallback` is set, and `--proxy-retries` still honoured.
  Today's code is the specification for this mode (section 3 and `run_with_proxy_retry`).
- **Proxies passed on the command line** (`--proxy`, `--proxy-file`) go to chlorine for this run
  only, through the control socket. They are not saved to the pool, which matches today's behaviour.

### 6.3 Flags

All current flag names stay.

| Flag | With chlorine available |
|---|---|
| `--proxy URL` (one) | Passthrough, as today. No chlorine needed |
| `--proxy URL` (two or more), `-P/--proxy-file` | Loads them into a pool for this run |
| `--use-proxies` | Uses the saved chlorine pool |
| `--tor` | Passthrough to `socks5h://127.0.0.1:9050`, as today. With other proxies it joins the pool, as today |
| `--validate-proxies` | Asks chlorine to test the pool and waits before the first request |
| `--proxy-retries N` | Unchanged in meaning |
| `--proxy-strategy X` | Sends `strategy` to chlorine for this run |
| `--proxy-route NAME` (new) | Uses a named chlorine route (e.g. `stealth`); default `plain` |
| `--proxy-fallback` | Starts or configures chlorine with direct fallback for this run |

### 6.4 `doxxx proxy`

- `add`, `fetch`, `list`, `test`, `remove`, `clear` become thin wrappers that call the same chlorine
  command and show its output.
- No documented option disappears. chlorine's commands cover every option these subcommands have
  today: `add --test`; `fetch --protocol --limit --sample --timeout --replace --no-save`; and
  `test --proxy-file --timeout --prune`. `fetch` tests proxies before saving them, as it does today.
- If a future doxxx release adds an option that the installed chlorine does not support, doxxx says
  so instead of ignoring it.
- New: `doxxx proxy install` downloads the release for the user's OS and architecture from GitHub
  Releases, checks SHA-256 against the published checksums file, installs it under the user's local
  bin directory, and adds that directory to `PATH` if needed. On Arch and macOS it also prints the
  AUR or Homebrew command.
- Migration: when the saved doxxx pool (`~/.config/doxxx/proxies.txt`) exists and the chlorine pool
  is empty, `doxxx proxy` imports it with `chlorine import` once. The doxxx file is left in place.

### 6.5 Banner, docs, tests

- The compact banner's route shows `proxy ×N` with N from chlorine `status`, or `chlorine` when the
  count is not known yet. Banner rules in `doxxx/AGENTS.md` apply unchanged.
- Update `README.md`, `docs/FLAGS.md`, `docs/USAGE.md`.
- Tests cover the thin client against a fake control socket: finding and starting chlorine, the
  fail-closed stop, session naming, report contents, migration. Scan modules get no new unit tests,
  per `doxxx/AGENTS.md`.
- Local gates before a PR: `ruff check .`, `mypy doxxx`, `pytest`.

## 7. Distribution

- GitHub Releases for chlorine: macOS (Apple silicon, Intel) and Linux (x86_64, arm64), each as a
  compressed binary plus a SHA-256 checksums file.
- AUR (`chlorine` from source, `chlorine-bin`), and a formula in the owner's Homebrew tap.
- The README carries an authorised-use notice in the keyhound style. The wording is the owner's.
- doxxx declares the lowest chlorine version it works with. `doxxx proxy install` installs the
  latest release and checks that version before finishing.
- Release order: chlorine's binaries are published first. The doxxx release that removes its pool
  ships after them, so no doxxx user is left without a way to get chlorine.

## 8. Constraints

- Fail closed by default, in chlorine and in doxxx.
- Loopback-only listener by default; non-loopback requires a password.
- No telemetry. Credentials masked everywhere.
- doxxx changes follow `doxxx/AGENTS.md`: colours only from `doxxx/cli/theme.py`, banners kept, no
  `raise` in modules, the three local gates.
- Research copy follows the `legitbiz[research]` voice: lowercase, plain, no marketing language.
- doxxx's current behaviour without chlorine must not change for `--tor` and a single `--proxy`.

## 9. Calls made without asking (correct any of these)

- Session names use the proxy username, so every client gets sticky sessions without calling the
  control socket.
- The first release takes proxies from a file, a URL or the public feeds doxxx already uses.
- Proxies passed on the command line are not saved to the pool.
- The doxxx saved pool is imported once and then left alone.
- Without chlorine, doxxx keeps only single-proxy and Tor passthrough.
- `doxxx proxy install` is the one command; doxxx never installs chlorine on its own.
- Unix domain socket for control, since Windows is out of the first release.
- Windows binaries are out of the first release.
- One chlorine runs in the background per user and doxxx starts it when needed. It keeps running
  after a doxxx scan ends.
- The TUI shows proxy addresses and user-set tags, not looked-up exit IPs or proxy types.
- The tag `res` for residential and `dc` for datacenter is the user's shorthand, not something
  chlorine detects.
- chlorine does not log destination hostnames to disk.
- Routes chain hops, and a hop may be a pool or Tor; the default route is the whole pool, matching
  today's behaviour.
- Tor is embedded (arti), not a dependency on a system tor; a system tor still works as a plain hop.
- DNS always resolves at the exit hop; local DNS resolution is refused on every route.
- A route may own a listener port; the default port serves username-selected routes.
- Burn-on-block is opt-in per route or pool.
- Geo/ASN exit targeting is deferred to a fast-follow; the `@region` route syntax is reserved now.

## 10. Left to the builder

- Rust crates and crate versions; the TOML config file layout.
- Probe scheduling and concurrency; when a newly added proxy becomes eligible.
- Wire details of the control socket beyond the operations listed in section 5.6, including error
  replies and versioning.
- How doxxx obtains the site hostname for a report, and how it associates a module attempt with its
  session under concurrency.
- How chlorine keeps a connection-level success from counting when a block report for the same
  session and site follows it.
- How runs are keyed and reference-counted inside chlorine.
- The behaviour of `--validate-proxies` with a single proxy, which must match today's.
- TUI layout and key bindings beyond the sketch, and the behaviour on small terminals.
- CI and release workflow; how `doxxx proxy install` picks the asset for a platform.
- Migration of doxxx's tests that currently exercise `ProxyManager`.
- How a chain is built and torn down hop by hop, and how a mid-chain failure is surfaced to the
  client and attributed to the right hop.
- The arti version and circuit lifecycle, and how sticky sessions map to Tor circuits.
- The route config file format, and how per-route listener ports are allocated and freed.
- How a burn-on-block exit is removed from reuse without disturbing other sessions on the same pool.

## 11. Open questions for the owner

- Wording of the authorised-use notice in the chlorine README.
