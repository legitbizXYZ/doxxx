# legitbiz[research] // doxxx

```text
   | |
  __| | ___   _  _   _  _   _  _ 
 / _` |/ _ \ \ \/ / \ \/ / \ \/ /
| (_| | (_) | >  <   >  <   >  < 
 \__,_|\___/ /_/\_\ /_/\_\ /_/\_\

[ deterministic osint // username & email reconnaissance // v1.0 ]
```

> **"the real world is built out of leaks, leftovers, and reused handles. every platform wants you to pay for a dashboard to see what is already sitting in plain sight."**

`doxxx` is a zero-bloat, terminal-native reconnaissance suite built for high-signal username enumeration, multi-step email probing, and link-in-bio pivot intelligence across 25+ creator platforms and hundreds of web services.

no api keys. no subscription dashboards. no cloud telemetry. just local execution on your own metal.

![doxxx live OSINT demo](docs/assets/demo.gif)

---

### Architecture

most osint tools drown you in false positives because they rely on naive http status codes. `doxxx` runs deterministic, module-specific fingerprinting across **67+ dedicated creator and service modules** to verify target presence and extract raw profile metadata directly from the source.

* **[01 // username_recon]** - deterministic availability checks and metadata extraction (display names, avatars, publication urls) across creator platforms (onlyfans, ghost, fanfix) and mainstream infrastructure.
* **[02 // email_osint]** - multi-step email probing and domain-level verification to map digital footprints without alerting targets.
* **[03 // pivot_intelligence]** - link-in-bio extraction and cross-platform social graph correlation to turn a single handle into a mapped identity tree.
* **[04 // modular_core]** - clean, extensible plugin architecture designed for rapid module authoring and headless bash pipeline integration.

---

### Installation

#### Option A: Automated Install Script
clones the repo, isolates dependencies in `.venv`, and links a `doxxx` wrapper into `~/.local/bin` so you can run it globally from any directory.

```bash
curl -fsSL https://raw.githubusercontent.com/research-legitbiz/doxxx/main/install.sh | bash
```

*(or inspect it first like a paranoid adult:)*
```bash
git clone https://github.com/research-legitbiz/doxxx.git && cd doxxx
chmod +x install.sh && ./install.sh
```

#### Option B: Manual Editable Install
```bash
git clone https://github.com/research-legitbiz/doxxx.git
cd doxxx
python3 -m venv .venv && source .venv/bin/activate
pip install -e .
```

---

### Usage & CLI Options

```text
usage: doxx [-h] [-u USERNAME] [-e EMAIL] [-uf USERNAME_FILE] [-ef EMAIL_FILE]
            [-c CATEGORY] [-m MODULE [MODULE ...]] [-lu] [-le] [--list-email-domains]

deterministic osint // username & email reconnaissance suite

options:
  -h, --help            show this help message and exit
  -u USERNAME, --username USERNAME
                        target handle to enumerate
  -e EMAIL, --email EMAIL
                        target email address to verify/probe
  -uf USERNAME_FILE, --username-file USERNAME_FILE
                        file containing list of target usernames
  -ef EMAIL_FILE, --email-file EMAIL_FILE
                        file containing list of target emails
  -c CATEGORY, --category CATEGORY
                        filter modules by category (creator, social, email, infrastructure)
  -m MODULE [MODULE ...], --module MODULE [MODULE ...]
                        run specific module(s) by name
  -lu, --list-username-modules
                        list all available username enumeration modules
  -le, --list-email-modules
                        list all available email enumeration modules
  --list-email-domains  list supported email domains for domain-level verification
```

---

### Examples

```bash
# [1] single-target creator reconnaissance
python -m doxx -u onlyfans_user

# [2] targeted multi-module lookup
python -m doxx -u target_handle -m onlyfans ghost

# [3] batch-enumerate a target list from disk
python -m doxx -uf usernames.txt

# [4] multi-step email address probing
python -m doxx -e email@example.com

# [5] cross-platform correlation (pivot between handle and email)
python -m doxx -c username -c email@example.com

# [6] dump all loaded modules & supported email domains
python -m doxx -lu && python -m doxx --list-email-domains
```

---

### Terminal Session Preview

```text
$ python -m doxx -u onlyfans_user
[*] initializing doxxx engine // 67+ modules loaded
[*] querying module: [onlyfans] -> target: "onlyfans_user"
[!] MATCH CONFIRMED (available: no)
    ├── name     :: Example Creator
    ├── avatar   :: https://onlyfans.com/avatar.jpg
    └── profile  :: https://onlyfans.com/onlyfans_user

$ python -m doxx -u ghost_user
[*] querying module: [ghost] -> target: "ghost_user"
[+] HANDLE UNCLAIMED (available: yes)
    ├── endpoint :: https://ghost_user.ghost.io
    └── alias    :: Ghost User
```

---

### OpSec Notice

`doxxx` is engineered strictly for ethical intelligence gathering, threat research, and authorized digital footprinting. respect local privacy laws and platform terms of service.
