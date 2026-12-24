param(
    [string]$PakPath = "",
    [string]$GamePaksDir = "",
    [string]$Version = "",
    [string]$ManifestPath = "",
    [string]$ActiveName = "pakchunk0-WindowsNoEditor_10000_P.pak",
    [switch]$SkipGameCheck,
    [switch]$SkipHashCheck
)

$ErrorActionPreference = "Stop"
try { [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12 } catch { }
$Repo = "IvoryDD-dev/wuthering-waves-ru-localizer"
$RawManifest = "https://raw.githubusercontent.com/$Repo/main/manifest.json"

function Test-Admin {
    $p = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
    return $p.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
}

function Find-GamePaks {
    param([string]$Given)
    if (-not [string]::IsNullOrWhiteSpace($Given)) { return $Given }
    $candidates = @(
        $env:WUWA_PAKS_DIR,
        "C:\Program Files\Wuthering Waves\Wuthering Waves Game\Client\Content\Paks",
        "D:\Program Files\Wuthering Waves\Wuthering Waves Game\Client\Content\Paks",
        "C:\Program Files (x86)\Steam\steamapps\common\Wuthering Waves\Wuthering Waves Game\Client\Content\Paks",
        "D:\SteamLibrary\steamapps\common\Wuthering Waves\Wuthering Waves Game\Client\Content\Paks"
    )
    foreach ($cand in $candidates) {
        if ($cand -and (Test-Path -LiteralPath (Join-Path $cand "pakchunk0-WindowsNoEditor.pak"))) { return $cand }
    }
    return $null
}

function Get-GameVersion {
    param([string]$PaksDir)
    $gameRoot = [IO.Path]::GetFullPath((Join-Path $PaksDir "..\..\.."))
    $res = Join-Path $gameRoot "Client\Saved\Resources"
    $vers = @()
    if (Test-Path -LiteralPath $res) {
        Get-ChildItem -LiteralPath $res -Directory -ErrorAction SilentlyContinue | ForEach-Object {
            if ($_.Name -match '^\d+\.\d+\.\d+$') { $vers += $_.Name }
        }
    }
    if ($vers.Count -gt 0) { return ($vers | Sort-Object { [version]$_ } | Select-Object -Last 1) }
    $cfg = Join-Path $gameRoot "launcherDownloadConfig.json"
    if (Test-Path -LiteralPath $cfg) {
        try {
            $j = Get-Content -LiteralPath $cfg -Raw | ConvertFrom-Json
            foreach ($p in $j.bundles.PSObject.Properties) { if ($p.Value.version) { $vers += [string]$p.Value.version } }
            if ($vers.Count -gt 0) { return ($vers | Sort-Object { [version]$_ } | Select-Object -Last 1) }
        } catch { }
    }
    return $null
}

function Get-Manifest {
    param([string]$Path)
    if ($Path -and (Test-Path -LiteralPath $Path)) { return (Get-Content -LiteralPath $Path -Raw -Encoding UTF8 | ConvertFrom-Json) }
    $local = Join-Path $PSScriptRoot "manifest.json"
    if (Test-Path -LiteralPath $local) { return (Get-Content -LiteralPath $local -Raw -Encoding UTF8 | ConvertFrom-Json) }
    Write-Host "Downloading manifest..."
    return (Invoke-WebRequest -Uri $RawManifest -UseBasicParsing).Content | ConvertFrom-Json
}

# Auto-detect game Paks directory when not specified
if ([string]::IsNullOrWhiteSpace($GamePaksDir)) {
    $found = Find-GamePaks -Given ""
    if (-not $found) { throw "Game Paks directory not found. Pass -GamePaksDir '...Client\Content\Paks' manually." }
    $GamePaksDir = $found
    Write-Host "Detected game Paks: $GamePaksDir"
}

# Self-elevate when target is under Program Files and we are not admin
if (-not (Test-Admin) -and $GamePaksDir -like "C:\Program Files\*") {
    Write-Host "Requesting administrator rights..."
    $argList = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $PSCommandPath, '-GamePaksDir', $GamePaksDir, '-ActiveName', $ActiveName)
    if ($PakPath) { $argList += @('-PakPath', $PakPath) }
    if ($Version) { $argList += @('-Version', $Version) }
    if ($ManifestPath) { $argList += @('-ManifestPath', $ManifestPath) }
    if ($SkipGameCheck) { $argList += '-SkipGameCheck' }
    if ($SkipHashCheck) { $argList += '-SkipHashCheck' }
    Start-Process powershell -Verb RunAs -Wait -ArgumentList $argList
    exit $LASTEXITCODE
}

