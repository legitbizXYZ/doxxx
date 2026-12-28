<div align="center">

# doxxx

### *the internet has a better memory than your ex — and worse boundaries.*

**the most comprehensive local-first OSINT search tool in a single CLI.**
*replaces the sherlock + holehe + phoneinfoga + breach-checker duct tape — 3,034 modules, recursive pivoting, fail-closed proxies/Tor, native MCP, and zero rent.*

[![tests](https://github.com/legitbizXYZ/doxxx/actions/workflows/tests-push.yml/badge.svg)](https://github.com/legitbizXYZ/doxxx/actions/workflows/tests-push.yml)
[![pypi](https://img.shields.io/pypi/v/doxxx?style=flat-square&color=10b981&labelColor=050505)](https://pypi.org/project/doxxx/)
[![aur](https://img.shields.io/aur/version/doxxx?style=flat-square&color=10b981&labelColor=050505)](https://aur.archlinux.org/packages/doxxx)
[![vectors](https://img.shields.io/badge/vectors-3%2C034%20modules-34d399?style=flat-square&labelColor=050505)](#01--why-doxxx)
[![zero-key](https://img.shields.io/badge/zero--key%20free-3%2C030%20%2F%203%2C034-38bdf8?style=flat-square&labelColor=050505)](#04--api-keys--free-first-paid-optional)
![python](https://img.shields.io/badge/python-3.10%2B-71717a?style=flat-square&labelColor=050505&logo=python&logoColor=10b981)
![license](https://img.shields.io/badge/license-MIT-71717a?style=flat-square&labelColor=050505)
[![legit{biz} —research](https://img.shields.io/badge/legit%7Bbiz%7D-%E2%80%94research-10b981?style=flat-square&labelColor=050505)](https://research.legitbiz.xyz)

[`[why doxxx]`](#01--why-doxxx) · [`[compare]`](#how-doxxx-compares) · [`[install]`](#02--install) · [`[quickstart]`](#03--quickstart) · [`[api keys]`](#04--api-keys--free-first-paid-optional) · [`[workflows]`](#05--workflows) · [`[tips]`](#06--field-tips--operator-traps) · [`[engine]`](#07--how-the-engine-thinks) · [`[library]`](#08--python-library-mode) · [`[docs]`](#09--documentation)

<sub><code>legitbiz[research]</code> · <code>{zero telemetry}</code> · <code>{zero paywalls}</code> · <code>{zero cloud logins}</code> · <code>{zero rent}</code></sub>

<br/>

<img src="https://raw.githubusercontent.com/legitbizXYZ/doxxx/main/docs/assets/demo.gif" alt="doxxx live OSINT reconnaissance demo in the terminal" width="880" />

</div>

---

## [01] // why doxxx

`saas{osint}` portals want $300/month to wrap public HTTP endpoints in a sluggish React dashboard, ration your exports, and quietly log every target you look up. meanwhile, open-source recon usually means duct-taping six separate repos together — one script for usernames, another for emails, a third for phones, a fourth for infostealer logs, a fifth for proxy rotation, and a prayer that Cloudflare doesn't hand you 400 fake HTTP 200s.

screw that.

**`doxxx` is the most comprehensive local-first OSINT search tool in a single CLI.** hand it a username, an email address, a phone number, a permutation pattern, or a bulk target list — it auto-detects what you dropped on its desk, sweeps **3,034 scan modules across 42 categories**, extracts rich profile metadata, recursively pivots up to 5 hops across linked handles and exposed emails, correlates infostealer logs, checks 14 US data brokers for direct opt-out links, routes fail-closed through rotating proxy pools or Tor, speaks native MCP to your AI agents, and exports clean JSON, CSV, or Research Noir PDF dossiers.

find out how much of you is already out there — before a data broker, an adversary, or someone with a bigger budget does. all on your own metal. `{zero telemetry}`. `{zero subscriptions}`.

### the surface area

| vector | coverage | what `doxxx` actually pulls | keys required? |
| :--- | :--- | :--- | :--- |
| **usernames** (`-u`, `-uf`) | **2,781 modules** · 17 categories | account presence + public metadata (names, bios, avatars, UIDs, follower counts, creation dates, outbound links, verified connections) across `community` (568), `dev` (499), `social` (301), `learning` (260), `gaming` (240), `creative` (157), `finance` (149), `other` (142), `music` (132), `entertainment` (130), `creator` (79), `shopping` (57), `adult` (43), `dating` (12), `donation` (7), `political` (4), `email` (1) | **none** (`$0`) |
| **emails** (`-e`, `-ef`) | **223 modules** · 20 categories | silent registration checks (**171 silent** by default + **52 loud** opt-in via `--allow-loud`) across `learning`, `dev`, `social`, `shopping`, `adult`, `jobs`, `other`, `creator`, `entertainment`, `dating`, `news`, `sports`, `women_health`, `community`, `fitness`, `gaming`, `music`, `crm`, `travel`, `hosting` | **none** (`$0`) |
| **email domain probing** (`--email-domains`) | **41 scopes** · **273 domains** | expand any username into candidate addresses across `global`, `usa`, `uk`, `canada`, `germany`, `france`, `japan`, `korea`, `china`, `nordics`, `brazil`, `india`, `australia`, and 28 more regional scopes (or `all`) | **none** (`$0`) |
| **phone intelligence** (`-ph`, `-pf`) | **30 modules** · 5 categories | offline numbering-plan analysis & passive RFC 6116 ENUM DNS via DoH (`info`: 3), silent account presence with zero SMS/OTP (`accounts`: 4 — Microsoft, Amazon, Facebook, Walmart), privacy-preserving exposure checks & direct official opt-out links across 14 US data brokers (`people_search`: 14), free community spam/robocall reputation (`reputation`: 5 free), plus optional BYOK carrier/VoIP/fraud lookups (`telecom`: 3, `reputation`: 1) | **26 free** · 4 optional BYOK |
| **recursive graph pivoting** (`--cross-scan`) | **4 pivot directions** · up to 5 hops | mines handles, verified OAuth/`rel="me"` links, bio URLs, and exposed emails; sweeps new targets and scores every hit (`confirmed`, `likely`, `candidate`, `conflicting`) | **none** (`$0`) |
| **infostealer exposure** (`--hudson`) | **Hudson Rock Cavalier OSINT API** | correlates usernames and emails against stealer-log infections (malware family, compromise date, OS, computer name, AVs, sample compromised logins) with an explicit privacy prompt | **none** (`$0`) |
| **proxy & Tor engine** (`doxxx proxy`, `--tor`) | **fail-closed pool manager** | built-in public starter fetcher (`doxxx proxy fetch`), private list import (`host:port:user:pass`), TLS validation, sticky per-module routing, automatic `403`/`429`/WAF retry rotation, circuit breaker, per-site cooldowns, credential masking | **none** (`$0`) |
| **AI agent protocol** (`doxxx-mcp`) | **4 native MCP tools over stdio** | `scan_username`, `scan_email`, `scan_phone`, `list_available_modules` for Claude Desktop, Cursor, Antigravity, and local LLM agents | **none** (`$0`) |
| **price surveillance** (`doxxx-track`) | **JSON-LD / OpenGraph / CSS / regex** | companion CLI that tracks competitor product URLs over time in JSON or SQLite and diffs drops (`↓`) and hikes (`↑`) | **none** (`$0`) |
| **exports** (`-f json\|csv\|pdf`) | **3 structured formats** | atomic-append JSON arrays, header-aware CSV, and Research Noir PDF dossiers with embedded avatars (or `--no-pdf-media`) | **none** (`$0`) |

> **anti-false-positive engineering:** `doxxx` doesn't blindly trust HTTP 200s. modules verify explicit markers for *both* found and not-found states, and bot-walled targets run through dual-transport `httpx` (HTTP/2) + `curl_cffi` Chrome TLS fingerprint impersonation. a blocked response or anti-bot challenge reports `Error` — never a fake verdict.

### how `doxxx` compares

each of these projects earned its place in the OSINT toolkit (and `doxxx` itself stands on the shoulders of upstream [`kaifcodec/user-scanner`](https://github.com/kaifcodec/user-scanner)). `doxxx` exists so you don't have to normalize five different schemas, proxy flags, and rate-limit failures to run one investigation:

| capability | `sherlock` / `maigret` | `holehe` | `phoneinfoga` | `user-scanner` (upstream) | **`doxxx`** |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **username recon + metadata** | yes | — | — | yes | **2,781 modules + metadata** |
| **email recon (silent default)** | — | yes | — | yes | **223 modules** (171 silent / 52 opt-in loud) |
| **phone OSINT (zero SMS/OTP)** | — | — | yes | — | **30 modules** (info, ENUM, accounts, 14 brokers, spam, BYOK) |
| **data-broker opt-out links** | — | — | — | — | **14 US brokers** (`Listed` + official removal URLs) |
| **bare-target auto-detection** | — | — | — | — | **yes** (email / phone / handle) |
| **recursive multi-hop pivoting** | `maigret` (1-hop) | — | — | yes | **up to 5 hops + confidence scoring** |
| **stealer-log correlation** | — | — | — | yes | **yes** (`--hudson`) |
| **managed proxy pool + Tor** | manual flag | manual | manual | `-P` file | **`doxxx proxy` pool, sticky IP, retry rotation, fail-closed `--tor`** |
| **native AI MCP server** | — | — | — | user + email | **`doxxx-mcp`** (user + email + **phone**) |
| **exports** | TXT/CSV/JSON/PDF | CSV | JSON/web | JSON/CSV/PDF | **atomic-append JSON, CSV, Research Noir PDF** |

---

## [02] // install

pick your package manager. everything runs locally on Python 3.10+.

```bash
# homebrew (macOS / Linux)
brew install legitbizXYZ/tap/doxxx

# Arch Linux (AUR)
yay -S doxxx

# PyPI (recommended — or zero-install ephemeral run via `uvx doxxx`)
pip install doxxx
uv tool install doxxx

# optional extras: native MCP server and/or Research Noir PDF dossiers
pip install "doxxx[mcp]"
pip install "doxxx[pdf]"
pip install "doxxx[mcp,pdf]"
pip install "doxxx[browser]"    # Playwright, for the few JavaScript-only sites (needs Chrome)

# straight from GitHub
uv tool install git+https://github.com/legitbizXYZ/doxxx

# Nix (zero-install ephemeral run)
nix run github:legitbizXYZ/doxxx/main -- --help
```

installing `doxxx` registers four binaries on your `PATH`:

- `doxxx` — main OSINT reconnaissance CLI + `doxxx proxy` pool manager
- `doxxx-mcp` — stdio Model Context Protocol server (requires `doxxx[mcp]`)
- `doxxx-track` — companion competitor price tracker
- `doxxx-bridge` — native messaging host for the [browser extension](extension/README.md)

### browser extension

right-click a username, email or phone number on any page and scan it from your own machine. no terminal needed:

1. add [doxxx from the Chrome Web Store](https://chromewebstore.google.com/detail/kjicfaknpcanlhbifmogmcoaocipeggk) (Chrome, Brave, Edge, Vivaldi or Chromium).
2. install the engine: [Mac, Apple silicon](https://github.com/legitbizXYZ/doxxx/releases/latest/download/doxxx-mac-arm64.pkg) · [Mac, Intel](https://github.com/legitbizXYZ/doxxx/releases/latest/download/doxxx-mac-x64.pkg) · [Windows](https://github.com/legitbizXYZ/doxxx/releases/latest/download/doxxx-windows-x64.exe). the extension connects by itself.

already have the CLI? connect it instead:

```bash
doxxx-bridge install                         # Chrome
doxxx-bridge install --detected              # every supported browser found
```

details, uninstall steps and unpacked builds: [extension/README.md](extension/README.md).

---

## [03] // quickstart

you don't even have to memorize the target flags. throw a handle, an email, or a phone number at `doxxx` and let it route itself:

```bash
# auto-detected bare targets
doxxx johndoe@gmail.com                  # detected -> email (223 modules)
doxxx "+1 212 555 0143"                  # detected -> phone (30 modules)
doxxx johndoe                            # detected -> username (2,781 modules)
doxxx @12345678                          # leading @ forces username (not phone)

# explicit targets, regions & bulk lists
doxxx -u johndoe                         # single username scan
doxxx -e johndoe@gmail.com               # single email scan
doxxx -ph "020 7946 0958" --region GB    # national-format UK number -> E.164
doxxx -uf handles.txt -o hits.json       # bulk username sweep
doxxx -ef emails.txt -o hits.csv         # bulk email sweep
doxxx -pf phones.txt --region US         # bulk phone sweep

# recursive pivoting & infostealer logs
doxxx -e johndoe@gmail.com --cross-scan  # email -> handles -> secondary emails
doxxx -e johndoe@gmail.com --hudson      # check Hudson Rock stealer logs

# inspect the arsenal
doxxx -lu                                # list all 2,781 username modules
doxxx -le                                # list all 223 email modules (+ loud tags)
doxxx -lp                                # list all 30 phone modules
doxxx --list-email-domains               # list all 41 email domain scopes (273 domains)
```

by default, `doxxx` prints **hits only** (keeping terminal output surgical). pass `--all` to stream misses, skips, and errors, and `-v` to display full URLs inline.

---

## [04] // api keys — free first, paid optional

most OSINT tools ask for a credit card before they check a single handle. `doxxx` flips the script: **3,030 of 3,034 modules run at `$0` with zero signups**, free-tier keys unlock live VoIP/fraud/carrier telemetry on phone scans, and pay-as-you-go stays strictly optional for carrier-grade `MCC`/`MNC` resolution.

### the key ladder (free options on top)

| priority | tier | service | env var / `config.json` key | free quota & card? | what it unlocks in `doxxx` |
| :---: | :--- | :--- | :--- | :--- | :--- |
| **0** | **`[FREE · ZERO-KEY]`** | **built-in `doxxx` stack** (3,030 modules + Hudson Rock + Tor + `doxxx proxy fetch`) | *none* | **unlimited · `$0` · no signup** | all 2,781 username modules, all 223 email modules, 26/30 phone modules (offline `numberinfo` & `numberingplan`, passive `enum_dns`, silent Microsoft/Amazon/Facebook/Walmart account checks, 14 data-broker exposure & opt-out checks, 5 community spam-reputation checks), `--cross-scan`, `--hudson`, `doxxx-mcp`, `doxxx-track` |
| **1** | **`[FREE · BEST FIRST KEY]`** | **[IPQualityScore](https://www.ipqualityscore.com/create-account)** (`reputation/ipqualityscore`) | `IPQS_API_KEY` / `ipqs_api_key` | **~1,000 lookups/mo** (~35/day shared pool) · no upfront paid plan | **highest-ROI free phone key.** live active-line check, carrier, line type, `VOIP` & `prepaid` flags, `fraud_score`, `risky`, `recent_abuse`, `spammer`, `leaked`, `do_not_call`, city/region (never scrapes owner names) |
| **2** | **`[FREE]`** | **[Numverify / APILayer](https://numverify.com/product)** (`telecom/numverify`) | `NUMVERIFY_API_KEY` / `numverify_api_key` | **100 lookups/mo** · free forever · **no credit card** | live carrier lookup, line type (`mobile`, `landline`, `voip`), country/location, international & local formatting *(set `NUMVERIFY_USE_HTTP=1` if on a legacy HTTP-only free plan)* |
| **3** | **`[FREE]`** | **[AbstractAPI Phone](https://app.abstractapi.com/users/signup)** (`telecom/abstractapi`) | `ABSTRACTAPI_PHONE_KEY` / `abstractapi_phone_key` | **100 free lookups** · **no credit card** | independent second-opinion validation for carrier, line type, location, and format normalization |
| **4** | **`[TRIAL / PAYG]`** | **[Twilio Lookup v2](https://www.twilio.com/try-twilio)** (`telecom/twilio`) | `TWILIO_ACCOUNT_SID` + `TWILIO_AUTH_TOKEN` / `twilio_account_sid`, `twilio_auth_token` | **free trial** (no card, includes trial units) · then ~$0.008/lookup | carrier-grade `line_type_intelligence`: authoritative carrier name, mobile/landline/fixed-VoIP/non-fixed-VoIP, `MCC` & `MNC` network codes (never requests personal caller names) |

> **the `$0` upgrade order:**
> 1. **0 signups (`$0`):** run `doxxx` out of the box — 3,030 modules work immediately.
> 2. **1 free key (`$0`):** grab **`IPQS_API_KEY`** first — turns a bare phone number into an active-line + carrier + VoIP + prepaid + spam/fraud + leaked-number signal.
> 3. **2 more free keys (`$0`, no card):** add **`NUMVERIFY_API_KEY`** + **`ABSTRACTAPI_PHONE_KEY`** for independent carrier cross-verification. leave Twilio for high-stakes ported-number `MCC`/`MNC` audits.

### wiring keys in (two ways)

`doxxx` checks environment variables first, then falls back to `"api_keys"` inside its config file (`~/.config/doxxx/config.json`, or wherever `DOXX_CONFIG` points). keys are automatically redacted (`***`) if an upstream HTTP client throws an error.

**option A — shell environment (quick & ephemeral):**

```bash
# free tier stack ($0, no credit card)
export IPQS_API_KEY="your_ipqs_key"
export NUMVERIFY_API_KEY="your_numverify_key"
export ABSTRACTAPI_PHONE_KEY="your_abstractapi_key"

# optional: carrier-grade upgrade
export TWILIO_ACCOUNT_SID="ACxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"
export TWILIO_AUTH_TOKEN="your_twilio_auth_token"

# verify immediately against the telecom & reputation categories
doxxx -ph "+1 212 555 0143" -c telecom,reputation --all
```

**option B — persistent local config file (`~/.config/doxxx/config.json`, created `0600` on first run, survives package upgrades):**

```bash
mkdir -p ~/.config/doxxx
cat <<'EOF' > ~/.config/doxxx/config.json
{
  "auto_update_status": true,
  "auto_hudson_prompt": true,
  "auto_loud_single_module_prompt": true,
  "api_keys": {
    "ipqs_api_key": "your_ipqs_key",
    "numverify_api_key": "your_numverify_key",
    "abstractapi_phone_key": "your_abstractapi_key",
    "twilio_account_sid": "",
    "twilio_auth_token": ""
  }
}
EOF
chmod 600 ~/.config/doxxx/config.json

# this is the default location; DOXX_CONFIG only needs setting for a different path
# export DOXX_CONFIG="/somewhere/else/doxxx.json"
```

---

## [05] // workflows

real recon isn't one command — it's chaining signals cleanly without burning your IP, alerting targets, or drowning in false positives. here are eight field-tested workflows you can copy verbatim.

### workflow 1 // personal exposure & data-broker opt-out audit

```text
  [username + email] ──► full sweep + cross-scan ──► Hudson Rock stealer check
                                                             │
  [phone number]     ──► silent accounts + 14 data brokers ──┴──► PDF dossier + opt-out links
```

```bash
# 1. audit your primary handle and follow every exposed link/email into a PDF dossier
doxxx -u yourhandle --cross-scan -f pdf -o output/self_audit_handle.pdf

# 2. audit your main email (include --allow-loud ONLY on accounts you own)
doxxx -e you@example.com --cross-scan --allow-loud -f json -o output/self_audit_email.json

# 3. check if either identifier turned up in infostealer malware logs
doxxx -u yourhandle --hudson
doxxx -e you@example.com --hudson

# 4. check your phone across silent accounts, spam DBs & all 14 people-search brokers;
#    prints a clean table with direct official removal / opt-out links at the end
doxxx -ph "+1 555 123 4567" --all
```

data brokers will happily sell your phone number for $1.99 while burying their opt-out form six menus deep. `doxxx` checks **14 major US people-search directories** — `beenverified`, `cyberbackgroundchecks`, `fastpeoplesearch`, `intelius`, `nuwber`, `peoplefinders`, `radaris`, `smartbackgroundchecks`, `spokeo`, `thatsthem`, `truepeoplesearch`, `usphonebook`, `whitepages`, and `zabasearch` — reports only `Listed` verdicts, listing URLs, and official opt-out links, refuses to scrape or hoard PII, and never tries to bypass CAPTCHAs.

---

### workflow 2 // full phone intelligence pipeline (5 stages, zero SMS/OTP)

most phone tools either fire noisy OTP texts, paywall every lookup behind credits, or dump stale static tables. `doxxx` layers **30 phone modules across 5 categories** — 26 completely free with zero keys — so you can escalate from zero-packet offline parsing all the way to carrier `MCC`/`MNC` and VoIP fraud scoring:

```text
  +1 212 555 0143 (or national format + --region GB/DE/CA)
         │
         ├──► [1. offline + ENUM]   numberinfo + numberingplan (0 packets) + enum_dns (RFC 6116 DoH)
         ├──► [2. silent accounts]  Microsoft, Amazon, Facebook, Walmart (zero SMS / zero OTP)
         ├──► [3. spam reputation]  Nomorobo, 800notes, ShouldIAnswer, SpamCalls, Tellows (+ IPQS)
         ├──► [4. 14 data brokers]  Listed verdicts + listing URLs + official opt-out links (no PII)
         └──► [5. optional BYOK]    IPQS fraud/VoIP/leaked + Numverify + AbstractAPI + Twilio v2
```

```bash
# stage 1a: pure offline numbering-plan analysis (ZERO packets sent over the wire)
#           extracts E.164, RFC 3966, country/region, carrier prefix, line type, NANP NPA/NXX
doxxx -ph "+1 212 555 0143" -m numberinfo,numberingplan --all

# stage 1b: add passive RFC 6116 ENUM DNS (e164.arpa NAPTR via DoH — checks SIP/email/web pointers)
doxxx -ph "+1 212 555 0143" -c info --all

# stage 2: silent account presence checks (Microsoft, Amazon, Facebook, Walmart — zero SMS/OTP)
doxxx -ph "+1 212 555 0143" -c accounts --all

# stage 3: free community robocall/spam/scam reputation (5 zero-key DBs + IPQS if configured)
doxxx -ph "+1 212 555 0143" -c reputation --all

# stage 4: privacy-preserving exposure check across all 14 US data brokers + opt-out URL table
doxxx -ph "+1 212 555 0143" -c people_search --all

# stage 5: carrier / VoIP / fraud-risk deep dive (uses whichever free or paid BYOK keys you set)
doxxx -ph "+1 212 555 0143" -c telecom,reputation --all

# international national-format batch with --region + rotating proxy pool
doxxx -pf uk_numbers.txt --region GB --use-proxies -f json -o output/uk_phones.json

# all 30 modules in one pass -> Research Noir PDF dossier
doxxx "+1 212 555 0143" --all -f pdf -o output/phone_dossier.pdf
```

> **clean proxy & anti-bot hygiene on phone scans:** when a people-search broker throws a site-wide Cloudflare/PerimeterX/DataDome challenge, `doxxx` flags it as *"Anti-bot challenge, check manually"* (alongside the manual URL and official opt-out link) and **does not retry-rotate or burn healthy proxies** against an unbypassable site-wide wall.

---

### workflow 3 // zero-collision deep graph pivot (`--cross-scan`)

every `alex` on the internet is actually seven different guys across four time zones. when accuracy matters more than dragnet volume, run **two-stage pivoting**: lock onto verified graph hops first, then widen deliberately.

```text
  target@domain.com
       │
       ├──► Gravatar (verified) ──► github.com/alt_handle ──► bio: dev@brand.io
       │                                                          │
       └──► [stage 1: sweep=0, depth=2] zero handle collisions ◄──┘
            [stage 2: sweep=5, depth=2] full sweep + confidence scoring
```

```bash
# stage 1: surgical precision — follow ONLY platform-verified links across 2 hops,
#          never guessing handles on unlinked sites (zero collisions)
doxxx -e target@domain.com \
  --cross-scan \
  --cross-links verified \
  --cross-emails verified \
  --cross-sweep 0 \
  --cross-depth 2 \
  -f json -o output/verified_graph.json

# stage 2: widen the net — sweep top 5 discovered targets across all modules,
#          then filter exported JSON down to confirmed & likely hits only
doxxx -e target@domain.com \
  --cross-scan \
  --cross-depth 2 \
  --cross-sweep 5 \
  -f json -o output/full_pivot.json

jq '[.[] | select(.status == "Found" or .status == "Registered")
         | select(.extra.confidence == "confirmed" or .extra.confidence == "likely" or .extra.confidence == null)]' \
  output/full_pivot.json
```

---

### workflow 4 // handle-to-email hunting & permutation expansion

you only have a nickname or a naming convention, not an email address. combine `doxxx`'s pattern expansion engine with its **41 regional email-domain scopes (273 provider domains)**:

```bash
# expand separators & digits (always cap permutations with -s!)
doxxx -u "j[_.]doe[0-9]{0-2}" -s 30 -c dev,social

# turn a known handle into candidate emails across global + regional providers
doxxx -u johndoe --email-domains global,usa -c dev,social

# test an email naming pattern directly against specific high-signal sites
doxxx -e "[jJ]ohn[_.]doe@acme.com" -m github,gravatar,adobe,spotify

# probe a bulk handle list across European ISP & webmail domains
doxxx -uf handles.txt --email-domains uk,germany,france -d 0.5 -f csv -o output/eu_emails.csv
```

---

### workflow 5 // ghost recon behind smart proxy pools or Tor

getting slammed with `403`, `429`, or regional geo-blocks? build a persistent, latency-ranked proxy pool once — or route fail-closed through Tor.

```text
  doxxx proxy fetch / add ──► TLS probe (gstatic/generate_204) ──► ~/.config/doxxx/proxies.txt (0600)
                                                                            │
  doxxx -u target --use-proxies ──► sticky per-module IP ──► 403/429? ──► rotate + cooldown (fail-closed)
```

```bash
# option A: free public starter pool (good for cheap 429/rate-limit workarounds — NOT sensitive OPSEC)
doxxx proxy fetch --limit 25

# option B: import private/residential proxies (supports http/https/socks4/socks5/socks5h & host:port:user:pass)
doxxx proxy add my_proxies.txt --test --prune
doxxx proxy list                                    # credentials auto-masked as ***@host:port

# scan with smart latency-aware rotation + up to 3 automatic retries on block/timeout
doxxx -u targethandle --use-proxies --proxy-retries 3 --no-pdf-media -f pdf -o output/target.pdf

# quick one-off proxy (repeatable or comma-separated) without touching your saved pool
doxxx -u targethandle --proxy socks5h://user:pass@proxy.example:1080 -c dev,social

# option C: sensitive target — route fail-closed through local Tor (never leaks real IP)
doxxx -u targethandle --tor -t 25 -C 15
```

---

### workflow 6 // infostealer correlation, bulk sweeps & CI pipelines

chain stealer-log intelligence, multi-vector case files, and zero-ANSI automation in one consistent schema:

```bash
# correlate handles or emails against Hudson Rock Cavalier infostealer logs
doxxx -u targethandle --hudson
doxxx -e target@example.com --hudson

# build ONE unified JSON/CSV case file across usernames, emails, and phones
# (JSON atomically appends to the array; CSV detects existing headers automatically)
doxxx -u targethandle -c dev,social,community -f json -o output/case_042.json
doxxx -e target@example.com                   -f json -o output/case_042.json
doxxx -ph "+1 212 555 0143"                   -f json -o output/case_042.json

# headless cron / CI pipeline (zero banner, zero ANSI escapes, SFW-only)
NO_COLOR=1 doxxx -uf watchlist.txt --no-banner --no-nsfw -C 40 -f json -o output/daily.json
```

---

### workflow 7 // autonomous AI OSINT agents via MCP (`doxxx-mcp`)

stop pasting terminal output into chat windows. wire `doxxx-mcp` directly into **Claude Desktop**, **Cursor**, **Antigravity**, or any stdio MCP client so your agent calls `doxxx` natively:

```bash
pip install "doxxx[mcp]"
```

add to `claude_desktop_config.json` or `mcp_config.json`:

```json
{
  "mcpServers": {
    "doxxx": {
      "command": "doxxx-mcp",
      "env": {
        "DOXX_CONFIG": "/path/to/.config/doxxx/config.json"
      }
    }
  }
}
```

**exposed MCP tools:**
- `list_available_modules` — discover valid categories and site names across `username`, `email`, or `phone`
- `scan_username` — username recon with category/module scoping, proxies, and full `--cross-scan` controls
- `scan_email` — silent-by-default email recon with recursive cross-scan pivoting
- `scan_phone` — E.164 / `--region` phone recon (offline info, passive ENUM DNS, silent accounts, 14-broker opt-out links, spam DBs, configured BYOK APIs)

prompt your agent with something like:
> *"use `doxxx` to run a verified-only depth-2 cross-scan on `target@example.com`, filter out `conflicting` hits, then run `scan_phone` on any phone number we own to list broker opt-out links."*

---

### workflow 8 // competitor price surveillance (`doxxx-track`)

OSINT isn't only people. `doxxx` ships with `doxxx-track` — a local competitor price tracker that pulls schema.org JSON-LD, OpenGraph microdata, or custom CSS/regex selectors (with automatic `curl_cffi` TLS fallback on bot-walled storefronts) and stores full history in JSON or SQLite:

```bash
# register targets (auto-discovers product name & currency from page metadata)
doxxx-track --store prices.sqlite add "https://store-a.example.com/p/widget" -n "Store A" -c USD
doxxx-track --store prices.sqlite add "https://store-b.example.com/item/widget" -n "Store B" -c USD

# baseline check, then run on a cron schedule to catch drops (↓) and hikes (↑)
doxxx-track --store prices.sqlite check
doxxx-track --store prices.sqlite history store-a.example.com/p/widget -l 20
```

see [docs/TRACK.md](docs/TRACK.md) for CSS/regex selectors, proxy routing, and Python library integration.

---

## [06] // field tips & operator traps

hard-won tricks from the actual codebase — none of this is generic filler:

1. **your keys and prompt preferences live in `~/.config/doxxx/config.json` (`0600`).**
   outside `site-packages`, out of git, and intact across `pip` / `uv` / `brew` upgrades. older releases kept `config.json` inside the package; its settings are copied over on first run. point `DOXX_CONFIG` elsewhere to keep separate profiles.
2. **kill handle collisions with `--cross-sweep 0 --cross-depth 2`.**
   a sweep tries a handle against every module, which inevitably collides on common names. `--cross-sweep 0` turns guessing off completely and walks only explicit profile links across two hops — fast, cheap, zero false-positive drift.
3. **watch out for opaque platform IDs eating your `--cross-sweep` budget.**
   `doxxx` ranks pivot handles by trust class (`handle` -> `verified` -> `link`), not prettiness. a verified Spotify link carrying `21jxv335g4w6dikpyyhtlbybq` can outrank a real alias and burn a sweep slot. check the pivot table, then raise `--cross-sweep` (max `20`) or drop to `0`.
4. **remember that 51 email modules are `loud` — and skipped silently during `--cross-scan`.**
   loud modules hit password-reset or verification endpoints that can email the target (less "recon", more "sending a postcard to their inbox"). `doxxx` skips them by default. only pass `--allow-loud` for authorized self-audits, and never during stealth recon.
5. **10 or fewer `-m` modules auto-enable `--all`.**
   running `doxxx -u johndoe -m github,reddit,x` automatically shows `Found`, `Not Found`, and `Error` verdicts without typing `--all` — so you immediately know whether a miss was a clean 404 or a blocked request.
6. **narrow first, sweep second.**
   `-c` and `-m` narrow `--cross-scan` too (`doxxx -u johndoe -c dev,social --cross-scan`). starting with `-c dev,social` turns a 3,034-module sweep into a 3-second surgical check before you commit to a full run.
7. **use `@` to force numeric usernames, and `--region` for national phones.**
   bare targets like `doxxx 2125550143` auto-detect as phone numbers. prefix with `@` (`doxxx @2125550143`) whenever a handle is all digits. for non-US national numbers without a leading `+`, pass `--region` (e.g. `--region GB` or `--region DE`).
8. **separate pure offline phone parsing from network queries.**
   `-m numberinfo,numberingplan` sends **zero packets**; `-c info` adds `enum_dns`, which performs a passive DNS-over-HTTPS query to `e164.arpa`. keep that distinction in mind when working completely air-gapped.
9. **don't use `doxxx proxy fetch` for sensitive OPSEC targets.**
   public proxies are untrusted and ephemeral — great for cheap `429`/WAF rate-limit workarounds, terrible for privacy. use `--tor` or a private/residential proxy list (`doxxx proxy add`) whenever the query itself is sensitive.
10. **pair metered proxies with `--no-pdf-media`.**
    PDF dossiers download profile avatars by default. passing `--no-pdf-media` skips image fetches so you don't burn residential proxy gigabytes pulling 4K profile pictures.
11. **respect pattern math.**
    `[a-z]{5}` expands to `11,881,376` strings. always pair pattern scans with `-s N` (default cap `100`), scope with `-c`, and add `-d 0.5` or tune `-C` (default `60` user / `25` email, max `500`) so sites don't throttle your exit IP.
12. **re-run `-f json -o case.json` across targets to build a unified dataset.**
    JSON exports atomically append to existing JSON arrays, and CSV exports detect existing headers automatically — so you can scan usernames, emails, and phones into one case file without clobbering prior hits. override the proxy pool path per project with `DOXX_PROXIES_FILE=./case_proxies.txt`.

---

## [07] // how the engine thinks

<details>
<summary><b><code>$ cat docs/architecture.txt</code></b> — cross-scan classification, confidence scoring & smart proxy internals</summary>

### pivot & confidence model (`--cross-scan`)

every cross-scan hit records `extra.pivot_source` (why it was scanned) and `extra.confidence` (how tightly it binds to the target):

| rating | meaning |
| :--- | :--- |
| `confirmed` | a pivot named this exact `(site, handle)` pair — or 2+ independent sites published the email in their own email field |
| `likely` | profile metadata echoes a confirmed anchor (name, personal domain, or a link back to a confirmed account), or 1 site published the email in its own email field |
| `candidate` | handle is registered, but the site exposes too little metadata to prove or disprove identity (not a negative) |
| `conflicting` | profile metadata names a different person — **never followed** in subsequent `--cross-depth` rounds so you don't wander into a stranger's footprint |

- **link classes (`--cross-links`):** `handle` (site-reported username) · `verified` (OAuth / `rel="me"` proof) · `link` (free-text bio/website URL).
- **email classes (`--cross-emails`):** `field` (structured email field — default `verified` scans these only) · `text` (scraped from bio prose — opt-in via `all`). role/relay addresses (`noreply@`, `@users.noreply.github.com`, RFC 2606 placeholders) are dropped automatically.
- **shared budget (`--cross-sweep`):** caps total full-module sweeps across *all* rounds and *both* usernames and emails (default `3`, max `20`, hard ceiling `4,000` validator calls per cross-scan).

### smart proxy routing (`doxxx proxy`)

- **sticky per-module binding (`ContextVar`):** multi-step checks (CSRF warmup + lookup) stay pinned to one exit IP per attempt across both `httpx` and `curl_cffi` threads so session cookies don't break.
- **automatic retry-on-block rotation:** `403`, `429`, WAF blocks, and transport timeouts (`502`/`503`/`504`/reset) automatically rotate to a different healthy proxy (`--proxy-retries`, default `2` for pools / `1` for single proxy, max `5`). site-wide anti-bot challenges on people-search directories are surfaced directly for manual review rather than burning healthy proxies.
- **circuit breaker & per-site cooldowns:** 3 consecutive transport failures quarantine a proxy for 60s; a site-specific block cools down only `(proxy, site)` for 30s so that proxy keeps serving other domains; 5+ distinct site blocks with zero successes quarantine a burned IP.
- **fail-closed & masked by default:** `doxxx` never silently falls back to your real IP unless you explicitly pass `--proxy-fallback`. proxy credentials are masked (`***@host:port`) across tables, logs, and errors, and `~/.config/doxxx/proxies.txt` is written atomically with mode `0600`.

</details>

---

## [08] // python library mode

embed the exact same async engine, safety policy (`ScanConfig`), and formatters straight into your own recon pipelines — works identically across username, email, and phone modules:

```python
import asyncio
from doxxx.core import engine
from doxxx.core.formatter import into_json
from doxxx.core.helpers import ScanConfig
from doxxx.user_scan.dev import github
from doxxx.phone_scan.info import numberinfo

async def main():
    # single-module checks auto-detect scan kind (username / email / phone)
    gh = await engine.check(github, "johndoe")
    ph = await engine.check(numberinfo, "+12125550143")
    print(gh.to_json())
    print(ph.to_json())

    # category sweep with explicit safety config (stealth + SFW)
    cfg = ScanConfig(allow_loud=False, no_nsfw=True)
    dev_hits = await engine.check_category("dev", "johndoe", is_email=False, configs=cfg)
    phone_hits = await engine.check_all("+12125550143", kind="phone", configs=cfg)
    print(into_json([r for r in dev_hits + phone_hits if r.is_found()]))

asyncio.run(main())
```

---

## [09] // documentation

| guide | what's inside |
| :--- | :--- |
| [docs/FLAGS.md](docs/FLAGS.md) | complete CLI flag reference |
| [docs/CROSS_SCAN.md](docs/CROSS_SCAN.md) | pivot extraction, link/email classes, confidence scoring & sweep budgets |
| [docs/PROXIES.md](docs/PROXIES.md) | saved proxy pools, `doxxx proxy` subcommands, strategies (`smart`, `round-robin`, `random`) & Tor |
| [docs/PATTERNS.md](docs/PATTERNS.md) | character sets, length expansions & permutation performance tips |
| [docs/USAGE.md](docs/USAGE.md) | async Python library mode for username, email & phone scans |
| [docs/TRACK.md](docs/TRACK.md) | `doxxx-track` competitor price tracker CLI & library guide |
| [docs/EXAMPLES.md](docs/EXAMPLES.md) | sample terminal outputs, Hudson Rock logs, JSON & CSV formats |
| [CONTRIBUTING.md](CONTRIBUTING.md) | adding new modules, anti-false-positive rules & local CI gates (`ruff`, `mypy`, `pytest`) |

---

## [10] // upstream, license & scope

maintained by **[legit{biz} —research](https://research.legitbiz.xyz)** (`research@legitbiz.xyz` · [github.com/legitbizXYZ](https://github.com/legitbizXYZ) · PGP `fc45 75ea af41 cb13 d15d c722 b679 d4b2 be67 ec90`).
forked from [`kaifcodec/user-scanner`](https://github.com/kaifcodec/user-scanner) under the [MIT License](LICENSE).

> **scope & responsible use:** `doxxx` is built for self-auditing, defensive OSINT, incident response, and authorized security research. people-search phone modules deliberately report only listing presence, URLs, and official opt-out links — never listing contents — and never bypass anti-bot challenges. findings are leads, not verdicts; verify every hit before acting on it. you own the tool and everything you point it at.

---

## [11] // more from [`legit{biz} —research`](https://research.legitbiz.xyz)

| tool | what it does | install |
| :--- | :--- | :--- |
| **[govint](https://github.com/legitbizXYZ/govint)** | public-records OSINT across 20 US databases into one entity graph & sourced dossier | `uv tool install govint` · `brew install legitbizXYZ/tap/govint` · `yay -S govint` |
| **[unredact.tools](https://github.com/legitbizXYZ/unredact.tools)** | inspect & scrub leaking metadata, failed PDF redactions, hidden layers & tracking dots | `uv tool install unredact-tools` · `brew install legitbizXYZ/tap/unredact-tools` · `yay -S unredact-tools` |
| **[keyhound](https://github.com/legitbizXYZ/keyhound)** | parallel Rust TUI & scanner for secrets, PII & cards across trees, git, archives & mail | `cargo install --git https://github.com/legitbizXYZ/keyhound` · `yay -S keyhound` · `pacman -S keyhound` |
| **[bettertui](https://github.com/legitbizXYZ/bettertui)** | Textual TUI & local web dashboard driving `bettercap` over its REST/WebSocket API | `uv tool install bettercaptui` · `brew install legitbizXYZ/tap/bettertui` · `yay -S bettertui` |
| **[amass-wizard](https://github.com/legitbizXYZ/amass-wizard)** | interactive OWASP Amass v5 configurator with key import & parallel 22-API validation | `brew install legitbizXYZ/tap/amass-wizard` · `yay -S amass-wizard` |
| **[hydra-onion](https://github.com/legitbizXYZ/hydra-onion)** | hardened loopback-only Tor v3 onion service wrapper with x25519 client auth | `git clone https://github.com/legitbizXYZ/hydra-onion` |

```text
-- legit{biz} // legitbiz[research]
   take back your stack. own your data. quit feeding the machine.
```
