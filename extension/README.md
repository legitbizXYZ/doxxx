# doxxx Chrome extension

Right-click any highlighted **username**, **email** or **phone number** on a page and scan it
with your local [doxxx](../README.md) install. Hits stream into a report page as each category
finishes, and every finished scan is saved to a results folder as a standalone `.html` report
and a raw `.txt` export (JSON on demand).

Everything runs on your machine: the extension talks to a small native messaging bridge
(`doxxx-bridge`) that drives the same scan engine as the CLI. No telemetry, no cloud, no
open port.

```
selection ──right click──▶ extension ──native messaging──▶ doxxx-bridge ──▶ doxxx engine
                                                                                  │
        results.html ◀── streaming hits / progress / summary ◀────────────────────┘
```

## Install

### 1. Install doxxx with the bridge

From the repo root:

```bash
pip install -e .
# or: uv tool install doxxx   /   brew install legitbizXYZ/tap/doxxx
```

This provides the `doxxx-bridge` executable (also usable as
`python -m doxxx.bridge.native_host`).

### 2. Load the extension

1. Open `chrome://extensions`.
2. Enable **Developer mode** (top right).
3. Click **Load unpacked** and pick this `extension/` folder.
4. Copy the extension ID shown on the card (32 letters, e.g. `abcdefghijklmnop...`).

### 3. Register the native host

```bash
doxxx-bridge install <extension-id>          # Chrome
doxxx-bridge install <extension-id> brave    # or chromium, edge, vivaldi
```

This works on macOS, Linux and Windows. It writes a host manifest pointing at `doxxx-bridge`. It needs no admin rights.

### 4. Check it

Open the extension's **Settings** page (toolbar icon → **Settings**) and press **Test bridge**.
It should report `connected · doxxx <version> · python <version>`.

## Use

1. Highlight a username, email address or phone number on any page.
2. Right-click → **Scan "…" with doxxx**.
3. A results tab opens and streams hits as categories complete.
4. When it finishes, the HTML and raw TXT reports are saved automatically. Use
   **History** to browse saved reports, **Export JSON** for machine-readable output, or
   **Rescan** to run it again.

The toolbar popup has shortcuts to open the results folder, browse saved reports, and edit
settings.

The selection is auto-detected by the same rules as the CLI: `name@host.tld` is an email,
a selection that parses as a real phone number is a phone (normalized to E.164), everything
else is a username. Surrounding quotes and a leading `@` are dropped. Selections longer than
64 characters or 3 words are refused, so a mis-selected paragraph is never sent out.

## Settings

Click the toolbar icon, then **Settings**:

| option | default | what it does |
| --- | --- | --- |
| request timeout | 15s | per-site HTTP timeout |
| concurrency | 60 | requests in flight at once |
| route | direct | direct, Tor (`127.0.0.1:9050`) or your saved pool (`doxxx proxy`); never falls back to direct |
| phone region | US | ISO code for numbers without a country prefix |
| allow loud modules | off | enables checks that notify the target (SMS / forgot-password) |
| skip NSFW modules | off | excludes the adult category |
| auto-save finished scans | on | writes HTML + TXT reports when a scan completes |
| results folder | `doxxx-results` | subfolder of your Downloads directory for saved reports |
| extract listing names | off | phone scans only: fetch people-search listings for possible names |

Settings are stored in `chrome.storage.sync` and apply to the next scan.

## Possible names

Phone scans show a **Possible names** panel with two clearly separated sources:

- **labels** (always on): short caller/spam labels already reported by reputation
  modules, e.g. `Telemarketer · Nomorobo`, `Debt collector · Tellows`.
- **listings** (opt-in): names guessed from people-search listing pages, shown with a dashed
  amber chip and an `unverified` tag. These are leads from data-broker pages, not identities.
  Enable **extract listing names** in settings (CLI: `--phone-names`).

The same names are included in the HTML report, the raw TXT export, and the JSON export.

## Reports

Finished scans are written to `~/Downloads/doxxx-results/` (the folder is configurable) using
the `chrome.downloads` API:

```
doxxx-results/
  2026-12-20-1430-username-johndoe.html   styled report, self-contained
  2026-12-20-1430-username-johndoe.txt    raw text, greppable
  2026-12-20-1432-email-john@example.com.json   only when you click Export JSON
```

The raw text format is one block per hit, grouped by category:

```
doxxx OSINT report
target: johndoe
kind: username
scan: complete
source: https://example.com/profile
generated: 2026-12-20T14:30:02.112Z

summary: 2 hits · 2781 modules scanned · 7 errors

[Dev] Github
  url: https://github.com/johndoe
  name: John Doe
  followers: 42

[Social] Mastodon
  url: https://mastodon.social/@johndoe

errors (7)
  ExampleSite · Request timed out
```

Turn off **auto-save finished scans** in settings if you'd rather save manually with
**Save HTML report** / **Export TXT** / **Export JSON**.

The **History** view (in the results page, or from the toolbar popup) lists every saved report
from the results folder. Each file chip opens that file with the system handler (`html` opens
the report page, `txt` the text export, `json` the JSON export); `folder` reveals it in Finder.
The popup's **Open results folder** item does the same for the newest report.

## Files

```
extension/
  manifest.json      MV3 manifest (contextMenus, nativeMessaging, storage, downloads, downloads.open)
  background.js      creates the right-click menu, opens the results tab
  common.js          defaults and report-folder helpers shared by all pages
  popup.html/js/css  toolbar menu: open folder, saved reports, settings
  results.html/js/css  streaming results UI, history view, HTML/TXT/JSON export
  options.html/js    scan defaults + bridge test
  install_host.sh    runs `doxxx-bridge install` from a clone (macOS/Linux)
  install_host.ps1   the same for Windows
  icons/             generated icons (make_icons.py regenerates them)
doxxx/bridge/
  protocol.py        Chrome native messaging framing
  scanner.py         category-by-category streaming scan runner
  native_host.py     stdio host entry point (doxxx-bridge)
  install.py         doxxx-bridge install
```

## Troubleshooting

- **"native messaging host not found"** — the host manifest is missing or points at a
  deleted executable. Re-run `doxxx-bridge install` with the current extension ID, then reload
  the extension. Unpacked extensions keep their ID as long as the folder path is unchanged.
- **"Access to the specified native messaging host is forbidden"** — the manifest's
  `allowed_origins` has an old extension ID. Re-run the installer.
- **Bridge test fails with an import error** — `doxxx-bridge` must run in the same Python
  environment where the `doxxx` package is installed.
- **Chrome doesn't see the manifest after install** — fully quit and reopen the browser, or
  reload the extension on `chrome://extensions`.

## Notes

- A scan sends the target to every site it checks, from your IP address unless you pick the
  Tor or saved-pool route. On those routes avatars are off, because the browser would load
  them outside the route. Opening a hit always uses your normal connection.
- Loud modules stay off unless you enable them.
- The bridge streams one native message per category, so a full sweep stays responsive.
  Chrome's 1 MB per-message limit is handled by trimming oversized hit metadata.
- Findings are leads, not verdicts. Verify before acting on them.