if (-not (Test-Path -LiteralPath $GamePaksDir)) { throw "Game Paks directory not found: $GamePaksDir" }

$running = @(Get-Process -ErrorAction SilentlyContinue | Where-Object { $_.ProcessName -match 'Wuthering|Client-Win64' })
if (-not $SkipGameCheck -and $running.Count -gt 0) { throw "Game is running. Close the game first." }

# --- Resolve the pak ---------------------------------------------------------
$expectedHash = $null
$expectedName = $null
if (-not $PakPath) {
    $manifest = Get-Manifest -Path $ManifestPath
    $gameVersion = if ($Version) { $Version } else { Get-GameVersion -PaksDir $GamePaksDir }
    if (-not $gameVersion) { throw "Could not detect game version. Pass -Version 4.0.0" }
    $names = @($manifest.versions.PSObject.Properties.Name)
    $useVersion = $gameVersion
    if ($names -notcontains $useVersion) {
        $known = ($names -join ", ")
        throw "No pak in manifest for game version $gameVersion. Known versions: $known. Install a specific pak with -Version <known>."
    }
    $entry = $manifest.versions.$useVersion
    $expectedName = [string]$entry.pak
    $expectedHash = [string]$entry.pak_sha256
    $url = ([string]$entry.release_url).TrimEnd('/') + '/' + $expectedName
    $cache = Join-Path $env:TEMP ("wuwa_ru_" + $expectedName)
    if (Test-Path -LiteralPath $cache) {
        $have = (Get-FileHash -LiteralPath $cache -Algorithm SHA256).Hash.ToLower()
        if ($expectedHash -and $have -ne $expectedHash.ToLower()) { Remove-Item -LiteralPath $cache -Force }
    }
    if (-not (Test-Path -LiteralPath $cache)) {
        Write-Host "Downloading pak for game ${useVersion}: $url"
        Invoke-WebRequest -Uri $url -OutFile $cache -UseBasicParsing
    }
    $PakPath = $cache
    Write-Host "Manifest pak: $useVersion ($expectedName)"
}

if (-not (Test-Path -LiteralPath $PakPath)) { throw "Pak file not found: $PakPath" }
$pakHash = (Get-FileHash -LiteralPath $PakPath -Algorithm SHA256).Hash.ToLower()
if ($expectedHash -and -not $SkipHashCheck) {
    if ($pakHash -ne $expectedHash.ToLower()) { throw "SHA-256 mismatch for ${PakPath}: $pakHash != $expectedHash" }
    Write-Host "SHA-256 OK: $pakHash"
}

# --- Install -----------------------------------------------------------------
$stamp = Get-Date -Format "yyyyMMdd-HHmmss"
$dst = Join-Path $GamePaksDir $ActiveName

# Move previous mod paks aside (disabled = ignored by engine, kept as backup)
$oldMods = @()
foreach ($pat in @("pakchunk0-WindowsNoEditor_*_P.pak", "WuWa_RU*.pak", "Russian_*.pak")) {
    $oldMods += @(Get-ChildItem -LiteralPath $GamePaksDir -Filter $pat -File -ErrorAction SilentlyContinue)
}
foreach ($f in ($oldMods | Sort-Object FullName -Unique)) {
    if ($f.Name -ieq $ActiveName -and $f.FullName -ieq $dst) { continue }
    $bak = "$($f.FullName).disabled"
    if (Test-Path -LiteralPath $bak) { $bak = "$($f.FullName).$stamp.disabled" }
    Move-Item -LiteralPath $f.FullName -Destination $bak -Force
    Write-Host "previous mod moved aside: $bak"
}
# ActiveName from a previous install (may exist even if it matched the pattern above; ensure it is moved too)
$existing = Join-Path $GamePaksDir $ActiveName
if (Test-Path -LiteralPath $existing) {
    $bak = "$existing.disabled"
    if (Test-Path -LiteralPath $bak) { $bak = "$existing.$stamp.disabled" }
    Move-Item -LiteralPath $existing -Destination $bak -Force
    Write-Host "previous mod moved aside: $bak"
}

Copy-Item -LiteralPath $PakPath -Destination $dst -Force
$h1 = (Get-FileHash -LiteralPath $PakPath -Algorithm SHA256).Hash
$h2 = (Get-FileHash -LiteralPath $dst -Algorithm SHA256).Hash
if ($h1 -ne $h2) { throw "Hash mismatch after copy: $h1 vs $h2" }

Write-Host "OK installed: $dst"
Write-Host "sha256: $($h2.ToLower())"
Write-Host "Launch the game to play in Russian. Uninstall: .\uninstall.ps1"
