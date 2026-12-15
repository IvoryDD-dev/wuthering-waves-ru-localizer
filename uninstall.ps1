param(
    [string]$GamePaksDir = "C:\Program Files\Wuthering Waves\Wuthering Waves Game\Client\Content\Paks",
    [string]$ActiveName = "pakchunk0-WindowsNoEditor_10000_P.pak",
    [switch]$SkipGameCheck
)

$ErrorActionPreference = "Stop"

function Test-Admin {
    $p = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
    return $p.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
}

if (-not (Test-Admin) -and $GamePaksDir -like "C:\Program Files\*") {
    Write-Host "Requesting administrator rights..."
    $argList = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $PSCommandPath,
        '-GamePaksDir', $GamePaksDir, '-ActiveName', $ActiveName)
    if ($SkipGameCheck) { $argList += '-SkipGameCheck' }
    Start-Process powershell -Verb RunAs -Wait -ArgumentList $argList
    exit $LASTEXITCODE
}

if (-not (Test-Path -LiteralPath $GamePaksDir)) { throw "Game Paks directory not found: $GamePaksDir" }

$running = @(Get-Process -ErrorAction SilentlyContinue | Where-Object { $_.ProcessName -match 'Wuthering|Client-Win64' })
if (-not $SkipGameCheck -and $running.Count -gt 0) { throw "Game is running. Close the game first." }

$active = Join-Path $GamePaksDir $ActiveName
if (-not (Test-Path -LiteralPath $active)) {
    Write-Host "Nothing to uninstall: $ActiveName not found."
    exit 0
}

$stamp = Get-Date -Format "yyyyMMdd-HHmmss"
$bak = "$active.disabled"
if (Test-Path -LiteralPath $bak) { $bak = "$active.$stamp.disabled" }
Move-Item -LiteralPath $active -Destination $bak -Force
Write-Host "Uninstalled (moved aside): $bak"
Write-Host "Game will use original English text now."
