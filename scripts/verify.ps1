param(
    [Parameter(Mandatory = $true)][string]$InstallDir
)

$ErrorActionPreference = "Stop"
$repo = Split-Path -Parent $PSScriptRoot
$sums = Join-Path $repo "engine\SHA256SUMS"
$target = Join-Path $InstallDir "resources\glm\zcode.cjs"

if (-not (Test-Path $target)) {
    throw "missing installed engine: $target"
}

$expected = "47aca882efe422e7620e32e439058201527b81e886ae9782cbfbfb491e1fbdff"
$actual = (Get-FileHash $target -Algorithm SHA256).Hash.ToLower()

if ($actual -eq $expected) {
    Write-Host "OK  engine matches Pandora 2.0.0 ($actual)"
    exit 0
}

$vendor = "0de95ddd65d7712a3beeccc8ee6de53ea0ce96338eb427e52b2717ba2f3afe19"
if ($actual -eq $vendor) {
    Write-Host "VENDOR  engine is the stock v4.0.0 engine; Pandora is not applied"
    exit 1
}

Write-Host "MISMATCH  installed engine $actual is neither Pandora 1.4.4 nor the vendor engine"
exit 2
