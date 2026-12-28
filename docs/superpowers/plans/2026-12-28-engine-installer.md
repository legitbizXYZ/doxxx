# Engine Installer Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A Mac and Windows installer that gives the browser extension a working doxxx engine without a terminal.

**Architecture:** A build script assembles a private CPython plus doxxx into a folder. Thin per-OS installers copy that folder and call `doxxx-bridge install --detected`, which keeps all browser registration in `doxxx/bridge/install.py`. The extension shows a download card, pings until the engine answers, then starts the waiting scan.

**Tech Stack:** Python 3.10+ (bundle: CPython 3.13 from python-build-standalone), uv, `pkgbuild`/`productbuild`, Inno Setup 6, plain JavaScript, `node --test`, GitHub Actions.

**Spec:** `docs/superpowers/specs/2026-12-28-engine-installer-design.md`

## Global Constraints

- Extension ID: `kjicfaknpcanlhbifmogmcoaocipeggk`. Host name: `com.doxxx.bridge`.
- Per-user install: no admin password, no UAC prompt.
- Install folders: `~/Library/Application Support/doxxx/` and `%LOCALAPPDATA%\Programs\doxxx\`.
- Files: `doxxx-mac-arm64.pkg`, `doxxx-mac-x64.pkg`, `doxxx-windows-x64.exe`, `SHA256SUMS`.
- Download base: `https://github.com/legitbizXYZ/doxxx/releases/latest/download/`.
- No new extension permissions and no version check over the network.
- Never publish an unsigned installer. Unsigned builds are workflow artifacts only.
- `doxxx/` must keep working on Python 3.10; `ruff check .`, `mypy doxxx` and `pytest` must pass.
- `~/.config/doxxx/` is never deleted.
- Work on `feat/engine-installer`, branched from `docs/installer-design`. The checkout holds the owner's uncommitted edits (icons, `demo.gif`, chlorine spec, `extension/manifest.json`, `extension/promo/`, the zip). Stage files by name, never `git add -A`.
- Always pass `--repo legitbizXYZ/doxxx` to `gh`; this checkout defaults to the upstream repo.

## Review Focus

- **A user folder with spaces, accents or `&`** (`C:\Users\Zoë & co`): the engine still starts. Pinned in Task 3.
- **A browser installed after the engine:** the card appears although doxxx is installed, so it must say to run the installer again. Pinned in Task 6.
- **Returning to the tab after installing:** it checks at once instead of waiting for the next 3-second tick, and never starts two scans. Pinned in Task 6.
- **An engine reporting `N/A` or a malformed version:** no false update notice and no crash. Pinned in Task 6.
- **Uninstalling the bundle when the CLI owns the registration:** the CLI's connection survives. Pinned in Task 2.

## File map

| file | job |
| --- | --- |
| `doxxx/bridge/install.py`, `native_host.py` | default ID, detection, uninstall |
| `packaging/installer/python.json` | pinned Python URLs and hashes |
| `packaging/installer/requirements.lock` | hashed runtime dependencies |
| `packaging/installer/build_bundle.py` | builds the engine folder |
| `packaging/installer/smoke.py` | proves a built or installed engine works |
| `packaging/installer/macos/` | `build.sh`, `distribution.xml`, `scripts/{preinstall,postinstall}`, uninstaller, entitlements |
| `packaging/installer/windows/` | `doxxx.iss`, `doxxx-bridge.cmd` |
| `extension/engine.js` | download choice, version compare, polling, setup card |
| `.github/workflows/installers.yml` | build, test, sign, attach |

---

### Task 1: Settle the two platform unknowns

Throwaway work in a temp folder. Nothing here is committed except the findings.

- [ ] **Step 1: Mac package.** Build an unsigned package holding one text file, with `<domains enable_currentUserHome="true" enable_localSystem="false" enable_anywhere="false"/>`. The owner opens it on current macOS.
  Pass: no password prompt, and the file lands under `~/Library/Application Support/doxxx-spike/`. Then remove that folder.
- [ ] **Step 2: Windows launcher.** On a Windows machine with Chrome, register a `.cmd` that runs a Python echo host, and exchange a message containing the bytes `0x0A`, `0x0D` and `0x1A`.
  Pass: bytes come back unchanged, no console window appears, and closing the port ends the Python process.
