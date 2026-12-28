# check.ps1 INSTALLER VERSION: install for the current user, use it, upgrade, uninstall.
# For CI runners: it replaces this account's bridge registration.
param([Parameter(Mandatory)][string]$Installer, [Parameter(Mandatory)][string]$Version)
$ErrorActionPreference = 'Stop'
if ($env:CI -ne 'true') { throw "runs only on CI: it changes this account's browser setup" }

$engine = "$env:LOCALAPPDATA\Programs\doxxx"
$key = 'HKCU:\Software\Google\Chrome\NativeMessagingHosts\com.doxxx.bridge'
$keep = "$env:USERPROFILE\.config\doxxx\keep"
New-Item -Force -ItemType File $keep | Out-Null

function Invoke-Quiet([string]$Program) {
  $run = Start-Process $Program -ArgumentList '/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART' -Wait -PassThru
  if ($run.ExitCode) { throw "$Program exited with $($run.ExitCode)" }
}

Invoke-Quiet $Installer
$manifest = (Get-Item $key).GetValue('')
$path = (Get-Content -Raw $manifest | ConvertFrom-Json).path
if ($path -ne "$engine\doxxx-bridge.cmd") { throw "manifest points to $path" }
python "$PSScriptRoot\..\smoke.py" "$engine\doxxx-bridge.cmd" --version $Version
if ($LASTEXITCODE) { throw 'smoke test failed' }

New-Item "$engine\python\stale" | Out-Null
Invoke-Quiet $Installer
if (Test-Path "$engine\python\stale") { throw 'upgrade left old files' }

Invoke-Quiet "$engine\unins000.exe"
# The uninstaller finishes from a temporary copy of itself.
for ($i = 0; $i -lt 30 -and (Test-Path $engine); $i++) { Start-Sleep 1 }
foreach ($gone in $key, $engine, $manifest) { if (Test-Path $gone) { throw "uninstall left $gone" } }
if (-not (Test-Path $keep)) { throw 'uninstall removed settings' }
'ok: install, upgrade and uninstall'
