$ErrorActionPreference = 'Stop'
$version = '4.5.14'
$toolRoot = 'E:\AI_Train\Blender'
$archiveDir = Join-Path $toolRoot 'downloads'
$archiveName = "blender-$version-windows-x64.zip"
$archivePath = Join-Path $archiveDir $archiveName
$baseUrl = 'https://download.blender.org/release/Blender4.5/'
$manifestPath = Join-Path $archiveDir "blender-$version.sha256"
$statusPath = Join-Path $toolRoot 'setup-status.json'
New-Item -ItemType Directory -Path $toolRoot,$archiveDir -Force | Out-Null

function Write-SetupStatus([string]$state, [string]$detail) {
    [ordered]@{state=$state; detail=$detail; version=$version; archive=$archivePath; updated_at=(Get-Date -Format o)} |
        ConvertTo-Json | Set-Content -LiteralPath $statusPath -Encoding utf8
    Write-Output "$state : $detail"
}

try {
    Write-SetupStatus 'downloading' 'Official portable archive and SHA256 manifest'
    & curl.exe --fail --location --silent --show-error --retry 3 --retry-delay 3 --connect-timeout 20 --max-time 120 --output $manifestPath ($baseUrl + "blender-$version.sha256")
    if ($LASTEXITCODE -ne 0) { throw "Manifest download failed: $LASTEXITCODE" }
    & curl.exe --fail --location --silent --show-error --retry 3 --retry-delay 3 --connect-timeout 20 --max-time 1800 --continue-at - --output $archivePath ($baseUrl + $archiveName)
    if ($LASTEXITCODE -ne 0) { throw "Archive download failed: $LASTEXITCODE" }
    $entry = Get-Content -LiteralPath $manifestPath | Where-Object { $_ -match ([regex]::Escape($archiveName) + '$') } | Select-Object -First 1
    if (-not $entry -or $entry -notmatch '^([a-fA-F0-9]{64})\s') { throw 'No matching SHA256 manifest entry' }
    $expected = $Matches[1].ToLowerInvariant()
    Write-SetupStatus 'verifying' 'Checking SHA256 against official manifest'
    $actual = (Get-FileHash -LiteralPath $archivePath -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($actual -ne $expected) { throw 'SHA256 mismatch; archive retained for inspection, not extracted' }
    $installDir = Join-Path $toolRoot "blender-$version-windows-x64"
    $exe = Join-Path $installDir 'blender.exe'
    if (-not (Test-Path -LiteralPath $exe)) {
        Write-SetupStatus 'extracting' 'Extracting portable Blender'
        Expand-Archive -LiteralPath $archivePath -DestinationPath $toolRoot
    }
    if (-not (Test-Path -LiteralPath $exe)) { throw 'Blender executable missing after extraction' }
    New-Item -ItemType Directory -Force -Path (Join-Path $installDir 'portable') | Out-Null
    Write-SetupStatus 'testing' 'Running Blender version check'
    $versionText = & $exe --background --factory-startup --version 2>&1
    if ($LASTEXITCODE -ne 0) { throw "Blender version check failed: $LASTEXITCODE" }
    $versionText | Set-Content -LiteralPath (Join-Path $toolRoot 'version.txt') -Encoding utf8
    [ordered]@{version=$version; executable=$exe; archive=$archivePath; sha256=$actual; source=($baseUrl+$archiveName); verified=$true} |
        ConvertTo-Json | Set-Content -LiteralPath (Join-Path $toolRoot 'runtime.json') -Encoding utf8
    Write-SetupStatus 'ready' $exe
    Write-Output ($versionText | Select-Object -First 1)
} catch {
    Write-SetupStatus 'failed' $_.Exception.Message
    throw
}
