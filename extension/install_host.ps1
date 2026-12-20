# For people working from a clone: find doxxx-bridge on PATH or in the repo venv
# and run its installer. With doxxx installed, run the command directly:
#
#   doxxx-bridge install <extension-id> [browser]
$Bridge = (Get-Command doxxx-bridge -ErrorAction SilentlyContinue).Source
if (-not $Bridge) {
    $Bridge = Join-Path $PSScriptRoot "..\.venv\Scripts\doxxx-bridge.exe"
}
if (-not (Test-Path $Bridge)) {
    [Console]::Error.WriteLine("error: doxxx-bridge not found. Install doxxx first: pip install -e . (from the repo root)")
    exit 1
}
& $Bridge install @args
exit $LASTEXITCODE
