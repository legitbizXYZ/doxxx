# doxxx engine installer: design

status: approved by the owner (2026-12-28)
scope: Mac and Windows installers for the engine behind the browser extension, plus the extension
and release changes they need.

## 1. Intent

The extension is live on the Chrome Web Store, but it does nothing until the user installs a CLI,
copies a 32-letter ID and runs `doxxx-bridge install` in a terminal. The installer replaces those
steps with a download and a few clicks. Scans keep running on the user's machine, so the
"100% local" promise holds.

Owner decisions:

- Keep scans local instead of hosting the engine.
- Ship a **full bundle**: one download with doxxx and a private copy of Python.
- The published extension is `kjicfaknpcanlhbifmogmcoaocipeggk`.

Everything else here is a proposal.

## 2. Goals, non-goals, anti-goals

### Goals

- From extension to first scan without a terminal, a copied ID or a preinstalled Python.
- No admin password or UAC prompt.
- One install connects every supported browser found: Chrome, Chromium, Brave, Edge, Vivaldi.
- The extension notices the finished install by itself and resumes the waiting scan.
- The installer works offline once downloaded. Scans still need the internet.
- pip, uv, Homebrew, AUR and Nix installs keep working.

### Non-goals for the first version

- A Linux installer, a Windows ARM build (x64 should run under emulation), or a Firefox extension.
- A background updater, tray app or desktop window.
- Adding `doxxx` to the user's PATH. CLI users keep the package managers.
- The optional `browser`, `pdf` and `mcp` extras.

### Anti-goals

- Any request to a legit{biz} server from the extension or engine as part of this feature.
- A scan that looks complete while bundled modules failed to load.
- Publishing an unsigned installer.

## 3. Approaches

| approach | for | against |
| --- | --- | --- |
| **Full bundle (chosen)** | offline; every user gets the tested build; scan code unchanged | larger file; new installer per release |
| Small downloader | tiny file; always latest | fails on strict networks; more ways to break mid-install |
| Frozen app (PyInstaller) | one tidy program | `load_modules()` globs `.py` files on disk, so it needs special handling; prone to antivirus false alarms |

The owner chose the full bundle for reliability.

## 4. User flow

1. The user adds the extension, highlights a handle and picks "Scan". The results page finds no
   engine and shows the setup card:

   ```
   ┌────────────────────────────────────────────────┐
   │ one more step: get the doxxx engine            │
   │ scans run on your computer, so the scanner     │
   │ has to live there too. no account, no cloud.   │
   │                                                │
   │ [ Download for Mac ]   other downloads         │
   │ ○ waiting for the engine…                      │
   │ ▸ I use the command line                       │
   └────────────────────────────────────────────────┘
   ```

2. They open the download and click through the installer.
3. The card changes to "connected · doxxx <version>" and the waiting scan starts.

The options page shows the same card when the engine is missing. The terminal steps stay under
"I use the command line".

## 5. The bundle

```
<install dir>/
  python/              private CPython, with doxxx and its locked dependencies
  doxxx-bridge         launcher (doxxx-bridge.cmd on Windows)
```

