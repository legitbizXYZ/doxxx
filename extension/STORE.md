# Chrome Web Store listing — doxxx extension

Everything needed to publish `extension/` on the Chrome Web Store: the listing
fields, a paste-ready description, permission justifications, reviewer notes,
privacy policy text and screenshot captions.

Module counts below are live from this tree (`doxxx.cli.banner.count_modules()`):
**3,034 modules · 42 categories** (2,781 username · 223 email · 30 phone).

---

## Listing fields

| Field | Limit | Value |
| :--- | :--- | :--- |
| **Name** | 75 | `doxxx — OSINT scanner` |
| **Short description** | 132 | `Right-click any username, email or phone number to scan it with your local doxxx install. Local-first, no cloud, no telemetry.` |
| **Category** | — | `Developer Tools` (alternative: `Productivity`) |
| **Language** | — | English |
| **Homepage URL** | — | `https://github.com/legitbizXYZ/doxxx` |
| **Support URL** | — | `https://github.com/legitbizXYZ/doxxx/issues` |
| **Privacy policy URL** | — | required if you host one; text below |

**Keywords / search terms:** OSINT, username search, email lookup, phone number lookup, reconnaissance, footprint, data broker, exposure, privacy audit, people search, profile finder, digital footprint, stealer logs, self audit.

---

## Detailed description (paste-ready plain text)

Chrome renders the detailed description as plain text (line breaks only, no
markdown), so this version uses plain headings and `·` separators.

```text
doxxx is a local-first OSINT scanner for your browser.

Highlight any username, email address or phone number on any page, right-click, and choose "Scan ... with doxxx". The doxxx engine installed on your own computer sweeps its matching modules and streams every hit into a report tab as each category finishes. No cloud, no account, no API key, no open port, no telemetry.

THE INTERNET HAS A BETTER MEMORY THAN YOUR EX.

WHAT IT DOES
- Right-click any selected text to scan it
- Auto-detects the target: email (user@host.tld), phone (7+ digits, normalized to E.164, US by default or any ISO region) or username
- Sweeps 3,034 modules: 2,781 username, 223 email and 30 phone checks across 42 categories
- Streams hits live, category by category, with progress, module count, error count and elapsed time
- Pulls profile metadata: display name, bio, avatar, UID, follower counts, creation dates, outbound links
- Filters results by category chip or free-text search across site, category, URL and metadata
- Every hit links straight to the profile it found
- Stop a long sweep any time; rescan in one click
- Errors stay errors: blocked, timed-out or unreachable sites are listed separately and never reported as hits

MODULE COVERAGE
Username (2,781 modules, 17 categories)
  community 568 · dev 499 · social 301 · learning 260 · gaming 240 · creative 157 · finance 149 · other 142 · music 132 · entertainment 130 · creator 79 · shopping 57 · adult 43 · dating 12 · donation 7 · political 4 · email 1

Email (223 modules, 20 categories)
  learning 30 · dev 26 · social 19 · shopping 18 · adult 16 · jobs 14 · other 14 · entertainment 13 · creator 12 · dating 11 · news 7 · sports 7 · women_health 6 · community 5 · fitness 5 · gaming 5 · music 5 · crm 4 · travel 4 · hosting 2

Phone (30 modules, 5 categories)
  people_search 14 · reputation 6 · accounts 4 · info 3 · telecom 3

List every module any time with "doxxx -lu" (usernames), "doxxx -le" (emails) or "doxxx -lp" (phones).

REPORTS
Every finished scan is saved automatically to your Downloads folder (doxxx-results/ by default):
- a styled, self-contained HTML report
- a raw, greppable TXT export
- JSON on demand
File names are timestamped and include the target, for example 2026-12-20-1430-username-johndoe.html. You can also save HTML, TXT or JSON manually, or turn auto-save off in settings.

SETTINGS
- Request timeout (seconds): per-site HTTP timeout, default 15
- Concurrency: requests in flight at once, default 60, max 500
- Route: direct (default), Tor, or your saved proxy pool; never falls back to direct
- Phone region: ISO country code used when a number has no prefix, default US
- Results folder: subfolder of Downloads, default doxxx-results
- Auto-save finished scans: on by default
- Allow loud modules: off by default. Loud checks can notify the target (password-reset emails, SMS prompts). Only enable them on accounts you own or are authorized to test.
- Skip NSFW modules: off by default

PRIVACY - NO DOXXX SERVER
The extension talks to doxxx-bridge, a native messaging host installed from the doxxx repository. Chrome launches it locally over stdio: no server, no open port. There is no doxxx backend to send anything to.
- To check a site, the engine on your computer has to ask that site: a scan sends the username, email or phone number to the sites it checks, from your own IP address or through Tor or your own proxies if you choose
- Avatars in the report tab are loaded from the sites that host them (off when using Tor or proxies)
- Nothing is collected by or sent to the developer
- No analytics, tracking or advertising
- The URL of the page you were on is written to your report and goes nowhere else
- Settings live in Chrome sync storage; the pending scan job lives in session storage and disappears when the browser closes
- Reports are plain files written to your own disk

REQUIREMENTS
1. Install doxxx on the same machine (pip install doxxx, uv tool install doxxx, brew install legitbizXYZ/tap/doxxx, yay -S doxxx, or nix run)
2. Register the native host for this extension ID: doxxx-bridge install <extension-id> (add brave, edge, chromium or vivaldi for those browsers). Chrome, Chromium, Brave, Edge and Vivaldi are supported.
3. Open the extension settings (toolbar icon, then Settings) and press "Test bridge". It should report connected.

WORKFLOW EXAMPLE - from a handle in a forum post to a case file
1. You spot a handle in a post: @johndoe
2. Highlight it, right-click, "Scan "johndoe" with doxxx"
3. The report tab opens and streams categories as they finish: dev, social, community ...
4. Hits appear with avatars and metadata: github.com/johndoe (name, followers), mastodon.social/@johndoe ...
5. Click the "dev" chip, then search "john" to narrow the list down
6. Export JSON for your case file, or save the HTML report to share
7. Take the same handle to the CLI for deeper pivoting: doxxx -u johndoe --cross-scan --hudson

WHY RIGHT-CLICK
You are already looking at the page where the handle lives. No copy-paste into a terminal, no truncated selections, and the source URL is recorded in the report.

SCOPE AND RESPONSIBLE USE
Built for self-auditing, defensive OSINT, incident response and authorized security research. Findings are leads, not verdicts; verify before acting on them. You are responsible for what you scan and how you use the results. Phone people-search modules report only listing presence, listing URLs and official opt-out links, never listing contents, and never bypass anti-bot challenges.

LINKS
Source and docs: https://github.com/legitbizXYZ/doxxx
legit{biz} research: https://research.legitbiz.xyz
```

