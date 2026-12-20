// Shared by the popup, options and results pages: scan defaults, the results
// folder name, and the lookup of saved reports in the download history.

const HOST = "com.doxxx.bridge";
const DEFAULTS = {
  timeout: 15,
  concurrency: 60,
  allowLoud: false,
  noNsfw: false,
  region: "US",
  route: "direct",
  phoneNames: false,
  autoSave: true,
  reportFolder: "doxxx-results",
};

const $ = (id) => document.getElementById(id);

// chrome.downloads rejects absolute paths and "." / ".." segments, so every
// page has to agree on one cleaned-up relative folder.
function cleanFolder(raw) {
  const segments = String(raw || "")
    .replace(/[<>:"|?*~\u0000-\u001f]/g, "")
    .split(/[\\/]+/)
    .map((segment) => segment.trim().replace(/^\.+|\.+$/g, "").trim())
    .filter(Boolean);
  return segments.join("/") || DEFAULTS.reportFolder;
}

async function loadOptions() {
  const options = { ...DEFAULTS, ...(await chrome.storage.sync.get(DEFAULTS)) };
  options.reportFolder = cleanFolder(options.reportFolder);
  return options;
}

// Saved reports, newest first. The filter runs inside chrome.downloads, so
// unrelated downloads never push reports past the limit.
async function findReports(folder) {
  const path = folder
    .split("/")
    .map((segment) => segment.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"))
    .join("[\\\\/]");
  return chrome.downloads.search({
    filenameRegex: `[\\\\/]${path}[\\\\/][^\\\\/]+\\.(html|txt|json)$`,
    orderBy: ["-startTime"],
    limit: 500,
  });
}

async function showReportsFolder(folder) {
  const saved = (await findReports(folder)).find((item) => item.exists !== false);
  // show() reveals a file in its folder; with nothing saved yet, fall back to
  // the Downloads directory.
  if (saved) chrome.downloads.show(saved.id);
  else chrome.downloads.showDefaultFolder();
}