- [ ] **Step 3: Record both results** in the spec under "Check first". If Step 1 fails, stop and re-plan Task 4 around the spec's `.app` fallback. If Step 2 fails, stop and re-plan the Task 5 launcher as a small `.exe`. Tasks 2, 3 and 6 are unaffected either way.
- [ ] **Step 4: Commit** the spec change: `docs: record installer platform checks`.

### Task 2: Bridge registration

**Files:** Modify `doxxx/bridge/install.py`, `doxxx/bridge/native_host.py`; Test `tests/test_bridge_install.py`

**Interfaces, produces:**
- `EXTENSION_ID: str`
- `install_host(extension_id: str = EXTENSION_ID, browser: str = "chrome") -> Path`
- `detected_browsers() -> list[str]`, in `BROWSERS` order
- `uninstall_host(browser: str) -> bool`, true if it removed a registration
- CLI: `doxxx-bridge install [extension-id] [browser]`, `install --detected`, `uninstall`

- [ ] **Step 1: Write the failing tests**, using the existing `home` fixture and fake `winreg`:

```python
PUBLISHED = "kjicfaknpcanlhbifmogmcoaocipeggk"
SUPPORT = "Library/Application Support"
HOSTS = "NativeMessagingHosts/com.doxxx.bridge.json"

def test_install_defaults_to_the_published_extension(monkeypatch, home):
    monkeypatch.setattr(sys, "platform", "darwin")
    assert install.run(["install"]) == 0
    manifest = json.loads((home / SUPPORT / "Google/Chrome" / HOSTS).read_text())
    assert manifest["allowed_origins"] == [f"chrome-extension://{PUBLISHED}/"]

def test_detected_registers_only_present_browsers(monkeypatch, home):
    monkeypatch.setattr(sys, "platform", "darwin")
    for name in ("BraveSoftware/Brave-Browser", "Microsoft Edge"):
        (home / SUPPORT / name).mkdir(parents=True)
    assert install.detected_browsers() == ["brave", "edge"]
    assert install.run(["install", "--detected"]) == 0
    assert (home / SUPPORT / "Microsoft Edge" / HOSTS).exists()
    assert not (home / SUPPORT / "Google").exists()

def test_detected_falls_back_to_chrome(monkeypatch, home):
    monkeypatch.setattr(sys, "platform", "darwin")
    assert install.detected_browsers() == []
    assert install.run(["install", "--detected"]) == 0
    assert (home / SUPPORT / "Google/Chrome" / HOSTS).exists()

def test_uninstall_leaves_other_installations_alone(monkeypatch, home):
    monkeypatch.setattr(sys, "platform", "darwin")
    ours, theirs = install.install_host(browser="chrome"), install.install_host(browser="brave")
    data = json.loads(theirs.read_text())
    theirs.write_text(json.dumps({**data, "path": "/opt/homebrew/bin/doxxx-bridge"}))
    assert install.run(["uninstall"]) == 0
    assert not ours.exists() and theirs.exists()
```

  Also add: `uninstall` with nothing registered returns 0; an unreadable manifest is left in place; on Windows, `uninstall_host("edge")` deletes `Software\Microsoft\Edge\NativeMessagingHosts\com.doxxx.bridge` and its manifest; Windows detection finds a browser by user-data folder or by the `HKCU`/`HKLM` key `Software\<vendor>`; `native_host.main()` with `argv == ["doxxx-bridge", "uninstall"]` and piped stdin calls `install.run`.

- [ ] **Step 2: Run** `pytest tests/test_bridge_install.py`. Expected: the new tests fail.
- [ ] **Step 3: Implement.** Windows user-data folders under `%LOCALAPPDATA%`: `Google\Chrome`, `Chromium`, `BraveSoftware\Brave-Browser`, `Microsoft\Edge`, `Vivaldi`, each with `\User Data`. `--detected` together with a browser is a usage error. "Ours" means the manifest's `path` equals `bridge_executable()`. If one detected browser fails to register, try the rest, then exit 1.
- [ ] **Step 4: Run** `pytest tests/test_bridge_install.py tests/test_bridge.py && ruff check . && mypy doxxx`. Expected: all pass.
- [ ] **Step 5: Commit** `feat(bridge): default extension ID, browser detection and uninstall`.

### Task 3: The engine bundle

**Files:** Create `packaging/installer/{python.json,requirements.lock,build_bundle.py,smoke.py}`, `packaging/installer/windows/doxxx-bridge.cmd`; Test `tests/test_installer_bundle.py`

