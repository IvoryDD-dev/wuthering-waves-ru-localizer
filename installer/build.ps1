# Builds the open-source WuWa RU installer exe with the .NET Framework csc.exe
# (no Visual Studio / SDK required on Windows 10/11).
# Result: dist\WuWa_RU_installer.exe

param(
    [string]$Out = ""
)

$ErrorActionPreference = "Stop"
$here = $PSScriptRoot
if (-not $Out) { $Out = Join-Path $here "..\dist\WuWa_RU_installer.exe" }
$Out = [IO.Path]::GetFullPath($Out)
New-Item -ItemType Directory -Force -Path (Split-Path -Parent $Out) | Out-Null

$cscCandidates = @(
    "$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319\csc.exe",
    "$env:WINDIR\Microsoft.NET\Framework\v4.0.30319\csc.exe"
)
$csc = $cscCandidates | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
if (-not $csc) { throw "csc.exe (.NET Framework 4.x) not found" }

& $csc /nologo /optimize+ /target:exe /platform:anycpu `
    /win32manifest:"$here\app.manifest" /out:"$Out" "$here\Program.cs"
if ($LASTEXITCODE -ne 0) { throw "csc failed: $LASTEXITCODE" }
Write-Host "Built: $Out"
Get-Item -LiteralPath $Out | Select-Object FullName, Length, LastWriteTime | Format-List
