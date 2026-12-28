// The local doxxx engine: which download fits this computer, whether it answers,
// and the card that waits for it. Loaded after common.js by results and options.

// The engine release this extension was built with. Chrome updates the extension
// by itself, so an older engine can be spotted without asking any server.
const ENGINE_VERSION = "1.9.0.0";
const DOWNLOAD_BASE = "https://github.com/legitbizXYZ/doxxx/releases/latest/download/";
const DOWNLOAD_PAGE = "https://research.legitbiz.xyz/tools/doxxx";

const ENGINE_DOWNLOADS = {
  "mac/arm64": ["Download for Mac", "doxxx-mac-arm64.pkg"],
  "mac/x86-64": ["Download for Mac", "doxxx-mac-x64.pkg"],
  // One file: ARM PCs run it too, and 32-bit Chrome is often on a 64-bit PC. The
  // installer turns away a PC that can't run it.
  win: ["Download for Windows", "doxxx-windows-x64.exe"],
};

const ENGINE_CARDS = {
  missing: [
    "one more step: get the doxxx engine",
    "scans run on your computer, so the scanner has to live there too. no account, no cloud.",
  ],
  forbidden: [
    "the engine is linked to another copy of this extension",
    "reinstall it to connect this one.",
  ],
  broken: ["the engine didn't start", "reinstall it to repair it."],
};

function engineDownload({ os, arch }) {
  const found = ENGINE_DOWNLOADS[`${os}/${arch}`] || ENGINE_DOWNLOADS[os];
  return found ? { label: found[0], url: DOWNLOAD_BASE + found[1] } : null;
}

function engineOutdated(installed, wanted = ENGINE_VERSION) {
  if (!/^\d+(\.\d+)*$/.test(installed || "")) return false;
  const have = installed.split(".").map(Number);
  const want = wanted.split(".").map(Number);
  for (let i = 0; i < Math.max(have.length, want.length); i++) {
    const difference = (have[i] || 0) - (want[i] || 0);
    if (difference) return difference < 0;
  }
  return false;
}

function engineProblem(message) {
  if (/not found/i.test(message)) return "missing";
  if (/forbidden/i.test(message)) return "forbidden";
  return "broken";
}

function pingEngine() {
  return new Promise((resolve, reject) => {
    const port = chrome.runtime.connectNative(HOST);
    port.onMessage.addListener((message) => {
      if (message.type !== "pong") return;
      resolve(message);
      port.disconnect();
    });
    port.onDisconnect.addListener(() => {
      reject(new Error(chrome.runtime.lastError?.message || "no response"));
    });
    port.postMessage({ id: crypto.randomUUID(), action: "ping" });
  });
}

// Pings until the engine answers, then calls onReady once. A hidden page waits,
// and checks the moment it is shown again. onFailure gets each failed check's reason.
function waitForEngine(
  onReady,
  { onFailure = () => {}, ping = pingEngine, intervalMs = 3000, doc = document } = {}
) {
  let timer = null;
  let pinging = false;
  let stopped = false;

  async function check() {
    clearTimeout(timer);
    if (stopped || pinging || doc.hidden) return;
    pinging = true;
    let reason = "";
    const pong = await ping().catch((error) => {
      reason = error.message;
    });
    pinging = false;
    if (stopped) return;
    if (pong) {
      stop();
      onReady(pong);
    } else {
      onFailure(reason);
      timer = setTimeout(check, intervalMs);
    }
  }

  function stop() {
    stopped = true;
    clearTimeout(timer);
    doc.removeEventListener("visibilitychange", check);
  }

  doc.addEventListener("visibilitychange", check);
  check();
  return stop;
}

function element(tag, properties = {}, ...children) {
  const node = Object.assign(document.createElement(tag), properties);
  node.append(...children);
  return node;
}

function outsideLink(text, href, className = "") {
  return element("a", { textContent: text, href, className, target: "_blank", rel: "noopener" });
}

function commandLineSteps(open) {
  return element(
    "details",
    { className: "engine-cli", open },
    element("summary", { textContent: "I use the command line" }),
    element("pre", {
      textContent: `pip install -U doxxx\ndoxxx-bridge install ${chrome.runtime.id}`,
    }),
    element("p", {
      textContent:
        "For a browser other than Chrome, add chromium, brave, edge or vivaldi at the end.",
    })
  );
}

// Replaces any earlier card in `container`, and removes itself once connected.
async function showEngineCard(container, problem, onReady) {
  const download = engineDownload(await chrome.runtime.getPlatformInfo());
  const title = element("h2");
  const text = element("p");
  // Installing can turn "missing" into another problem, so the words keep up.
  const describe = (current) => {
    [title.textContent, text.textContent] = ENGINE_CARDS[current];
  };
  describe(problem);
  const card = element(
    "section",
    { className: "notice engine-card" },
    title,
    text
  );
  if (download) {
    card.append(
      element(
        "p",
        { className: "engine-actions" },
        outsideLink(download.label, download.url, "engine-download"),
        outsideLink("other downloads", DOWNLOAD_PAGE)
      )
    );
  }
  card.append(
    element(
      "p",
      { className: "engine-wait", role: "status" },
      element("span", { className: "engine-pulse", ariaHidden: "true" }),
      "waiting for the engine…"
    )
  );
  if (download) {
    card.append(
      element("p", {
        className: "engine-hint",
        textContent: "already installed it? run the installer again to connect this browser.",
      })
    );
  }
  card.append(commandLineSteps(!download));

  container.querySelector(".engine-card")?.remove();
  container.prepend(card);
  waitForEngine(
    (pong) => {
      card.remove();
      onReady(pong);
    },
    { onFailure: (reason) => describe(engineProblem(reason)) }
  );
}

// One dismissible line, shown until dismissed or until the next engine release.
async function showEngineUpdate(container, installed) {
  if (!engineOutdated(installed)) return;
  const { engineUpdateDismissed } = await chrome.storage.local.get("engineUpdateDismissed");
  if (engineUpdateDismissed === ENGINE_VERSION || container.querySelector(".engine-update")) return;
  const download = engineDownload(await chrome.runtime.getPlatformInfo());
  const dismiss = element("button", { className: "ghost small", textContent: "dismiss" });
  const line = element(
    "div",
    { className: "notice engine-update" },
    `engine update available · ${ENGINE_VERSION} `,
    download
      ? outsideLink(download.label.toLowerCase(), download.url)
      : element("code", { textContent: "pip install -U doxxx" }),
    " ",
    dismiss
  );
  dismiss.addEventListener("click", async () => {
    line.remove();
    await chrome.storage.local.set({ engineUpdateDismissed: ENGINE_VERSION });
  });
  container.prepend(line);
}
