// doxxx results page. Owns the native messaging port for the whole scan so
// the service worker's lifetime never matters, and renders hits as they
// stream in from the bridge.

const EMAIL_RE = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;
const PHONE_RE = /^\+?[\d\s().\-/]+$/;

const state = {
  job: null,
  options: { ...DEFAULTS },
  port: null,
  kind: "username",
  target: "",
  routeLabel: "",
  started: false,
  done: false,
  stopped: false,
  hits: [],
  seen: new Set(),
  names: [],
  errorDetails: [],
  categories: [],
  catsDone: 0,
  totalCats: 0,
  scannedModules: 0,
  skippedModules: 0,
  totalModules: 0,
  errorCount: 0,
  startedAt: 0,
  timer: null,
  autoSaved: false,
  truncated: false,
  activeCategory: "all",
  query: "",
};

function detectKind(text) {
  if (EMAIL_RE.test(text)) return "email";
  const digits = (text.match(/\d/g) || []).length;
  if (digits >= 7 && PHONE_RE.test(text)) return "phone";
  return "username";
}

function escapeHtml(value) {
  return String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function hostOf(url) {
  try {
    return new URL(url).host;
  } catch {
    return url || "";
  }
}

// Links come from scraped data and end up in saved reports, which open without
// the extension's CSP. Only web links are allowed through.
function webUrl(url) {
  return /^https?:\/\//i.test(String(url || "")) ? String(url) : "";
}

function setStatus(kind, text) {
  const line = $("statusLine");
  line.className = `status ${kind || ""}`.trim();
  $("statusText").textContent = text;
}

function setProgress(fraction) {
  const pct = Math.max(0, Math.min(1, fraction)) * 100;
  $("progressBar").style.width = `${pct}%`;
}

function tickElapsed() {
  if (!state.startedAt) return;
  const seconds = (Date.now() - state.startedAt) / 1000;
  $("statElapsed").textContent = `${seconds.toFixed(1)}s`;
}

function startTimer() {
  stopTimer();
  state.timer = setInterval(tickElapsed, 100);
}

function stopTimer() {
  if (state.timer) clearInterval(state.timer);
  state.timer = null;
}

function renderHeader() {
  state.target = state.job.target;
  state.kind = detectKind(state.job.target);
  $("target").textContent = state.job.target;
  updateKindBadge();
  if (state.job.sourceUrl) {
    const source = $("source");
    source.href = state.job.sourceUrl;
    source.textContent = hostOf(state.job.sourceUrl);
    source.title = state.job.sourceUrl;
    source.hidden = false;
  }
  $("copyBtn").addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(state.target);
      $("copyBtn").textContent = "copied";
      setTimeout(() => ($("copyBtn").textContent = "copy"), 1200);
    } catch {
      /* clipboard denied; nothing useful to do */
    }
  });
}

function isRouted() {
  return state.options.route !== "direct";
}

function renderRoute() {
  const badge = $("routeBadge");
  badge.textContent = `${state.routeLabel} ${isRouted() ? "●" : "▲"}`;
  badge.title = isRouted()
    ? "Scan requests go through this route. Avatars are off, and opening a hit uses your normal connection."
    : "Scan requests go out from your own IP address";
  badge.classList.toggle("routed", isRouted());
  badge.hidden = false;
}

function updateKindBadge() {
  const badge = $("kindBadge");
  badge.textContent = state.kind;
  badge.className = `kind ${state.kind}`;
}

function showNotice(title, bodyHtml) {
  const notice = document.createElement("div");
  notice.className = "notice";
  notice.innerHTML = `<h2>${escapeHtml(title)}</h2>${bodyHtml}`;
  document.querySelector("main").prepend(notice);
}

// Chrome keeps the bridge process alive for as long as the port is open.
function closePort() {
  if (state.port) state.port.disconnect();
  state.port = null;
}

// The scan is over, whatever the reason: free the bridge and let the user
// export whatever arrived.
function endScan() {
  closePort();
  stopTimer();
  $("stopBtn").disabled = true;
  $("rescanBtn").disabled = !state.job;
  for (const id of ["saveBtn", "txtBtn", "jsonBtn"]) {
    $(id).disabled = !state.done && !state.hits.length;
  }
}