| | install dir | file |
| --- | --- | --- |
| macOS | `~/Library/Application Support/doxxx/` | `doxxx-mac-arm64.pkg`, `doxxx-mac-x64.pkg` |
| Windows | `%LOCALAPPDATA%\Programs\doxxx\` | `doxxx-windows-x64.exe` |

- **Python:** a relocatable python-build-standalone CPython 3.13 build, pinned by version and
  SHA-256.
- **Dependencies:** a committed lock file with hashes, `packaging/installer/requirements.lock`,
  installed from wheels only. (`uv.lock` is git-ignored, so CI can't use it.) The doxxx wheel is
  built from the release tag.
- **Launcher:** runs `python -I -m doxxx.bridge.native_host` with the browser's arguments passed
  through. `-I` keeps the user's `PYTHONPATH` and user site-packages out. It finds Python relative
  to itself.
- **Bytecode:** compiled at build time with unchecked-hash `.pyc` files, so the first scan does not
  compile about 3,000 modules.
- **User data:** settings and saved proxies stay in `~/.config/doxxx/`, shared with any CLI install.

Size: the Mac arm64 package is a 41 MB download and about 160 MB installed (measured 2026-12-28,
unsigned).

## 6. Changes to `doxxx-bridge`

`doxxx/bridge/install.py` already writes the manifests and Windows registry keys. The installers call
it instead of repeating that logic.

- `EXTENSION_ID` holds the published ID. `doxxx-bridge install` with no arguments uses it with
  Chrome. The existing `install <id> [browser]` form still works for unpacked builds.
- `install --detected` registers every installed browser. Detection looks for the browser's profile
  folder on macOS and Linux (the parent of `NativeMessagingHosts`), and on Windows for its
  user-data folder or its vendor key in the registry. It never creates a profile folder for a
  browser that isn't there. If it finds none, it registers Chrome so that a later install works.
- `uninstall` removes registrations for all five browsers, but only where the manifest's `path` is
  this installation's launcher. A pip or Homebrew registration survives.
- The installers set the existing `DOXXX_BRIDGE` variable to the bundled launcher, so
  `bridge_executable()` needs no new lookup rule.
- `main()` treats `uninstall` as an installer command. Today only `install` and help are recognised
  when stdin is not a terminal.

If a CLI registration exists, the installer replaces it: the newest install wins. Running
`doxxx-bridge install` from the CLI switches back.

## 7. Installers

### macOS

- A `.pkg` built with `pkgbuild` and `productbuild`, limited to the current user's home folder.
- `postinstall` runs `install --detected`. If registration fails, the install reports failure.
- The distribution file rejects the wrong processor type with a message naming the right download.
- `~/Applications/Uninstall doxxx.command` removes the registrations, the install folder and itself.
- Every executable and library in the payload is signed with Developer ID Application and the
  hardened runtime. The package is signed with Developer ID Installer, notarized and stapled.

**Check first:** Apple forum posts report home-folder packages that still ask for an admin
password. The first implementation task is a throwaway package tested on current macOS. If it
prompts, use a signed and notarized `.app` in a `.dmg` that performs the same per-user install.
The rest of the design is unaffected.

**Result (2026-12-28, macOS 27.3):** an unsigned home-folder test package installed from Finder
without asking for a password.

### Windows

- An Inno Setup installer with `PrivilegesRequired=lowest`, so there is no UAC prompt.
- It runs `install --detected` after copying files, and `uninstall` before removing them. Uninstall
  is through Windows Settings.
- The installer, its uninstaller and any unsigned binaries in the payload are signed.

**Check first:** Chrome's documentation does not say whether a `.cmd` launcher is supported. Test
that framed binary messages pass through it and no console window appears. If either fails, use a
small signed `.exe` launcher.

**Result (2026-12-28):** binary messages pass through the `.cmd` launcher on GitHub's Windows
runner. The console window still needs a look on a real PC with Chrome.

### Both

- Upgrades stop bridge processes running from the install folder, and no others, then replace
  `python/` entirely so that retired modules don't linger.
- Uninstall keeps `~/.config/doxxx/` and saved reports, and says so.

## 8. Changes to the extension

- **Setup card:** replaces `hostMissingNotice()` in `results.js` and the "Install the bridge" card in
  `options.html`. The shared code goes in a new `engine.js`.
- **Picking the file:** `chrome.runtime.getPlatformInfo()` selects the operating system and
  processor. "Other downloads" opens the website page. Linux shows the package-manager commands.
- **Noticing the install:** while the card is visible, the page tries a `ping` every 3 seconds. It
  stops when connected or hidden, and resumes when shown again.
- **Resuming:** on the first `pong`, the results page starts the scan that was waiting, once.
- **Different failures, different messages:**

  | Chrome reports | the card says |
  | --- | --- |
  | host not found | get the engine |
  | access forbidden | the engine is linked to another copy of the extension; reinstall it |
  | failed to start, or exits before replying | the engine is damaged; reinstall it |

- **Updates:** `engine.js` holds `ENGINE_VERSION`, the release the extension was built with. If the
  `pong` version is older, a dismissible "update available" line links to the download. Chrome
  updates the extension by itself, so no version check goes over the network. Versions compare
  number by number, not as text.
- **Permissions:** none added.

## 9. Build and release

A new workflow, `.github/workflows/installers.yml`, runs on native macOS arm64, macOS x64 and Windows
x64 runners:

1. Build the wheel from the tag, build the bundle and compile bytecode.
2. Smoke-test the bundle (section 10).
3. Sign, build the installer, and notarize it on macOS.
4. Install it on the runner, test the registered bridge, then uninstall.
5. Attach the installers and a `SHA256SUMS` file to the GitHub release.

Pull requests that touch packaging run steps 1 and 2 without signing secrets. Signing runs in a
protected GitHub environment. A failed signature or notarization stops the upload.

File names carry no version, so
`github.com/legitbizXYZ/doxxx/releases/latest/download/<file>` always points to the newest release.
The website page links there and shows the uninstall steps.

**Release order:** create the GitHub release as a draft, attach the installers, publish it, check the
links, then submit the extension. The draft step matters: `latest` moves to a release as soon as it
is published, so one without installers would break every download button. `publish.yml` refuses to
continue if the installers are missing.

The version check in `publish.yml` also compares `ENGINE_VERSION`. The extension's own version is
separate, because the store needs a higher number for each upload and 1.8.0.0 is already live.

## 10. Testing

- **Unit tests:** default ID, browser detection, no profile folders created, uninstall leaving other
  registrations alone, and the Windows registry paths. These extend `tests/test_bridge_install.py`.
- **Bundle smoke test:** from a path containing spaces, send a framed `ping` and check the version.
  Import every bundled module and compare the count with the source tree. Run with Python
  removed from PATH.
- **By hand before launch:** on a clean Mac and a clean Windows machine, go from the store page to a
  finished scan. Repeat for an upgrade during a scan, an uninstall, and a machine that already has
  a CLI install. Check Chrome, Brave and Edge at minimum.

Done means a person who has never opened a terminal can get from the store page to scan results
with no help.

## 11. Listing and documentation

Update `extension/README.md`, `extension/STORE.md`, the main README and the live store listing. "Before
you scan" becomes "download the engine and open it". Reviewer notes get the same steps.
`extension/PRIVACY.md` gains one line: downloading the installer contacts GitHub.

## 12. What the owner has to provide

- **Apple Developer Program membership**, for the two Developer ID certificates and notarization.
- **A Windows signing identity.** Microsoft recommends Azure Artifact Signing outside its store. It
  is open to organizations in the USA, Canada, EU and UK, and to individuals in the USA and Canada
  only. Elsewhere, buy an OV certificate.
- **Store submission** of the updated extension and listing.

Account setup, identity checks and payment are the owner's steps. Unsigned test builds can be made
before any of this is ready.

## 13. Known limits

- **Windows warnings at first.** Signing does not give instant SmartScreen trust. New files can show
  a warning until they build a reputation. Signing every release with the same identity helps. The
  download page should say what the publisher name will be, and never tell people to turn
  protection off.
- **Antivirus tools may flag an OSINT scanner.** Submit false positives to the vendor.
- **Managed computers** can block native messaging or per-user installs. The installer can't change
  that.
- **Updates are manual.** People who ignore the notice keep an older engine.

## 14. Left to the builder

Script layout under `packaging/`, installer artwork within the house style, exact copy, and the
Windows method for finding running bridge processes.

## References

- [Chrome native messaging](https://developer.chrome.com/docs/extensions/develop/concepts/native-messaging)
- [Windows code signing options](https://learn.microsoft.com/en-us/windows/apps/package-and-deploy/code-signing-options)
- [CPack productbuild, home-folder installs](https://cmake.org/cmake/help/v4.0/cpack_gen/productbuild.html)
- [Apple forum report of an admin prompt](https://developer.apple.com/forums/thread/727809)