---

## Single purpose (store requirement)

> Scan a selected username, email address or phone number with the locally
> installed doxxx OSINT engine, then display and export the results. The
> extension does nothing else.

---

## Permission justifications (store review form)

| Permission | Why it is needed |
| :--- | :--- |
| **`contextMenus`** | Adds the single right-click item "Scan … with doxxx", which only appears when text is selected. It is the only entry point for a scan. |
| **`nativeMessaging`** | The extension is a thin UI: the actual scan runs in the user's own doxxx installation through the `com.doxxx.bridge` native host over stdio. There is no remote backend. |
| **`storage`** | `chrome.storage.sync` keeps scan preferences (timeout, concurrency, phone region, loud/NSFW toggles, results folder, auto-save). `chrome.storage.session` holds the pending scan job until the results tab picks it up. |
| **`downloads`** | Writes the HTML/TXT/JSON reports into the user's Downloads folder (`doxxx-results/` by default) so finished scans are never lost. |
| **`downloads.open`** | Opens a saved report when the user clicks it in the History view. |

**Remote code:** none. All scripts ship in the package; there is no `eval`, no
remote script tag and no dynamically loaded code.

**Host permissions:** none. The extension never reads page content; it only
receives the selected text and URL that Chrome hands to a context-menu click.

---

## Notes for the reviewer

```text
This extension requires the companion open-source CLI "doxxx"
(https://github.com/legitbizXYZ/doxxx) plus its native messaging host,
because the scan runs entirely on the user's machine.

To test it:
1. Install the CLI: pip install doxxx
2. Run: doxxx-bridge install <this extension's ID>
3. Open the extension's options page (toolbar icon, then Settings) and press "Test bridge".
   It should report "connected · doxxx <version> · python <version>".
4. Select any username, email address or phone number on any page,
   right-click it and choose "Scan ... with doxxx".
5. The results tab streams hits and saves HTML + TXT reports to
   Downloads/doxxx-results/ when the scan finishes.

Without the bridge the extension shows a notice explaining how to install it;
it has no other behavior. Scans are HTTP requests from the user's machine to the
public sites being checked; those sites receive the username, email or phone
number being looked up. Nothing is sent to the developer.
```

---

## Privacy policy (short form)

> **doxxx extension privacy policy**
>
> The developer of the doxxx browser extension does not collect, receive, sell or
> share any personal data. The extension runs no analytics, advertising or tracking.
>
> When you right-click a selection and start a scan, the selected text is passed to
> the local `doxxx-bridge` process installed on your own computer. To perform the
> scan you asked for, that process sends the username, email address or phone number
> to the third-party websites it checks, from your own internet connection, or through Tor
> or your own proxies if you select them. Those
> websites handle the request under their own privacy policies. Profile images in the
> results are loaded from the websites that host them. The URL of the page you were
> on is stored only in your report.
>
> Settings are stored in Chrome's synced storage. Saved reports (HTML, TXT,
> JSON) are written to your Downloads folder and stay on your disk. Nothing is
> sent to the developer, because there is no server to send it to.
>
> Contact: research@legitbiz.xyz

---

## Screenshot captions (suggested shots)

1. **Right-click, scan** — a selection on a page with the context menu open: `Scan "johndoe" with doxxx`.
2. **Live streaming results** — the report tab mid-scan: progress bar, category chips, hit cards with avatars.
3. **Filtered hits** — the `dev` chip active plus the search box narrowing results.
4. **Metadata detail** — a hit card showing name, bio, followers and links.
5. **Exports** — the auto-saved HTML + TXT files in `Downloads/doxxx-results/`.
6. **Settings** — the scan defaults and the green "connected" bridge test.
7. **Error transparency** — the errors panel: blocked or timed-out sites listed as errors, not hits.

Suggested promo text for the 440×280 tile:
`Right-click any handle. Scan it locally.` / `3,034 modules · zero cloud · zero telemetry`.

---

## Release checklist

- [ ] Bump `version` in `extension/manifest.json` (currently `0.1.0`).
- [ ] Publish doxxx 1.8.0.0 to PyPI first: earlier releases have no `doxxx-bridge`, so the
      reviewer steps above fail against them.
- [ ] Zip only the runtime files, from inside `extension/`:
      `zip -r ../doxxx-extension.zip manifest.json *.js *.html *.css icons/*.png`.
- [ ] Confirm the published extension ID and re-run `doxxx-bridge install <published-id>` for users' instructions.
- [ ] Keep `README.md` module counts in sync with the live tree before submitting.