function fail(message) {
  setStatus("error", message);
  endScan();
}

function hostMissingNotice(reason) {
  const id = chrome.runtime.id;
  showNotice(
    "The local doxxx bridge isn't installed",
    `<p>Chrome couldn't launch the native host <code>${HOST}</code>${
      reason ? ` (<code>${escapeHtml(reason)}</code>)` : ""
    }. With doxxx installed, run this once in a terminal and then press Rescan:</p>
     <pre>doxxx-bridge install ${escapeHtml(id)}</pre>
     <p>For a browser other than Chrome, add <code>chromium</code>, <code>brave</code>, <code>edge</code> or <code>vivaldi</code> at the end. If the command isn't found, install or update doxxx first: <code>pip install -U doxxx</code>.</p>`
  );
}

async function init() {
  const params = new URLSearchParams(location.search);
  state.options = await loadOptions();

  if (params.get("view") === "history") {
    document.body.classList.add("history-mode");
    await showHistory();
    return;
  }

  const id = params.get("id");
  if (!id) {
    fail("No scan id in the URL. Right-click a selection and choose “Scan … with doxxx”.");
    return;
  }
  const stored = await chrome.storage.session.get(`job:${id}`);
  const job = stored[`job:${id}`];
  if (!job) {
    fail("This scan request expired. Right-click the text again to start a new one.");
    return;
  }
  state.job = job;
  renderHeader();
  startScan();
}

function startScan() {
  state.startedAt = Date.now();
  state.started = true;
  startTimer();
  try {
    const port = chrome.runtime.connectNative(HOST);
    state.port = port;
    port.onMessage.addListener(onMessage);
    port.onDisconnect.addListener(onDisconnect);
    port.postMessage({
      id: state.job.id,
      action: "scan",
      target: state.job.target,
      kind: state.job.kind || "auto",
      options: {
        timeout: Number(state.options.timeout) || DEFAULTS.timeout,
        concurrency: Number(state.options.concurrency) || DEFAULTS.concurrency,
        allow_loud: !!state.options.allowLoud,
        no_nsfw: !!state.options.noNsfw,
        region: state.options.region || "US",
        route: state.options.route,
        phone_names: !!state.options.phoneNames,
      },
    });
    setStatus("", "scanning…");
  } catch (error) {
    fail(`Could not start the local bridge: ${error.message || error}`);
  }
}

function onDisconnect() {
  const error = chrome.runtime.lastError;
  const message = error ? error.message : "";
  state.port = null;
  if (state.done || state.stopped) return;
  if (/not found|failed to start/i.test(message)) {
    hostMissingNotice(message);
    fail("Native host not found.");
  } else if (/forbidden/i.test(message)) {
    hostMissingNotice(message);
    fail("The host manifest doesn't allow this extension ID.");
  } else {
    fail(`The bridge disconnected${message ? `: ${message}` : " unexpectedly"}.`);
  }
}

function addHits(hits) {
  for (const hit of hits || []) {
    const key = `${hit.site_name}|${hit.category}|${hit.url}`;
    if (state.seen.has(key)) continue;
    state.seen.add(key);
    state.hits.push(hit);
  }
}

