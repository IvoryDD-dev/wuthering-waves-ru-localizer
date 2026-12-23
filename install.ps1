param(
    [string]$PakPath = (Join-Path $PSScriptRoot "WuWa_RU_gpt-4.1-mini_3.8.15_P.pak"),
    [string]$GamePaksDir = "",
    [string]$ActiveName = "pakchunk0-WindowsNoEditor_10000_P.pak",
    [switch]$SkipGameCheck
)

$ErrorActionPreference = "Stop"

function Test-Admin {
    $p = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
    return $p.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
}

# Auto-detect game Paks directory when not specified
if ([string]::IsNullOrWhiteSpace($GamePaksDir)) {
    $candidates = @(
        $env:WUWA_PAKS_DIR,
        "C:\Program Files\Wuthering Waves\Wuthering Waves Game\Client\Content\Paks",
        "D:\Program Files\Wuthering Waves\Wuthering Waves Game\Client\Content\Paks",
        "C:\Program Files (x86)\Steam\steamapps\common\Wuthering Waves\Wuthering Waves Game\Client\Content\Paks",
        "D:\SteamLibrary\steamapps\common\Wuthering Waves\Wuthering Waves Game\Client\Content\Paks"
    )
    $found = $null
    foreach ($cand in $candidates) {
        if ($cand -and (Test-Path -LiteralPath (Join-Path $cand "pakchunk0-WindowsNoEditor.pak"))) { $found = $cand; break }
    }
    if (-not $found) { throw "Game Paks directory not found. Pass -GamePaksDir '...Client\Content\Paks' manually." }
    $GamePaksDir = $found
    Write-Host "Detected game Paks: $GamePaksDir"
}

# Self-elevate when target is under Program Files and we are not admin
if (-not (Test-Admin) -and $GamePaksDir -like "C:\Program Files\*") {
    Write-Host "Requesting administrator rights..."
    $argList = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $PSCommandPath,
        '-PakPath', $PakPath, '-GamePaksDir', $GamePaksDir, '-ActiveName', $ActiveName)
    if ($SkipGameCheck) { $argList += '-SkipGameCheck' }
    Start-Process powershell -Verb RunAs -Wait -ArgumentList $argList
    exit $LASTEXITCODE
}

if (-not (Test-Path -LiteralPath $PakPath)) {
    $url = "https://github.com/IvoryDD-dev/wuthering-waves-ru-localizer/releases/latest/download/WuWa_RU_gpt-4.1-mini_3.8.15_P.pak"
    Write-Host "Pak not found locally, downloading from release..."
    Invoke-WebRequest -Uri $url -OutFile $PakPath -UseBasicParsing
    Write-Host "downloaded: $PakPath"
}
if (-not (Test-Path -LiteralPath $PakPath)) { throw "Pak file not found: $PakPath" }
if (-not (Test-Path -LiteralPath $GamePaksDir)) { throw "Game Paks directory not found: $GamePaksDir" }

$running = @(Get-Process -ErrorAction SilentlyContinue | Where-Object { $_.ProcessName -match 'Wuthering|Client-Win64' })
if (-not $SkipGameCheck -and $running.Count -gt 0) { throw "Game is running. Close the game first." }

$stamp = Get-Date -Format "yyyyMMdd-HHmmss"
$dst = Join-Path $GamePaksDir $ActiveName

# Move previous mod paks aside (disabled = ignored by engine, kept as backup)
foreach ($oldName in @($ActiveName, "Russian_3.8.15_P.pak", "WuWa_RU_gpt-4.1-mini_3.8.15_P.pak")) {
    $oldPath = Join-Path $GamePaksDir $oldName
    if (Test-Path -LiteralPath $oldPath) {
        $bak = "$oldPath.disabled"
        if (Test-Path -LiteralPath $bak) { $bak = "$oldPath.$stamp.disabled" }
        Move-Item -LiteralPath $oldPath -Destination $bak -Force
        Write-Host "previous mod moved aside: $bak"
    }
}

Copy-Item -LiteralPath $PakPath -Destination $dst -Force
$h1 = (Get-FileHash -LiteralPath $PakPath -Algorithm SHA256).Hash
$h2 = (Get-FileHash -LiteralPath $dst -Algorithm SHA256).Hash
if ($h1 -ne $h2) { throw "Hash mismatch after copy: $h1 vs $h2" }

Write-Host "OK installed: $dst"
Write-Host "sha256: $h2"
Write-Host "Launch the game to play in Russian. Uninstall: .\uninstall.ps1"
