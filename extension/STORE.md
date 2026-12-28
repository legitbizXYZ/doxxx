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
| **Short description** | 132 | `See what the internet already knows about you. Runs 3,034 checks on a username, email or phone, then shows the hits. 100% local.` |
| **Category** | — | `Developer Tools` (alternative: `Productivity`) |
| **Language** | — | English |
| **Homepage URL** | — | `https://github.com/legitbizXYZ/doxxx` |
| **Support URL** | — | `https://github.com/legitbizXYZ/doxxx/issues` |
| **Privacy policy URL** | — | `https://github.com/legitbizXYZ/doxxx/blob/main/extension/PRIVACY.md` (text below) |

**Keywords / search terms:** OSINT, username search, email lookup, phone number lookup, reconnaissance, footprint, data broker, exposure, privacy audit, people search, profile finder, digital footprint, stealer logs, self audit.

---

## Detailed description (paste-ready plain text)

Chrome renders the detailed description as plain text (line breaks only, no
markdown), so this version uses `//SECTION` headings and `>>>` bullets, in the
voice of the unredact.tools Chrome Web Store listing
(`unredact.tools-ext-fix/docs/chrome-web-store.md`).

```text
the internet has a better memory than your ex. this is how you find out what it remembers.

a username is not a nickname. it is the same key on hundreds of doors. an email address is the receipt for every account you ever made. a phone number is the billing address for your whole digital life. none of it is secret. all of it is scattered across sites that never asked each other for permission.

doxxx sweeps the whole trail. right-click a username, email address or phone number on any page, and the scanner already installed on your own machine checks it against its matching modules, streaming every hit into a report tab as each category finishes.

no cloud. no account. no api key. no open port. no telemetry.


//SCAN ANYTHING YOU SEE

right-click a highlighted username, email or phone number -> "Scan ... with doxxx".

>>> auto-detects what you selected: email (user@host.tld), phone (7+ digits, normalized to E.164, US by default or any ISO region) or username
>>> 3,034 modules: 2,781 username, 223 email and 30 phone checks across 42 categories
>>> hits stream in live, category by category, with progress, module count, error count and elapsed time
>>> profile metadata comes along: display name, bio, avatar, UID, follower counts, creation dates, outbound links
>>> filter by category chip or free-text search across site, category, URL and metadata
>>> every hit links straight to the profile it found
>>> stop a long sweep any time; rescan in one click
>>> errors stay errors: blocked, timed-out or unreachable sites are listed separately, never reported as hits


//WHAT IT SWEEPS

username (2,781 modules, 17 categories)
  community 568 · dev 499 · social 301 · learning 260 · gaming 240 · creative 157 · finance 149 · other 142 · music 132 · entertainment 130 · creator 79 · shopping 57 · adult 43 · dating 12 · donation 7 · political 4 · email 1

email (223 modules, 20 categories)
  learning 30 · dev 26 · social 19 · shopping 18 · adult 16 · jobs 14 · other 14 · entertainment 13 · creator 12 · dating 11 · news 7 · sports 7 · women_health 6 · community 5 · fitness 5 · gaming 5 · music 5 · crm 4 · travel 4 · hosting 2

phone (30 modules, 5 categories)
  people_search 14 · reputation 6 · accounts 4 · info 3 · telecom 3

list every module any time with "doxxx -lu" (usernames), "doxxx -le" (emails) or "doxxx -lp" (phones).


//REPORTS THAT STAY YOURS

every finished scan is saved automatically to your Downloads folder (doxxx-results/ by default):

>>> a styled, self-contained HTML report
>>> a raw, greppable TXT export
>>> JSON on demand

file names are timestamped and include the target, e.g. 2026-12-20-1430-username-johndoe.html. save HTML, TXT or JSON by hand any time, or turn auto-save off in settings. plain files on your own disk, not a row in somebody else's database.


//TUNE IT

>>> request timeout (seconds): per-site HTTP timeout, default 15
>>> concurrency: requests in flight at once, default 60, max 500
>>> route: direct (default), Tor, or your saved proxy pool; never falls back to direct
>>> phone region: ISO country code used when a number has no prefix, default US
>>> results folder: subfolder of Downloads, default doxxx-results
>>> auto-save finished scans: on by default
>>> allow loud modules: off by default. loud checks can notify the target (password-reset emails, SMS prompts). only enable them on accounts you own or are authorized to test.
>>> skip NSFW modules: off by default


//PRIVATE BY DESIGN

>>> no doxxx server. the extension talks to doxxx-bridge, a native messaging host that comes with the engine you install. Chrome launches it locally over stdio: no server, no open port. there is no doxxx backend to send anything to.
>>> to check a site, the engine on your computer has to ask that site: a scan sends the username, email or phone number to the sites it checks, from your own IP address or through Tor or your own proxies if you choose
>>> avatars in the report tab are loaded from the sites that host them (off when using Tor or proxies)
>>> nothing is collected by or sent to the developer
>>> no analytics. no tracking. no ads.
>>> the URL of the page you were on is written to your report and goes nowhere else
>>> settings live in Chrome sync storage; the pending scan job lives in session storage and disappears when the browser closes
>>> reports are plain files written to your own disk
>>> open source: github.com/legitbizXYZ/doxxx
>>> free. forever.


//BEFORE YOU SCAN

1. right-click a username and scan it. the extension offers the doxxx engine for your Mac or Windows PC.
2. open the download and click through. no admin password, no terminal.
3. go back to the browser. it connects by itself and your scan starts.

works in Chrome, Chromium, Brave, Edge and Vivaldi. on Linux, or if you live in a terminal: pip install doxxx, then doxxx-bridge install.

the extension is a UI. the engine is yours.


//FROM A FORUM HANDLE TO A CASE FILE

1. you spot a handle in a post: @johndoe
2. highlight it, right-click, "Scan "johndoe" with doxxx"
3. the report tab opens and streams categories as they finish: dev, social, community ...
4. hits appear with avatars and metadata: github.com/johndoe (name, followers), mastodon.social/@johndoe ...
5. click the "dev" chip, then search "john" to narrow the list down
6. export JSON for your case file, or save the HTML report to share
7. take the same handle to the CLI for deeper pivoting: doxxx -u johndoe --cross-scan --hudson


//WHY RIGHT-CLICK

you are already looking at the page where the handle lives. no copy-paste into a terminal, no truncated selections, and the source URL is recorded in the report. the tool comes to the evidence.


//SCOPE AND RESPONSIBLE USE

use it on yourself first. self-audits, defensive OSINT, incident response and authorized security research are the point. findings are leads, not verdicts; verify before acting on them. you are responsible for what you scan and how you use the results. phone people-search modules report only listing presence, listing URLs and official opt-out links, never listing contents, and never bypass anti-bot challenges.


//GO DEEPER

need recursive pivoting across linked handles, infostealer-log correlation or a PDF dossier? the same engine runs in your terminal:

doxxx -u johndoe --cross-scan --hudson
doxxx -u johndoe -f pdf

built by legit{biz} --research. we publish the code. we publish the receipts.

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
1. Select any username, email address or phone number on any page,
   right-click it and choose "Scan ... with doxxx".
2. The results tab offers the engine installer for Mac or Windows. Download
   and run it (signed, per-user, no admin rights). On Linux, expand
   "I use the command line" and run the two commands shown.
3. Return to the results tab. It connects within a few seconds and starts the
   scan. The options page then reports "connected · doxxx <version>".
4. The results tab streams hits and saves HTML + TXT reports to
   Downloads/doxxx-results/ when the scan finishes.

Without the engine the extension shows a card with the download and checks
every few seconds, while the tab is visible, whether the local engine answers.
The installers are built from the public repository by GitHub Actions. Scans are HTTP requests from the user's machine to the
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
`right-click any handle. scan it locally.` / `3,034 modules · zero cloud · zero telemetry`.

---

## Release checklist

- [ ] Set the same new version in `pyproject.toml`, `doxxx/version.json`, `flake.nix` and
      `ENGINE_VERSION` in `extension/engine.js`. Raise `version` in `extension/manifest.json` too: the
      store needs a higher number for every upload.
- [ ] Push the tag and create the GitHub release as a **draft**.
- [ ] Run the `Engine installers` workflow with that tag. It attaches the signed installers and
      `SHA256SUMS`.
- [ ] Publish the draft. PyPI publishing refuses to run if an installer is missing.
- [ ] Check that all three `releases/latest/download/` links work.
- [ ] For 1.9.0.0 only: put the installer instructions back in `README.md` and `extension/README.md`
      (`git show 5707979:README.md` and `git show 5707979:extension/README.md` have the text).
- [ ] Only then upload the extension, so it never offers an engine that can't be downloaded:
      `zip -r ../doxxx-extension.zip manifest.json *.js *.html *.css icons/*.png` from `extension/`.
- [ ] Keep `README.md` module counts in sync with the live tree before submitting.