function onMessage(message) {
  if (message.id && state.job && message.id !== state.job.id) return;
  if (message.truncated) state.truncated = true;
  switch (message.type) {
    case "started":
      // A bridge too old to know about routes would scan from the real IP.
      if ((message.route || "direct") !== state.options.route) {
        fail("This doxxx version can't use the route you chose. Update doxxx and rescan.");
        return;
      }
      state.routeLabel = message.route_label || "direct";
      renderRoute();
      state.kind = message.kind || state.kind;
      state.target = message.target || state.target;
      state.categories = message.categories || [];
      state.totalCats = message.total_categories || state.categories.length;
      state.totalModules = message.total_modules || 0;
      $("target").textContent = state.target;
      updateKindBadge();
      $("statCats").textContent = `0 / ${state.totalCats}`;
      setStatus("", `scanning ${state.totalCats} categories · ${state.totalModules} modules…`);
      break;
    case "progress":
      state.catsDone = message.index || state.catsDone;
      state.scannedModules = message.scanned_modules || state.scannedModules;
      state.skippedModules = message.skipped_modules || state.skippedModules;
      state.errorCount = message.error_count || state.errorCount;
      addHits(message.hits);
      updateStats(message.elapsed);
      renderAll();
      setProgress(state.totalCats ? state.catsDone / state.totalCats : 0);
      break;
    case "names":
      state.names = message.names || [];
      renderNames();
      break;
    case "done":
      if (Array.isArray(message.possible_names)) state.names = message.possible_names;
      renderNames();
      finish(message);
      break;
    case "error":
      fail(message.message || "The bridge reported an error.");
      break;
    default:
      break;
  }
}

function finish(message) {
  state.done = true;
  endScan();
  const summary = message.summary || {};
  if (summary.elapsed != null) $("statElapsed").textContent = `${summary.elapsed}s`;
  setProgress(1);
  setStatus(
    "done",
    `scan complete · ${summary.hit_count ?? state.hits.length} hits · ${
      summary.error_count ?? state.errorCount
    } errors · ${summary.elapsed ?? "?"}s${
      state.skippedModules ? ` · ${state.skippedModules} modules skipped` : ""
    }${state.truncated ? " · some details trimmed to fit Chrome's message limit" : ""}`
  );
  state.errorDetails = message.error_details || [];
  if (state.errorDetails.length) renderErrors();
  if (!state.hits.length) $("empty").hidden = false;

  // Every finished scan lands in the results folder (unless auto-save is off).
  if (state.options.autoSave !== false && !state.autoSaved) {
    state.autoSaved = true;
    saveReports(["html", "txt"]);
  }
}

function updateStats(serverElapsed) {
  $("statHits").textContent = String(state.hits.length);
  $("statCats").textContent = `${state.catsDone} / ${state.totalCats}`;
  $("statModules").textContent = String(state.scannedModules);
  $("statErrors").textContent = String(state.errorCount);
  if (serverElapsed != null) $("statElapsed").textContent = `${serverElapsed}s`;
}

function renderNames() {
  const panel = $("namesPanel");
  const entries = state.names.filter((entry) => entry && entry.name);
  panel.hidden = entries.length === 0;
  if (!entries.length) {
    $("namesList").replaceChildren();
    return;
  }
  $("namesList").replaceChildren(
    ...entries.map((entry) => {
      const chip = document.createElement("span");
      chip.className = `name-chip ${entry.origin === "listing" ? "listing" : ""}`.trim();
      chip.title =
        entry.origin === "listing"
          ? `Unverified: extracted from the ${entry.source} listing page (${entry.url || "no url"})`
          : `Reported by ${entry.source}`;
      const name = document.createElement("span");
      name.textContent = entry.name;
      const source = document.createElement("small");
      source.textContent =
        entry.origin === "listing" ? `${entry.source} · unverified` : entry.source;
      chip.append(name, source);
      return chip;
    })
  );
}

// The bridge sends every error in the count but only the first few hundred in
// detail, so the two numbers can differ.
function errorCountLabel() {
  const listed = state.errorDetails.length;
  const total = Math.max(state.errorCount, listed);
  return total > listed ? `${total}, first ${listed} listed` : String(total);
}

function renderErrors() {
  $("errorBox").hidden = false;
  $("errorSummary").textContent = `Errors: ${errorCountLabel()} (blocked, timed out or unreachable sites)`;
  $("errorList").replaceChildren(
    ...state.errorDetails.map((error) => {
      const li = document.createElement("li");
      li.textContent = `${error.site_name || "unknown"} · ${error.reason || "error"}`;
      return li;
    })
  );
}

function categoryOf(hit) {
  return hit.category || "Other";
}

