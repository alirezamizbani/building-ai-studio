$ErrorActionPreference = 'Stop'
$destination = Join-Path $env:RUNNER_TEMP 'آزمون استودیو Windows'
Expand-Archive -LiteralPath 'delivery/Building-AI-Studio-Windows-x64.zip' -DestinationPath $destination
$studio = Join-Path $destination 'Building-AI-Studio'
$info = [Diagnostics.ProcessStartInfo]::new((Join-Path $studio 'BuildingAIStudio.exe'), '--no-browser')
$info.WorkingDirectory = $destination
$info.UseShellExecute = $false
$info.RedirectStandardOutput = $true
$info.RedirectStandardInput = $true
$info.StandardOutputEncoding = [Text.Encoding]::UTF8
$info.Environment['PATH'] = "$env:SystemRoot\System32;$env:SystemRoot"
foreach ($name in 'GEMINI_API_KEY','PYTHONHOME','PYTHONPATH','VIRTUAL_ENV') {
    [void]$info.Environment.Remove($name)
}
$process = [Diagnostics.Process]::Start($info)
try {
    $line = $process.StandardOutput.ReadLineAsync().WaitAsync([TimeSpan]::FromSeconds(30)).GetAwaiter().GetResult()
    if ($line -cnotmatch '^http://127\.0\.0\.1:\d+/studio$') { throw "Unexpected startup URL: $line" }
    $env:STUDIO_URL = $line -replace '/studio$', ''
    $worker = Invoke-WebRequest "$env:STUDIO_URL/cad/assets/mtext-renderer-worker.js" -TimeoutSec 15
    if ($worker.StatusCode -ne 200 -or $worker.RawContentLength -lt 1000) { throw 'CAD worker missing' }
    foreach ($path in '/studio','/studio.js','/studio.css','/cad/viewer.js','/cad/NOTICE.txt') {
        if ((Invoke-WebRequest "$env:STUDIO_URL$path" -TimeoutSec 15).StatusCode -ne 200) {
            throw "Missing bundled resource: $path"
        }
    }
    Write-Host "HTTP 200 from extracted package at $line; CAD worker served."
    $env:PLAYWRIGHT_PATH = Join-Path $env:RUNNER_TEMP 'dxf-browser/node_modules/playwright-core'
    node scripts/dxf-browser-acceptance.cjs
    if ($LASTEXITCODE -ne 0) { throw 'Browser acceptance failed' }
    $process.StandardInput.WriteLine()
    if (!$process.WaitForExit(10000) -or $process.ExitCode -ne 0) { throw 'Studio did not stop cleanly' }
    $socket = [Net.Sockets.TcpClient]::new()
    try {
        try { $socket.Connect('127.0.0.1', ([uri]$line).Port) } catch [Net.Sockets.SocketException] {}
        if ($socket.Connected) { throw 'Studio port is still listening' }
    } finally { $socket.Dispose() }
    Write-Host 'Portable process stopped and released its loopback port.'
} finally {
    if (!$process.HasExited) { $process.Kill() }
    $process.Dispose()
}
