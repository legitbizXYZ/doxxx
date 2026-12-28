# sign.ps1 FILE...: sign with Azure Artifact Signing. The workflow logs in to Azure first.
$ErrorActionPreference = 'Stop'
foreach ($name in 'SIGNING_ENDPOINT', 'SIGNING_ACCOUNT', 'SIGNING_PROFILE') {
  if (-not (Get-Item "env:$name" -ErrorAction SilentlyContinue).Value) { throw "$name is not set" }
}
Invoke-ArtifactSigning -Endpoint $env:SIGNING_ENDPOINT -SigningAccountName $env:SIGNING_ACCOUNT `
  -CertificateProfileName $env:SIGNING_PROFILE -Files ($args -join ',') -FileDigest SHA256 `
  -TimestampRfc3161 'http://timestamp.acs.microsoft.com' -TimestampDigest SHA256
foreach ($file in $args) {
  $signature = Get-AuthenticodeSignature $file
  if ($signature.Status -ne 'Valid') { throw "$file is not signed: $($signature.StatusMessage)" }
}