function filteredHits() {
  const query = state.query.toLowerCase();
  return state.hits.filter((hit) => {
    if (state.activeCategory !== "all" && categoryOf(hit) !== state.activeCategory) return false;
    if (!query) return true;
    const haystack = [
      hit.site_name,
      hit.category,
      hit.url,
      hit.reason,
      ...Object.values(hit.extra || {}),
    ]
      .join(" ")
      .toLowerCase();
    return haystack.includes(query);
  });
}

function renderChips() {
  const counts = new Map();
  for (const hit of state.hits) counts.set(categoryOf(hit), (counts.get(categoryOf(hit)) || 0) + 1);
  const chips = $("chips");
  const entries = [["all", state.hits.length], ...[...counts.entries()].sort((a, b) => b[1] - a[1])];
  chips.replaceChildren(
    ...entries.map(([category, count]) => {
      const button = document.createElement("button");
      button.className = `chip ${state.activeCategory === category ? "active" : ""}`;
      button.textContent = `${category === "all" ? "all" : category} · ${count}`;
      button.addEventListener("click", () => {
        state.activeCategory = category;
        renderAll();
      });
      return button;
    })
  );
}

function avatarFor(hit, siteName) {
  // The browser fetches avatars itself, outside the scan's route: loading one
  // would show the site the address the route is there to hide.
  if (isRouted()) return monogram(siteName);
  const media = hit.media || {};
  const candidate = [media.avatar, media.image, media.photo, ...Object.values(media)].find(webUrl);
  if (candidate) {
    const img = document.createElement("img");
    img.className = "avatar";
    img.src = candidate;
    img.alt = "";
    img.referrerPolicy = "no-referrer";
    img.addEventListener("error", () => img.replaceWith(monogram(siteName)));
    return img;
  }
  return monogram(siteName);
}

function monogram(siteName) {
  const span = document.createElement("span");
  span.className = "monogram";
  span.textContent = (siteName || "?").trim().charAt(0).toUpperCase() || "?";
  return span;
}

function hitCard(hit) {
  const url = webUrl(hit.url);
  const card = document.createElement(url ? "a" : "div");
  card.className = "hit";
  if (url) {
    card.href = url;
    card.target = "_blank";
    card.rel = "noopener noreferrer";
  }

  const siteName = hit.site_name || "unknown";
  const top = document.createElement("div");
  top.className = "hit-top";
  top.append(avatarFor(hit, siteName));

  const title = document.createElement("div");
  title.className = "hit-title";
  const h3 = document.createElement("h3");
  h3.textContent = siteName;
  const cat = document.createElement("span");
  cat.className = "cat";
  cat.textContent = categoryOf(hit);
  title.append(h3, cat);
  top.append(title);

  if (url) {
    const link = document.createElement("span");
    link.className = "hit-link";
    link.textContent = "↗";
    top.append(link);
  }
  card.append(top);

  const extra = Object.entries(hit.extra || {}).filter(
    ([, value]) => value !== "" && value != null && value !== false
  );
  if (extra.length) {
    const dl = document.createElement("dl");
    dl.className = "meta";
    for (const [key, value] of extra.slice(0, 8)) {
      const row = document.createElement("div");
      row.className = "meta-row";
      const dt = document.createElement("dt");
      dt.textContent = key.replace(/_/g, " ");
      const dd = document.createElement("dd");
      dd.textContent = String(value);
      dd.title = String(value);
      row.append(dt, dd);
      dl.append(row);
    }
    card.append(dl);
  }
  return card;
}

function renderHits() {
  const hits = filteredHits();
  $("hitGrid").replaceChildren(...hits.map(hitCard));
  $("empty").hidden = !(state.done && hits.length === 0);
  if (state.done && !state.hits.length) $("empty").textContent = "No hits.";
  else if (state.done && hits.length === 0) $("empty").textContent = "No hits match the filter.";
}

function renderAll() {
  renderChips();
  renderHits();
}

function slug(text) {
  return String(text).replace(/[^a-zA-Z0-9._@+-]+/g, "-").replace(/^-+|-+$/g, "").slice(0, 60) || "target";
}

