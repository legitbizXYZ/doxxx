# `legitbiz[research]` // `doxxx`

```text
     _                  
  __| | _____  ____  __ 
 / _` |/ _ \ \/ /\ \/ / 
| (_| | (_) >  <  >  <  
 \__,_|\___/_/\_\/_/\_\ 
                        
[ deterministic osint // username & email reconnaissance // v1.0 ]
```

> **"the real world is built out of leaks, leftovers, and reused handles. every platform wants you to pay for a dashboard to see what is already sitting in plain sight."**

`doxxx` is a zero-bloat, terminal-native reconnaissance suite built for high-signal username enumeration, multi-step email probing, and link-in-bio pivot intelligence across 25+ creator platforms and hundreds of web services. 

no api keys. no subscription dashboards. no cloud telemetry. just local execution on your own metal.

---

### `$ cat ./architecture.txt`

most osint tools drown you in false positives because they rely on naive http status codes. `doxxx` runs deterministic, module-specific fingerprinting across **67+ dedicated creator and service modules** to verify target presence and extract raw profile metadata directly from the source.

* **`[01 // username_recon]`** — deterministic availability checks and metadata extraction (display names, avatars, publication urls) across creator platforms (onlyfans, ghost, fanfix) and mainstream infrastructure.
* **`[02 // email_osint]`** — multi-step email probing and domain-level verification to map digital footprints without alerting targets.
* **`[03 // pivot_intelligence]`** — link-in-bio extraction and cross-platform social graph correlation to turn a single handle into a mapped identity tree.
* **`[04 // modular_core]`** — clean, extensible plugin architecture designed for rapid module authoring and headless bash pipeline integration.

---

### `$ ./install.sh`

#### `[ option a // automated install script ]`
clones the repo, isolates dependencies in `.venv`, and links a `doxxx` wrapper into `~/.local/bin` so you can run it globally from any directory.

```bash
curl -fsSL [https://raw.githubusercontent.com/research-legitbiz/doxxx/main/install.sh](https://raw.githubusercontent.com/research-legitbiz/doxxx/main/install.sh) | bash
```

*(or inspect it first like a paranoid adult:)*
```bash
git clone [https://github.com/research-legitbiz/doxxx.git](https://github.com/research-legitbiz/doxxx.git) && cd doxxx
chmod +x install.sh && ./install.sh
```

#### `[ option b // manual editable install ]`
```bash
git clone [https://github.com/research-legitbiz/doxxx.git](https://github.com/research-legitbiz/doxxx.git)
cd doxxx
python3 -m venv .venv && source .venv/bin/activate
pip install -e .
```

---

### `$ python -m doxx --help`

```text
usage: doxx [-h] [-u USERNAME | -e EMAIL | -uf USERNAME_FILE |
             -ef EMAIL_FILE] [-c CATEGORY [CATEGORY ...]]
             [-m MODULE [MODULE ...]] [-lu] [-le] [--list-email-domains]

optional arguments:
  -h, --help            show this help message and exit
  -u USERNAME           check a single username
  -e EMAIL              check a single email
  -uf USERNAME_FILE     check usernames from a file (one per line)
  -ef EMAIL_FILE        check emails from a file (one per line)
  -c CATEGORY           specify category to scan (e.g., social, email)
  -m MODULE             specify module to use (e.g., onlyfans, ghost)
  -lu                   list all available modules
  -le                   list all available email domains
  --list-email-domains  list all email domains (same as -le)
```

---

### `$ ./examples.sh`

```bash
# [1] single-target creator reconnaissance
python -m doxx -u onlyfans_user

# [2] isolate specific modules for high-speed surgical checks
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

### `$ ttyrec --session doxxx_demo.tty`

```text
$ python -m doxx -u onlyfans_user
[*] initializing doxxx engine // 67+ modules loaded
[*] querying module: [onlyfans] -> target: "onlyfans_user"
[!] MATCH CONFIRMED (available: no)
    ├── name     :: Example Creator
    ├── avatar   :: [https://onlyfans.com/avatar.jpg](https://onlyfans.com/avatar.jpg)
    └── profile  :: [https://onlyfans.com/onlyfans_user](https://onlyfans.com/onlyfans_user)

$ python -m doxx -u ghost_user
[*] querying module: [ghost] -> target: "ghost_user"
[+] HANDLE UNCLAIMED (available: yes)
    ├── endpoint :: https://ghost_user.ghost.io
    └── alias    :: Ghost User
```

---

### `$ cat ./opsec_notice.txt`

`doxxx` is engineered strictly for ethical intelligence gathering, defensive attack-surface auditing, and authorized security research. all queries execute directly from your local machine—route your traffic through torsocks, wireguard, or an isolated exit node if operational security requires it.

you own the hardware. you own the packets.

---

```text
[ legit{biz} // research.legitbiz.xyz // [github.com/research-legitbiz](https://github.com/research-legitbiz) ]
```
