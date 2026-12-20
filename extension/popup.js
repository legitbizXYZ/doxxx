// Toolbar popup: open the results folder, browse saved reports, or edit settings.

document.addEventListener("DOMContentLoaded", async () => {
  const { reportFolder } = await loadOptions();
  $("folderLabel").textContent = `${reportFolder}/ in Downloads`;

  $("openFolder").addEventListener("click", async () => {
    await showReportsFolder(reportFolder);
    window.close();
  });

  $("viewReports").addEventListener("click", () => {
    chrome.tabs.create({ url: chrome.runtime.getURL("results.html?view=history") });
    window.close();
  });

  $("settings").addEventListener("click", () => {
    chrome.runtime.openOptionsPage();
    window.close();
  });
});
