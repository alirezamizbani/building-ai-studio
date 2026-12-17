# Install the pinned GNU LibreDWG reader locally for this Studio checkout.
# Downloads only on explicit invocation. No admin, PATH edits, or AutoCAD changes.
$ErrorActionPreference = 'Stop'
if (-not [Environment]::Is64BitOperatingSystem) { throw 'Windows x64 is required.' }
$root = Split-Path -Parent $PSScriptRoot
$tools = Join-Path $root '.local-tools'
$target = Join-Path $tools 'libredwg-0.15'
if (Test-Path $target) {
    $readers = @(Get-ChildItem $target -Recurse -File -Filter 'dwg2dxf.exe')
    if ($readers.Count -eq 1) { Write-Output 'DWG reader is already installed.'; return }
    throw "Existing incomplete installation at $target. Inspect it before retrying."
}
New-Item $tools -ItemType Directory -Force | Out-Null
$stage = Join-Path $tools ('install-' + [guid]::NewGuid().ToString('N'))
New-Item $stage -ItemType Directory | Out-Null
try {
    $zip = Join-Path $stage 'libredwg.zip'
    $expected = 'd1470a554df855d6adc6423e6e6dc564ff1ac64506d552c34816ce6b454e23da'
    Invoke-WebRequest -UseBasicParsing -Uri 'https://github.com/LibreDWG/libredwg/releases/download/0.15/libredwg-0.15-win64.zip' -OutFile $zip
    if ((Get-FileHash $zip -Algorithm SHA256).Hash.ToLowerInvariant() -ne $expected) {
        throw 'LibreDWG package checksum mismatch.'
    }
    $expanded = Join-Path $stage 'expanded'
    Expand-Archive -LiteralPath $zip -DestinationPath $expanded
    $readers = @(Get-ChildItem $expanded -Recurse -File -Filter 'dwg2dxf.exe')
    if ($readers.Count -ne 1) { throw 'Expected exactly one DWG reader executable.' }
    & $readers[0].FullName --version
    if ($LASTEXITCODE -ne 0) { throw 'DWG reader could not start.' }
    Move-Item -LiteralPath $expanded -Destination $target
    Write-Output 'DWG reader installed. Restart Building AI Studio.'
} finally {
    Remove-Item -LiteralPath $stage -Recurse -Force
}