**Interfaces, produces:**
- `python build_bundle.py --target {mac-arm64,mac-x64,windows-x64} --wheel PATH --out DIR` creates `DIR/python/` and the launcher.
- `python smoke.py LAUNCHER --version X.Y.Z.W` exits 0 or names the failed check.
- `python.json`: `{"version", "release", "targets": {<target>: {"url", "sha256"}}}`

- [ ] **Step 1: Pin inputs.** Use the newest 3.13 `install_only_stripped` archives from `astral-sh/python-build-standalone`, with hashes from that release's published checksums. Create the lock with `uv pip compile pyproject.toml --universal --python-version 3.13 --generate-hashes -o packaging/installer/requirements.lock`.
- [ ] **Step 2: Write failing tests** for `verify_sha256(path: Path, expected: str) -> None` (raises `ValueError` on a mismatch) and `write_launcher(out: Path, target: str) -> Path` (the Mac launcher is executable and contains no absolute build path).
- [ ] **Step 3: Implement `build_bundle.py`** using only the standard library plus `uv`. Order: download, verify, extract, install the lock with `--require-hashes --only-binary :all:`, install the wheel with `--no-deps`, then `compileall --invalidation-mode unchecked-hash`. Fail if the target doesn't match the machine. Launchers:

```sh
#!/bin/sh
here=$(cd "$(dirname "$0")" && pwd)
exec "$here/python/bin/python3" -I -m doxxx.bridge.native_host "$@"
```
```bat
@"%~dp0python\python.exe" -I -m doxxx.bridge.native_host %*
```

- [ ] **Step 4: Implement `smoke.py`.** With PATH reduced to system folders, it checks:
  1. A framed `ping` sent with Chrome's arguments (`chrome-extension://<id>/`, plus `--parent-window=0` on Windows) returns a `pong` with the expected version.
  2. The bundled Python loads every username, email and phone category through `load_modules()`, and the number loaded equals `count_modules()[0]`, which must be above zero.
  3. The ping still works from a copy of the bundle in a folder named `Zoë & co`.
- [ ] **Step 5: Run it** on this Mac: `uv build`, then the build for the local target, then the smoke test. Expected: exit 0. Record the bundle size in the spec, section 5.
- [ ] **Step 6: Commit** `feat(installer): build a self-contained engine bundle`.

### Task 4: Mac installer

Depends on Task 1, Step 1 passing.

**Files:** Create everything under `packaging/installer/macos/`

**Interfaces:** Consumes the bundle folder and `install --detected`. Produces `build.sh BUNDLE_DIR ARCH VERSION OUT_PKG`. With `APP_IDENTITY`, `INSTALLER_IDENTITY` and `NOTARY_PROFILE` set it signs, notarizes and staples. With none set it builds unsigned; with only some set it fails.

- [ ] **Step 1: Package.** Identifier `xyz.legitbiz.doxxx.engine`. The payload has `Library/Application Support/doxxx/` and `Applications/Uninstall doxxx.command`. `distribution.xml` allows only the current user's home and the matching processor, and names the other download when it doesn't match.
- [ ] **Step 2: Scripts.** `preinstall` stops this user's processes whose executable is inside the install folder, then deletes only `python/` there. `postinstall` runs the launcher with `install --detected` and `DOXXX_BRIDGE` set to it, and passes on a failure.
- [ ] **Step 3: Uninstaller.** Runs `uninstall`, deletes the install folder and itself, and prints that settings and reports were kept. It refuses to delete unless the folder contains `doxxx-bridge`.
- [ ] **Step 4: Signing.** Sign every Mach-O file, innermost first, with the hardened runtime and a timestamp. Start with no entitlements and add one only if the signed smoke test fails without it, with a comment saying why.
- [ ] **Step 5: Verify unsigned.** `shellcheck` passes. After `installer -pkg doxxx-mac-arm64.pkg -target CurrentUserHomeDirectory`, `smoke.py` passes on the installed launcher. A second install leaves no file planted in the old `python/`. The uninstaller removes everything except `~/.config/doxxx/`. Run this on a CI runner or spare account: it replaces the owner's own bridge registration.
- [ ] **Step 6: Commit** `feat(installer): macOS package`.

### Task 5: Windows installer

Depends on Task 1, Step 2 passing.

**Files:** Create `packaging/installer/windows/doxxx.iss`

