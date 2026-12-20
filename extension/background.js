// doxxx extension service worker: owns the right-click menu and hands each
// selection to a results tab. The scan itself runs in the results page so a
// long sweep is never killed by the service worker going idle.

const MENU_ID = "doxxx-scan-selection";

function createMenu() {
  chrome.contextMenus.removeAll(() => {
    chrome.contextMenus.create({
      id: MENU_ID,
      title: 'Scan "%s" with doxxx',
      contexts: ["selection"],
    });
  });
}

chrome.runtime.onInstalled.addListener(createMenu);
chrome.runtime.onStartup.addListener(createMenu);

chrome.contextMenus.onClicked.addListener(async (info) => {
  if (info.menuItemId !== MENU_ID) return;
  const target = (info.selectionText || "").trim();
  if (!target) return;

  const id = crypto.randomUUID();
  const job = {
    id,
    target,
    kind: "auto",
    sourceUrl: info.pageUrl || "",
    createdAt: Date.now(),
  };
  await chrome.storage.session.set({ [`job:${id}`]: job });
  await chrome.tabs.create({
    url: chrome.runtime.getURL(`results.html?id=${encodeURIComponent(id)}`),
  });
});
