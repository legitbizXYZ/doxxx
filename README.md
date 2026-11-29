# doxxx

[![tests](https://github.com/legitbizXYZ/doxxx/actions/workflows/tests-push.yml/badge.svg)](https://github.com/legitbizXYZ/doxxx/actions/workflows/tests-push.yml)
[![pypi](https://img.shields.io/pypi/v/doxxx?color=10b981&labelColor=050505)](https://pypi.org/project/doxxx/)
![python](https://img.shields.io/badge/python-3.10%2B-050505?logo=python&logoColor=10b981)
![license](https://img.shields.io/badge/license-MIT-050505)
[![legit{biz}](https://img.shields.io/badge/legit%7Bbiz%7D-%E2%80%94research-10b981?labelColor=050505)](https://research.legitbiz.xyz)

> *find out how much of you is already out there.*

2-in-1 OSINT CLI and MCP server for **email and username intelligence** across **2,720+ scan vectors** (210+ email-integrated sites, 2,510+ username platforms). Local-first, zero telemetry, zero paywalls.

---

## Capabilities

- **Email & Username Enumeration**: Check registrations and scrape public profile metadata (avatars, bios, follower counts, UIDs) across 2,720+ modules.
- **Cross-Scan & Pivot Engine (`--cross-scan`)**: Mines handles, profile links, and exposed email addresses from initial hits and recursively pivots.
- **MCP Server (`doxxx-mcp`)**: Native Model Context Protocol server over stdio for Claude Desktop, Cursor, Antigravity, and local LLM agents.
- **Hudson Rock Breach Check (`--hudson`)**: Correlate usernames or emails against infostealer exposure logs.
- **High-Throughput Engine**: Async `httpx` + `curl_cffi` with TLS fingerprint impersonation and proxy rotation (`--validate-proxies`).
- **Structured Exports**: JSON, CSV, and PDF reports for downstream pipelines.

---

## Install

```bash
# Homebrew (macOS / Linux)
brew install legitbizXYZ/tap/doxxx

# PyPI (recommended)
pip install doxxx
uv tool install doxxx

# with MCP server or PDF export support
pip install "doxxx[mcp]"
pip install "doxxx[pdf]"

# from source (latest main)
uv tool install git+https://github.com/legitbizXYZ/doxxx

# Nix (ephemeral run)
nix run github:legitbizXYZ/doxxx/main -- --help
```

---

## Usage

### 1. Basic Username & Email Scanning

```bash
doxxx -u johndoe                         # single username scan
doxxx -e johndoe@gmail.com               # single email scan
doxxx -u johndoe --email-domains global  # probe username across provider domains
```

### 2. Cross-Scan & Pivot Intelligence

| Pivot Direction | What it Mines |
| :--- | :--- |
| `-e` → **username** | Handles or social links exposed on an email's registered profile |
| `-u` → **username** | Secondary aliases advertised across target social profiles |
| `-u` → **email** | Public email addresses published on target profile pages |
| `-e` → **email** | Secondary addresses exposed by initial email profiles |

```bash
doxxx -u johndoe --cross-scan
doxxx -e johndoe@gmail.com --cross-scan --cross-links verified
doxxx -u johndoe --cross-scan --cross-depth 2
```

See [docs/CROSS_SCAN.md](docs/CROSS_SCAN.md) for scoring and link classification rules.

### 3. Infostealer Exposure Check

```bash
doxxx -u johndoe --hudson
doxxx -e johndoe@gmail.com --hudson
```

### 4. Targeted Categories, Modules & Bulk Files

```bash
doxxx -u johndoe -c dev                  # developer platforms only
doxxx -e johndoe@gmail.com -m github     # single module
doxxx -lu                                # list username categories & modules
doxxx -le                                # list email categories & modules
doxxx -uf usernames.txt                  # bulk username file
doxxx -ef emails.txt                     # bulk email file
```

### 5. Exports & Proxies

```bash
doxxx -u johndoe -f json -o results.json
doxxx -u johndoe -f pdf -o report.pdf
doxxx -u johndoe -P proxies.txt --validate-proxies
```

### 6. MCP Server (`doxxx-mcp`)

Add to your MCP client configuration (`claude_desktop_config.json` / `mcp_config.json`):

```json
{
  "mcpServers": {
    "doxxx": {
      "command": "doxxx-mcp"
    }
  }
}
```

Exposed tools: `scan_username`, `scan_email`, `list_available_modules`.

### 7. Python Library Mode

```python
import asyncio
from doxxx.core import engine
from doxxx.email_scan.shopping import etsy

async def main():
    result = await engine.check(etsy, "test@gmail.com")
    print(result.to_json())

asyncio.run(main())
```

---

## Documentation

- [CLI Flags Reference](docs/FLAGS.md)
- [Cross-Scan & Pivoting](docs/CROSS_SCAN.md)
- [Pattern Syntax](docs/PATTERNS.md)
- [Python Library Usage](docs/USAGE.md)
- [Proxy & Network Guide](docs/PROXIES.md)
- [Output Examples](docs/EXAMPLES.md)

---

## Upstream & License

Maintained by [legit{biz} —research](https://research.legitbiz.xyz). Forked from [`kaifcodec/user-scanner`](https://github.com/kaifcodec/user-scanner) under the [MIT License](LICENSE).

<sub>Provided as-is for self-auditing, defensive OSINT, and authorized security research.</sub>