**Interfaces:** Consumes the bundle folder. Produces `iscc /DVersion=X /DBundle=DIR doxxx.iss`, which writes `doxxx-windows-x64.exe`.

- [ ] **Step 1: Write the script.** Use a fixed `AppId` GUID, `PrivilegesRequired=lowest`, `DefaultDirName={localappdata}\Programs\doxxx`, no folder page, and `x64compatible`. Delete `{app}\python` before copying. Before upgrade and uninstall, stop only processes whose path starts with `{app}\`.
- [ ] **Step 2: Register.** After copying, run the launcher hidden with `install --detected` and `DOXXX_BRIDGE` set. A non-zero exit shows an error and makes a silent install exit non-zero. `uninstall` runs before files are removed.
- [ ] **Step 3: Verify on a Windows runner.** Install with `/VERYSILENT`, check the `HKCU` key and manifest, run `smoke.py`, install again over it, then uninstall. Expected: the key and folder are gone and `%USERPROFILE%\.config\doxxx` remains.
- [ ] **Step 4: Commit** `feat(installer): Windows installer`.

### Task 6: Extension setup card

**Files:** Create `extension/engine.js`, `tests/extension/engine.test.mjs`; Modify `extension/results.{html,js,css}`, `extension/options.{html,js}`

**Interfaces, produces** (globals, loaded after `common.js`):
- `ENGINE_VERSION: string`, equal to `doxxx/version.json`
- `engineDownload({os, arch}) -> {label, url} | null`
- `engineOutdated(installed, wanted = ENGINE_VERSION) -> boolean`
- `engineProblem(message) -> "missing" | "forbidden" | "broken"`
- `pingEngine() -> Promise<pong>`, rejecting with Chrome's error message
- `waitForEngine(onReady, {ping, intervalMs = 3000, doc = document}) -> stop()`
- `showEngineCard(container, problem, onReady)`

- [ ] **Step 1: Write failing tests.** Load the file with `node:vm` and stub `chrome` and `document`:

```js
assert.equal(engineDownload({ os: "mac", arch: "arm64" }).url, `${BASE}doxxx-mac-arm64.pkg`);
assert.equal(engineDownload({ os: "mac", arch: "x86-64" }).url, `${BASE}doxxx-mac-x64.pkg`);
assert.equal(engineDownload({ os: "win", arch: "x86-64" }).url, `${BASE}doxxx-windows-x64.exe`);
assert.equal(engineDownload({ os: "linux", arch: "x86-64" }), null);

assert.equal(engineOutdated("1.9.0.0", "1.10.0.0"), true);
assert.equal(engineOutdated("1.10.0.0", "1.9.0.0"), false);
assert.equal(engineOutdated("1.9", "1.9.0.0"), false);
for (const bad of ["N/A", "", undefined]) assert.equal(engineOutdated(bad, "1.9.0.0"), false);

