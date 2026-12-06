param(
    [Parameter(Mandatory = $true)][string]$InstallDir,
    [switch]$Force
)

$ErrorActionPreference = "Stop"
$repo = Split-Path -Parent $PSScriptRoot
$engine = Join-Path $repo "engine\zcode.cjs"
$branding = Join-Path $repo "overlay\resources\branding.json"
$expected = "7bbcdd185fd67df33a57a07a2bc7653c41bd0bd52e1db1af4584100c00884276"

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
Write-Host "Pandora 1.4.4 Alpha applied to $InstallDir"
Write-Host "engine sha256 = $installed"
Write-Host "restart ZCode to load the new engine."