function stamp() {
  const d = new Date();
  const pad = (n) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}-${pad(d.getHours())}${pad(
    d.getMinutes()
  )}`;
}

// A stopped or broken scan can still be exported; the report has to say so.
function reportStatus() {
  return state.done
    ? "complete"
    : `incomplete: ${state.catsDone} of ${state.totalCats || "?"} categories scanned`;
}

function reportName(extension) {
  return `${state.options.reportFolder}/${stamp()}-${state.kind}-${slug(state.target)}.${extension}`;
}

function legacyDownload(name, content, type) {
  const blob = new Blob([content], { type });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = name;
  document.body.append(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 5000);
}

// Save through chrome.downloads so the file lands in a results subfolder.
// Returns the download id (or null when the API is unavailable).
function saveFile(name, content, type) {
  if (!chrome.downloads) {
    legacyDownload(name.split("/").pop(), content, type);
    return Promise.resolve(null);
  }
  return new Promise((resolve, reject) => {
    const blob = new Blob([content], { type });
    const url = URL.createObjectURL(blob);
    chrome.downloads.download(
      { url, filename: name, conflictAction: "uniquify", saveAs: false },
      (id) => {
        const error = chrome.runtime.lastError;
        setTimeout(() => URL.revokeObjectURL(url), 30000);
        if (error || id == null) reject(new Error(error ? error.message : "download failed"));
        else resolve(id);
      }
    );
  });
}

function reportHtml() {
  const generated = new Date().toLocaleString();
  const rows = state.hits
    .map((hit) => {
      const extra = Object.entries(hit.extra || {})
        .filter(([, v]) => v !== "" && v != null && v !== false)
        .map(([k, v]) => `<dt>${escapeHtml(k)}</dt><dd>${escapeHtml(v)}</dd>`)
        .join("");
      const url = webUrl(hit.url);
      const site = url
        ? `<a href="${escapeHtml(url)}" target="_blank" rel="noopener noreferrer">${escapeHtml(
            hit.site_name
          )}</a>`
        : escapeHtml(hit.site_name);
      return `<tr><td>${site}</td><td>${escapeHtml(hit.category || "")}</td><td>${
        extra ? `<dl>${extra}</dl>` : ""
      }</td></tr>`;
    })
    .join("\n");
  const names = state.names.length
    ? `<h2>Possible names</h2><ul>${state.names
        .map(
          (entry) =>
            `<li>${escapeHtml(entry.name)} · ${escapeHtml(entry.source)}${
              entry.origin === "listing" ? " · unverified listing" : " · label"
            }</li>`
        )
        .join("")}</ul>`
    : "";
  const errors = state.errorDetails.length
    ? `<h2>Errors (${errorCountLabel()})</h2><ul>${state.errorDetails
        .map((e) => `<li>${escapeHtml(e.site_name || "unknown")} · ${escapeHtml(e.reason || "error")}</li>`)
        .join("")}</ul>`
    : "";
  return `<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>doxxx report · ${escapeHtml(state.target)}</title>