assert.equal(engineProblem("Specified native messaging host not found."), "missing");
assert.equal(engineProblem("Access to the specified native messaging host is forbidden."), "forbidden");
assert.equal(engineProblem("Failed to start native messaging host."), "broken");
assert.equal(engineProblem("Native host has exited."), "broken");
```

  For `waitForEngine`, with fake timers: it doesn't ping while hidden; becoming visible pings immediately; pings never overlap; `onReady` fires once even if a visibility change and a tick coincide; `stop()` prevents later calls.

- [ ] **Step 2: Run** `node --test tests/extension/*.test.mjs`. Expected: fail.
- [ ] **Step 3: Implement `engine.js`.** Card copy, by problem:
  - missing: "one more step: get the doxxx engine" / "scans run on your computer, so the scanner has to live there too. no account, no cloud."
  - forbidden: "the engine is linked to another copy of this extension" / "reinstall it to connect this one."
  - broken: "the engine didn't start" / "reinstall it to repair it."
  - every card: "already installed it? run the installer again to connect this browser."

  "Other downloads" links to `https://research.legitbiz.xyz/tools/doxxx`. "I use the command line" is a `<details>` with `pip install -U doxxx` and `doxxx-bridge install <chrome.runtime.id>`, plus the other browser names. On Linux it starts open and replaces the button.
- [ ] **Step 4: Wire up the pages.** `results.js`: replace `hostMissingNotice()`; treat a disconnect before any message as an engine problem, and a later one as today's error. On ready, remove the card and call `startScan()` for `state.job`, with `rescanBtn` and `stopBtn` reset. `options.js`: ping on load, show the card in place of "Install the bridge" only when the ping fails, and keep "Test bridge".
- [ ] **Step 5: Update line.** When a `pong` is outdated, show "engine update available · <version>" with the download link. Dismissing stores that version in `chrome.storage.local` and hides the line until `ENGINE_VERSION` changes. The results page pings once after a scan finishes, so a scan is never delayed.
- [ ] **Step 6: Verify.** Node tests pass. Load the extension unpacked in a Chrome profile with no registration: the card appears, running `doxxx-bridge install <unpacked-id>` starts the waiting scan within 3 seconds, and only one results stream appears.
- [ ] **Step 7: Commit** `feat(extension): engine download card that connects by itself`.

### Task 7: Build, sign and release in CI

**Files:** Create `.github/workflows/installers.yml`; Modify `.github/workflows/publish.yml`, `.github/workflows/tests-pr.yml`, `.github/workflows/tests-push.yml`

- [ ] **Step 1: Build job.** Runs on pull requests touching `packaging/installer/**`, `doxxx/bridge/**` or the workflow, and by `workflow_dispatch` with a `tag` input. Matrix: `macos-15`, `macos-15-intel`, `windows-latest`. It builds the wheel, bundle and unsigned installer, then runs the Task 4 and 5 install, smoke and uninstall checks, and uploads the result as an artifact.
- [ ] **Step 2: Signed job.** Dispatch only, in the protected `installer-signing` environment, on the tagged commit. It builds signed installers and repeats the checks. It confirms signatures with `pkgutil --check-signature`, `spctl -a -t install` and `Get-AuthenticodeSignature`, writes `SHA256SUMS`, and uploads all four files only if every platform passed. Pin third-party actions in this job to commit SHAs.
- [ ] **Step 3: Guard `publish.yml`.** Its version check also compares `ENGINE_VERSION` from `extension/engine.js`. On a release event, fail before publishing to PyPI if any of the four files is missing from the release.
- [ ] **Step 4: Add** `node --test tests/extension/*.test.mjs` to both test workflows.
- [ ] **Step 5: Verify.** `actionlint` passes, and a pull request run is green on all three runners. Changing `ENGINE_VERSION` locally makes the version check fail.
- [ ] **Step 6: Commit** `ci: build, test and sign engine installers`.

### Task 8: Documentation and version

**Files:** Modify `README.md`, `extension/{README,STORE,PRIVACY}.md`, `pyproject.toml`, `doxxx/version.json`, `flake.nix`, `extension/{engine.js,manifest.json}`

- [ ] **Step 1: Docs.** Lead with the installer and keep the CLI steps second. Update the store's "Before you scan", reviewer notes and release checklist. Add uninstall steps, and one privacy line saying the download comes from GitHub. The Windows section names the publisher and says a SmartScreen warning is possible; it never suggests turning protection off.
- [ ] **Step 2: Versions.** Set the engine to `1.9.0.0` in `pyproject.toml`, `doxxx/version.json`, `flake.nix` and `ENGINE_VERSION`, and the extension manifest to `1.9.0.0`. The manifest already has the owner's uncommitted 1.8.0.0 edits, which match the live listing: ask before committing them.
- [ ] **Step 3: Verify** `ruff check .`, `mypy doxxx`, `pytest` and the Node tests.
- [ ] **Step 4: Commit** `docs: installer-first setup, release 1.9.0.0`.

### Task 9: Launch (with the owner)

- [ ] **Step 1: Owner:** Apple Developer membership, a Windows signing identity, and their secrets in the `installer-signing` environment.
- [ ] **Step 2: Release.** Merge, push tag `v1.9.0.0`, create a **draft** release, and run `installers.yml` with that tag. When the four files are attached, publish the draft.
- [ ] **Step 3: Check** that all three `latest/download` links work and match `SHA256SUMS`.
- [ ] **Step 4: By hand,** on a clean Mac and a clean Windows PC, go from the store listing to a finished scan. Cover Chrome, Brave and Edge, an upgrade during a scan, an uninstall, and a machine with an existing CLI install.
- [ ] **Step 5: Website.** Add the downloads and uninstall steps to the doxxx tool page in the website repo.
- [ ] **Step 6: Owner:** submit the extension and updated listing to the Chrome Web Store.

Each push, release and store submission needs the owner's go-ahead at that point.
