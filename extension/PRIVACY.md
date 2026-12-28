# doxxx extension privacy policy

applies to: the doxxx browser extension for Chrome, Chromium, Brave, Edge and Vivaldi.
effective: 2026-12-28. contact: research@legitbiz.xyz.

## the short version

the developer of the doxxx browser extension does not collect, receive, sell or
share any personal data. the extension runs no analytics, advertising or tracking.

## what the extension does with your data

when you right-click a selection and start a scan, the selected text is passed to
the local `doxxx-bridge` process installed on your own computer. to perform the
scan you asked for, that process sends the username, email address or phone
number to the third-party websites it checks, from your own internet connection,
or through tor or your own proxies if you select them. those websites handle the
request under their own privacy policies. profile images in the results are
loaded from the websites that host them (off when using tor or proxies). the url
of the page you were on is stored only in your report.

## what is stored, and where

- settings: chrome's synced storage (`chrome.storage.sync`).
- the pending scan job: session storage (`chrome.storage.session`). it disappears
  when the browser closes.
- saved reports (html, txt, json): your downloads folder (`doxxx-results/` by
  default), on your own disk.
- nothing is sent to the developer, because there is no server to send it to.

## downloading the engine

the scanner is a separate download. the extension links to it on GitHub and downloads nothing
itself. if you click the link, GitHub handles that request under its own privacy policy. checking
whether the engine is installed or out of date happens on your computer.

## permissions, and why

- `contextMenus`: adds the single right-click item "scan ... with doxxx". it is
  the only entry point for a scan.
- `nativeMessaging`: talks to the doxxx engine through the local
  `com.doxxx.bridge` host over stdio. there is no remote backend.
- `storage`: keeps scan settings and the pending scan job on your device.
- `downloads`, `downloads.open`: writes finished reports to your downloads folder
  and opens them when you click one in the history view.

## what we never do

- no collection of personal data.
- no sale, sharing or transfer of data to third parties.
- no analytics, no advertising, no tracking.
- no remote code: every script ships in the extension package.

## third-party websites

a scan is a series of requests to public websites, made on your behalf and at
your direction. those sites see the request (including your ip address, or the
exit node's if you route through tor or a proxy) and handle it under their own
privacy policies. doxxx does not control them and does not receive anything they
record.

## changes

if this policy changes, the updated version is published at this url and in the
doxxx repository (`extension/PRIVACY.md`).

## contact

research@legitbiz.xyz
legit{biz} research: https://research.legitbiz.xyz
