# sign-bundle.ps1 FOLDER: sign every program and library that has no signature yet.
param([Parameter(Mandatory)][string]$Bundle)
$ErrorActionPreference = 'Stop'
$files = @(Get-ChildItem $Bundle -Recurse -Include *.exe, *.dll, *.pyd |
  Where-Object { (Get-AuthenticodeSignature $_.FullName).Status -eq 'NotSigned' } |
  ForEach-Object FullName)
# @files passes one argument per file; @(...) would pass a single nested array.
if ($files) { & "$PSScriptRoot\sign.ps1" @files }
