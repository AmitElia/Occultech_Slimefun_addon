# Sets up ./run-folia: a Folia test server for the Folia port (docs/folia-port.md).
#  - Folia from PaperMC's Fill API (checksum verified)
#  - SlimeFunCore (the ANO server's Folia rewrite of Slimefun; its addons are built in): -SlimeFunCore <jar> installs
#    that jar into ./libs (Maven compiles against it) and the server; without it, the copy already in ./libs is used.
#    The jar comes from the ANO server panel: it is not public, and ./libs is gitignored.
#  - MythicMobs and BetterModel copied from ./run/plugins
#  - server.properties from the template on port 25567, spigot.yml and Paper's block-update settings from ./run
# Run setup-dev.ps1 first (it fills ./run). Re-run with -Force to re-download Folia.
param(
    [string]$FoliaVersion = "26.2",
    [string]$SlimeFunCore = "",
    [string]$SlimeFunCoreVersion = "26.9.48",
    [int]$Port = 25567,
    [switch]$Force
)

$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"
$root = Split-Path -Parent $PSScriptRoot
$run = Join-Path $root "run"
$folia = Join-Path $root "run-folia"
$plugins = Join-Path $folia "plugins"
New-Item -ItemType Directory -Force $plugins | Out-Null

# --- Folia server ---
$jar = Join-Path $folia "folia.jar"
if ($Force -or -not (Test-Path $jar)) {
    $headers = @{ "User-Agent" = "Occultech-dev-setup" }
    $build = Invoke-RestMethod "https://fill.papermc.io/v3/projects/folia/versions/$FoliaVersion/builds/latest" -Headers $headers
    $dl = $build.downloads."server:default"
    Write-Host "Folia $FoliaVersion build $($build.id) ($($build.channel))"
    Invoke-WebRequest $dl.url -OutFile $jar -Headers $headers
    $actual = (Get-FileHash $jar -Algorithm SHA256).Hash.ToLower()
    if ($actual -ne $dl.checksums.sha256.ToLower()) {
        Remove-Item $jar
        throw "Checksum mismatch for folia.jar"
    }
}

# --- plugins ---
Get-ChildItem $plugins -Filter "*.jar" | Remove-Item
$libDir = Join-Path $root "libs/dev/mrtroxy/SlimeFunCore/$SlimeFunCoreVersion"
$libJar = Join-Path $libDir "SlimeFunCore-$SlimeFunCoreVersion.jar"
if ($SlimeFunCore) {
    New-Item -ItemType Directory -Force $libDir | Out-Null
    Copy-Item $SlimeFunCore $libJar -Force
    @"
<?xml version="1.0" encoding="UTF-8"?>
<project xmlns="http://maven.apache.org/POM/4.0.0">
  <modelVersion>4.0.0</modelVersion>
  <groupId>dev.mrtroxy</groupId>
  <artifactId>SlimeFunCore</artifactId>
  <version>$SlimeFunCoreVersion</version>
</project>
"@ | Set-Content -Encoding utf8 (Join-Path $libDir "SlimeFunCore-$SlimeFunCoreVersion.pom")
}
if (-not (Test-Path $libJar)) {
    throw "No SlimeFunCore jar: pass -SlimeFunCore <path to SlimeFunCore-$SlimeFunCoreVersion.jar>"
}
Copy-Item $libJar (Join-Path $plugins "SlimeFunCore.jar")
Write-Host "Slimefun: SlimeFunCore $SlimeFunCoreVersion"
Get-ChildItem (Join-Path $run "plugins") -Filter "*.jar" |
    Where-Object { $_.Name -like "MythicMobs-*" -or $_.Name -like "bettermodel-*" } |
    ForEach-Object { Copy-Item $_.FullName $plugins; Write-Host "  plugin: $($_.Name)" }

# --- configs (first run only, so manual edits are kept) ---
$props = Join-Path $folia "server.properties"
if (-not (Test-Path $props)) {
    (Get-Content (Join-Path $PSScriptRoot "server-template/server.properties")) -replace '^server-port=.*', "server-port=$Port" |
        Set-Content -Encoding utf8 $props
    if (-not (Select-String -Path $props -Pattern '^server-port=' -Quiet)) { Add-Content $props "server-port=$Port" }
}
foreach ($f in @("spigot.yml", "eula.txt")) {
    $src = Join-Path $run $f
    if ((Test-Path $src) -and -not (Test-Path (Join-Path $folia $f))) { Copy-Item $src $folia }
}
$cfg = Join-Path $folia "config"
if (-not (Test-Path (Join-Path $cfg "paper-global.yml"))) {
    New-Item -ItemType Directory -Force $cfg | Out-Null
    Copy-Item (Join-Path $run "config/paper-global.yml") $cfg
}

Write-Host "Done: $folia (port $Port). Start it with ./scripts/run-server.ps1 -Folia"
