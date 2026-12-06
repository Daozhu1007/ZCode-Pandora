param(
    [Parameter(Mandatory = $true)][string]$InstallDir,
    [switch]$Force
)

$ErrorActionPreference = "Stop"
$repo = Split-Path -Parent $PSScriptRoot
$engine = Join-Path $repo "engine\zcode.cjs"
$branding = Join-Path $repo "overlay\resources\branding.json"
$expected = "47aca882efe422e7620e32e439058201527b81e886ae9782cbfbfb491e1fbdff"

New-Item -ItemType Directory -Force -Path $InstallDir | Out-Null
$glm = Join-Path $InstallDir "resources\glm"
$target = Join-Path $glm "zcode.cjs"

if (-not (Test-Path $target)) {
    throw "not a ZCode install (missing resources\glm\zcode.cjs): $InstallDir"
}

$actual = (Get-FileHash $engine -Algorithm SHA256).Hash.ToLower()
if ($actual -ne $expected) {
    throw "repo engine hash mismatch: $actual"
}

if ((Test-Path $target) -and -not $Force) {
    $stamp = Get-Date -Format "yyyyMMdd-HHmmss"
    Copy-Item $target (Join-Path $glm "zcode.cjs.pre-pandora-$stamp")
}

Copy-Item $engine $target -Force
Copy-Item $branding (Join-Path $InstallDir "resources\branding.json") -Force

$installed = (Get-FileHash $target -Algorithm SHA256).Hash.ToLower()
if ($installed -ne $expected) {
    throw "installed engine hash mismatch: $installed"
}
Write-Host "Pandora 2.0.0 applied to $InstallDir"
Write-Host "engine sha256 = $installed"
Write-Host "restart ZCode to load the new engine."
