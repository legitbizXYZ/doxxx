// doxxx options page: scan defaults plus a live bridge check.

function setSaveStatus(text, kind = "") {
  const el = $("saveStatus");
  el.textContent = text;
  el.className = `status-pill ${kind}`.trim();
}

function setBridgeStatus(text, kind = "") {
  const el = $("bridgeStatus");
  el.textContent = text;
  el.className = `status-pill ${kind}`.trim();
}

async function load() {
  const options = await loadOptions();
  $("timeout").value = options.timeout;
  $("concurrency").value = options.concurrency;
  $("region").value = options.region || "US";
  $("route").value = options.route;
  $("allowLoud").checked = !!options.allowLoud;
  $("noNsfw").checked = !!options.noNsfw;
  $("phoneNames").checked = !!options.phoneNames;
  $("autoSave").checked = options.autoSave !== false;
  $("reportFolder").value = options.reportFolder;
}

async function save() {
  const timeout = Math.min(3600, Math.max(1, Number($("timeout").value) || DEFAULTS.timeout));
  // The bridge rejects fractional concurrency, which would fail every scan.
  const concurrency = Math.min(
    500,
    Math.max(1, Math.round(Number($("concurrency").value)) || DEFAULTS.concurrency)
  );
  const region = ($("region").value || "US").trim().toUpperCase().slice(0, 2) || "US";
  const options = {
    timeout,
    concurrency,
    region,
    route: $("route").value,
    allowLoud: $("allowLoud").checked,
    noNsfw: $("noNsfw").checked,
    phoneNames: $("phoneNames").checked,
    autoSave: $("autoSave").checked,
    reportFolder: cleanFolder($("reportFolder").value),
  };
  await chrome.storage.sync.set(options);
  $("timeout").value = timeout;
  $("concurrency").value = concurrency;
  $("region").value = region;
  $("reportFolder").value = options.reportFolder;
  setSaveStatus("saved", "ok");
  setTimeout(() => setSaveStatus(""), 1800);
}

function engineConnected(pong) {
  setBridgeStatus(`connected · doxxx ${pong.version} · python ${pong.python}`, "ok");
  showEngineUpdate(document.querySelector(".options"), pong.version);
}

async function testBridge() {
  setBridgeStatus("connecting…");
  try {
    engineConnected(await pingEngine());
    document.querySelector(".engine-card")?.remove();
  } catch (error) {
    setBridgeStatus(`failed: ${error.message}`, "bad");
    // A card that is already up keeps checking by itself.
    if (!document.querySelector(".engine-card")) {
      showEngineCard(document.querySelector(".options"), engineProblem(error.message), engineConnected);
    }
  }
}

document.addEventListener("DOMContentLoaded", async () => {
  await load();
  const id = chrome.runtime.id;
  $("extId").textContent = id;
  $("copyId").addEventListener("click", async () => {
    await navigator.clipboard.writeText(id);
    $("copyId").textContent = "copied";
    setTimeout(() => ($("copyId").textContent = "copy"), 1200);
  });
  $("saveBtn").addEventListener("click", save);
  $("testBtn").addEventListener("click", testBridge);
  testBridge();
});
