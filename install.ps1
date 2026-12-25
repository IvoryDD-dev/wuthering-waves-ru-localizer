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

function Get-LoaderFiles {
    param($Loader, [string]$ReleaseUrl)
    $list = @()
    if (-not $Loader) { return $list }
    foreach ($key in @('winmm', 'sig')) {
        $spec = $Loader.$key
        if (-not $spec) { continue }
        $asset = [string]$spec.asset
        $sha = ([string]$spec.sha256).ToLower()
        $local = Join-Path $PSScriptRoot $asset
        $okLocal = $false
        if (Test-Path -LiteralPath $local) {
            $h = (Get-FileHash -LiteralPath $local -Algorithm SHA256).Hash.ToLower()
            if (-not $sha -or $h -eq $sha) { $okLocal = $true }
        }
        if (-not $okLocal) {
            $cache = Join-Path $env:TEMP ("wuwa_ru_" + $asset)
            if (Test-Path -LiteralPath $cache) {
                $h = (Get-FileHash -LiteralPath $cache -Algorithm SHA256).Hash.ToLower()
                if ($sha -and $h -ne $sha) { Remove-Item -LiteralPath $cache -Force }
            }
            if (-not (Test-Path -LiteralPath $cache)) {
                if (-not $ReleaseUrl) { throw "Cannot download loader file ${asset}: no release URL" }
                $url = $ReleaseUrl + '/' + $asset
                Write-Host "Downloading loader file: $url"
                Invoke-WebRequest -Uri $url -OutFile $cache -UseBasicParsing
            }
            $local = $cache
        }
        $list += [pscustomobject]@{ Name = $asset; Path = $local; Sha256 = $sha }
    }
    return $list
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

# --- Resolve manifest, pak and loader ---------------------------------------
$manifest = $null
try {
    $manifest = Get-Manifest -Path $ManifestPath
} catch {
    if (-not $PakPath) { throw }
    Write-Host "WARNING: manifest unavailable, loader will not be installed: $($_.Exception.Message)"
}

$entry = $null
$expectedHash = $null
$expectedName = $null
$releaseUrl = $null
$useVersion = $Version
if ($manifest) {
    if (-not $useVersion) { $useVersion = Get-GameVersion -PaksDir $GamePaksDir }
    if ($useVersion) {
        $names = @($manifest.versions.PSObject.Properties.Name)
        if ($names -contains $useVersion) { $entry = $manifest.versions.$useVersion }
    }
    if ($entry) { $releaseUrl = ([string]$entry.release_url).TrimEnd('/') }
}

if (-not $PakPath) {
    if (-not $manifest) { throw "Manifest is required to resolve the pak." }
    if (-not $useVersion) { throw "Could not detect game version. Pass -Version 4.0.0" }
    if (-not $entry) {
        $known = (@($manifest.versions.PSObject.Properties.Name) -join ", ")
        throw "No pak in manifest for game version $useVersion. Known versions: $known. Install a specific pak with -Version <known>."
    }
    $expectedName = [string]$entry.pak
    $expectedHash = [string]$entry.pak_sha256
    $url = $releaseUrl + '/' + $expectedName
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

$loaderFiles = @()
if ($entry -and $entry.loader) {
    $loaderFiles = @(Get-LoaderFiles -Loader $entry.loader -ReleaseUrl $releaseUrl)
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

# --- Install loader (pak signature-check bypass) -----------------------------
if ($loaderFiles.Count -gt 0) {
    $win64 = [IO.Path]::GetFullPath((Join-Path $GamePaksDir "..\..\Binaries\Win64"))
    if (-not (Test-Path -LiteralPath $win64)) { throw "Game Win64 directory not found: $win64" }
    foreach ($lf in $loaderFiles) {
        if ($lf.Sha256 -and -not $SkipHashCheck) {
            $have = (Get-FileHash -LiteralPath $lf.Path -Algorithm SHA256).Hash.ToLower()
            if ($have -ne $lf.Sha256) { throw "SHA-256 mismatch for loader $($lf.Name): $have != $($lf.Sha256)" }
        }
        $target = Join-Path $win64 $lf.Name
        if (Test-Path -LiteralPath $target) {
            $same = $false
            if ($lf.Sha256) {
                $same = ((Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash.ToLower() -eq $lf.Sha256)
            }
            if (-not $same) {
                $bak = "$target.disabled"
                if (Test-Path -LiteralPath $bak) { $bak = "$target.$stamp.disabled" }
                Move-Item -LiteralPath $target -Destination $bak -Force
                Write-Host "existing $($lf.Name) moved aside: $bak"
            }
        }
        Copy-Item -LiteralPath $lf.Path -Destination $target -Force
        $hc1 = (Get-FileHash -LiteralPath $lf.Path -Algorithm SHA256).Hash
        $hc2 = (Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash
        if ($hc1 -ne $hc2) { throw "Hash mismatch after copying $($lf.Name): $hc1 vs $hc2" }
        Write-Host "OK installed loader: $target"
        Write-Host "sha256: $($hc2.ToLower())"
    }
    Write-Host "Pak signature-check bypass installed (winmm.dll + wuwa_ru_sig.dll)."
} elseif ($entry) {
    Write-Host "NOTE: manifest entry has no loader; pak signature bypass was not installed."
}

Write-Host "Launch the game to play in Russian. Uninstall: .\uninstall.ps1"
