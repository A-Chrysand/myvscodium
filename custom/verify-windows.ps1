$ErrorActionPreference = 'Stop'

if ($env:MYAPP_VARIANT -notin @('clang', 'js')) {
  throw 'MYAPP_VARIANT must be clang or js'
}

& node (Join-Path $PSScriptRoot 'myapp.cjs') verify
if ($LASTEXITCODE -ne 0) {
  throw 'Packaged application verification failed'
}

$name = "vscodium-$env:MYAPP_VARIANT"
$repoRoot = Split-Path -Parent $PSScriptRoot
$executable = Join-Path $repoRoot "VSCode-win32-x64/$name.exe"
$info = (Get-Item -LiteralPath $executable).VersionInfo
if ($info.FileDescription -cne $name -or $info.ProductName -cne $name) {
  throw "Unexpected executable metadata: $($info.FileDescription) / $($info.ProductName)"
}

Write-Output "Verified Windows process description and product name: $name"