<style>
:root{color-scheme:dark}
body{background:#050505;color:#e7ecea;font:14px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",Inter,system-ui,sans-serif;margin:0;padding:40px 24px}
main{max-width:980px;margin:0 auto}
h1{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:24px;margin:0 0 4px;word-break:break-all}
h2{font-size:15px;color:#34d399;margin:28px 0 8px;text-transform:uppercase;letter-spacing:.1em}
.sub{color:#8b9693;font-size:13px;margin-bottom:22px}
.kind{display:inline-block;font-family:ui-monospace,monospace;font-size:11px;text-transform:uppercase;letter-spacing:.1em;color:#34d399;border:1px solid rgba(16,185,129,.4);background:rgba(16,185,129,.08);border-radius:999px;padding:3px 9px;margin-right:8px}
.stats{display:flex;gap:24px;flex-wrap:wrap;border:1px solid #1d2422;background:#0b0d0c;border-radius:10px;padding:14px 18px;margin:20px 0}
.stats b{display:block;font-family:ui-monospace,monospace;font-size:18px}
.stats span{font-size:10px;text-transform:uppercase;letter-spacing:.12em;color:#5f6a67}
table{width:100%;border-collapse:collapse}
td{border-bottom:1px solid #1d2422;padding:10px 8px;vertical-align:top}
td:first-child{font-weight:600;white-space:nowrap}
td:nth-child(2){color:#8b9693;font-family:ui-monospace,monospace;font-size:11px;text-transform:uppercase;white-space:nowrap}
dl{margin:0;display:grid;grid-template-columns:auto 1fr;gap:2px 10px;font-size:12px}
dt{color:#5f6a67;font-family:ui-monospace,monospace}
dd{margin:0;color:#b8c2bf;overflow-wrap:anywhere}
a{color:#34d399}
ul{color:#8b9693;font-family:ui-monospace,monospace;font-size:12px}
footer{margin-top:32px;color:#5f6a67;font-size:11px;font-family:ui-monospace,monospace}
</style></head>
<body><main>
<h1><span class="kind">${escapeHtml(state.kind)}</span>${escapeHtml(state.target)}</h1>
<div class="sub">doxxx OSINT report · ${escapeHtml(reportStatus())} · route ${escapeHtml(state.routeLabel)} · generated ${escapeHtml(generated)}${
    state.job.sourceUrl ? ` · source ${escapeHtml(state.job.sourceUrl)}` : ""
  }</div>
<div class="stats">
  <div><b>${state.hits.length}</b><span>hits</span></div>
  <div><b>${state.scannedModules}</b><span>modules</span></div>
  <div><b>${state.errorCount}</b><span>errors</span></div>
</div>
${names}
<h2>Hits</h2>
${rows ? `<table>${rows}</table>` : "<p>No hits.</p>"}
${errors}
<footer>findings are leads, not verdicts. verify before acting on them. · doxxx · legit{biz} research</footer>
</main></body></html>`;
}

function reportText() {
  const lines = [
    "doxxx OSINT report",
    `target: ${state.target}`,
    `kind: ${state.kind}`,
    `scan: ${reportStatus()}`,
    `route: ${state.routeLabel}`,
  ];
  if (state.job?.sourceUrl) lines.push(`source: ${state.job.sourceUrl}`);
  lines.push(`generated: ${new Date().toISOString()}`);
  lines.push("");
  lines.push(
    `summary: ${state.hits.length} hits · ${state.scannedModules} modules scanned · ${state.errorCount} errors`
  );
  lines.push("");

  if (state.names.length) {
    lines.push("possible names");
    for (const entry of state.names) {
      lines.push(
        `  ${entry.name} · ${entry.source}${
          entry.origin === "listing" ? " · unverified listing" : " · label"
        }`
      );
    }
    lines.push("");
  }

  if (!state.hits.length) lines.push("(no hits)");
  for (const hit of state.hits) {
    lines.push(`[${hit.category || "uncategorized"}] ${hit.site_name || "unknown"}`);
    if (hit.url) lines.push(`  url: ${hit.url}`);
    for (const [key, value] of Object.entries(hit.extra || {})) {
      if (value === "" || value == null || value === false) continue;
      lines.push(`  ${key}: ${String(value).replace(/\s+/g, " ")}`);
    }
    lines.push("");
  }

  if (state.errorDetails.length) {
    lines.push(`errors (${errorCountLabel()})`);
    for (const error of state.errorDetails) {
      lines.push(`  ${error.site_name || "unknown"} · ${error.reason || "error"}`);
    }
  }
  return lines.join("\n") + "\n";
}

function reportJson() {
  return JSON.stringify(
    {
      target: state.target,
      kind: state.kind,
      source_url: state.job?.sourceUrl || "",
      generated: new Date().toISOString(),
      complete: state.done,
      route: state.routeLabel,
      summary: {
        hits: state.hits.length,
        scanned_modules: state.scannedModules,
        skipped_modules: state.skippedModules,
        errors: state.errorCount,
      },
      possible_names: state.names,
      results: state.hits,
      error_details: state.errorDetails,
    },
    null,
    2
  );
}

async function saveReports(formats) {
  const builders = {
    html: ["text/html", reportHtml],
    txt: ["text/plain", reportText],
    json: ["application/json", reportJson],
  };
  const saved = [];
  try {
    for (const format of formats) {
      const [type, build] = builders[format];
      await saveFile(reportName(format), build(), type);
      saved.push(format);
    }
    $("saveNote").textContent = `saved ${saved.join(" + ")} to ${state.options.reportFolder}/`;
    $("saveNote").className = "save-note ok";
  } catch (error) {
    $("saveNote").textContent = `could not save report: ${error.message || error}`;
    $("saveNote").className = "save-note bad";
  }
}

function groupReports(items) {
  const marker = `/${state.options.reportFolder}/`;
  const groups = new Map();
  for (const item of items) {
    const name = item.filename.replace(/\\/g, "/");
    const rel = name.slice(name.lastIndexOf(marker) + marker.length);
    const dot = rel.lastIndexOf(".");
    if (dot < 0) continue;
    const base = rel.slice(0, dot);
    const ext = rel.slice(dot + 1).toLowerCase();
    if (!groups.has(base)) groups.set(base, { base, date: 0, files: {} });
    const group = groups.get(base);
    group.files[ext] = item;
    group.date = Math.max(group.date, item.startTime ? Date.parse(item.startTime) : 0);
  }
  return [...groups.values()].sort((a, b) => b.date - a.date);
}

function openDownload(id) {
  chrome.downloads.open(id, () => {
    const error = chrome.runtime.lastError;
    if (error) $("historyFolder").textContent = `could not open file: ${error.message}`;
  });
}

async function renderHistory() {
  $("historyFolder").textContent = `${state.options.reportFolder}/ in Downloads`;
  const groups = groupReports(await findReports(state.options.reportFolder));
  $("historyEmpty").hidden = groups.length > 0;
  $("historyList").replaceChildren(
    ...groups.map((group) => {
      const row = document.createElement("div");
      row.className = "history-item";

      const name = document.createElement("span");
      name.className = "history-name";
      name.textContent = group.base;
      name.title = group.base;

      const date = document.createElement("span");
      date.className = "history-date";
      date.textContent = group.date ? new Date(group.date).toLocaleString() : "";

      const chips = document.createElement("span");
      chips.className = "file-chips";
      for (const ext of ["html", "txt", "json"]) {
        const item = group.files[ext];
        if (!item) continue;
        const button = document.createElement("button");
        button.className = `file-chip ${ext}`;
        button.textContent = ext;
        button.title = `Open ${item.filename}`;
        button.disabled = item.exists === false;
        button.addEventListener("click", () => openDownload(item.id));
        chips.append(button);
      }
      const reveal = document.createElement("button");
      reveal.className = "file-chip";
      reveal.textContent = "folder";
      reveal.title = "Show in folder";
      reveal.addEventListener("click", () => {
        const item = group.files.html || Object.values(group.files)[0];
        if (item) chrome.downloads.show(item.id);
      });
      chips.append(reveal);

      row.append(name, date, chips);
      return row;
    })
  );
}

async function showHistory() {
  $("historyPanel").hidden = false;
  document.querySelector(".results").hidden = true;
  await renderHistory();
}

function hideHistory() {
  $("historyPanel").hidden = true;
  document.querySelector(".results").hidden = false;
}

function wireActions() {
  $("stopBtn").addEventListener("click", () => {
    state.stopped = true;
    endScan();
    setStatus("stopped", "scan stopped.");
  });
  $("rescanBtn").addEventListener("click", () => location.reload());
  $("saveBtn").addEventListener("click", () => saveReports(["html"]));
  $("txtBtn").addEventListener("click", () => saveReports(["txt"]));
  $("jsonBtn").addEventListener("click", () => saveReports(["json"]));
  $("historyBtn").addEventListener("click", showHistory);
  $("backBtn").addEventListener("click", hideHistory);
  $("refreshHistory").addEventListener("click", renderHistory);
  $("openFolder").addEventListener("click", () => showReportsFolder(state.options.reportFolder));
  $("search").addEventListener("input", (event) => {
    state.query = event.target.value;
    renderHits();
  });
}

document.addEventListener("DOMContentLoaded", () => {
  wireActions();
  init();
});
