$ErrorActionPreference = 'Stop'

& node (Join-Path $PSScriptRoot 'myapp.cjs') verify
if ($LASTEXITCODE -ne 0) {
  throw 'Packaged application verification failed'
}

# Node has already matched APP_NAME to the selected brand and executable.
$name = $env:APP_NAME
$repoRoot = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$executable = Join-Path $repoRoot "VSCode-win32-x64/$name.exe"
$info = (Get-Item -LiteralPath $executable).VersionInfo
if ($info.FileDescription -cne $name -or $info.ProductName -cne $name) {
  throw "Unexpected executable metadata: $($info.FileDescription) / $($info.ProductName)"
}

Write-Output "Verified Windows process description and product name: $name"
