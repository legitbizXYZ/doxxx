# check-signing.ps1 FOLDER: run the signing scripts with a stand-in for Azure and
# check that the signer is handed every file, as paths that exist.
param([Parameter(Mandatory)][string]$Bundle)
$ErrorActionPreference = 'Stop'
$global:signed = @()
function global:Invoke-ArtifactSigning {
  param($Endpoint, $SigningAccountName, $CertificateProfileName, $Files, $FileDigest, $TimestampRfc3161, $TimestampDigest)
  $global:signed += $Files -split ','
}
function global:Get-AuthenticodeSignature([string]$FilePath) {
  [pscustomobject]@{ Status = if ($global:signed -contains $FilePath) { 'Valid' } else { 'NotSigned' }; StatusMessage = '' }
}
$env:SIGNING_ENDPOINT = $env:SIGNING_ACCOUNT = $env:SIGNING_PROFILE = 'stand-in'

& "$PSScriptRoot\sign-bundle.ps1" $Bundle

$expected = @(Get-ChildItem $Bundle -Recurse -Include *.exe, *.dll, *.pyd).Count
$missing = @($global:signed | Where-Object { -not (Test-Path -LiteralPath $_) })
if ($expected -lt 2 -or $global:signed.Count -ne $expected -or $missing) {
  throw "signer got $($global:signed.Count) of $expected files; not found: $($missing -join '; ')"
}
"ok: $expected files reach the signer"
