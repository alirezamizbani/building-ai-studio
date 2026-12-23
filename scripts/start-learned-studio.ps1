# Prepare the explicitly selected upstream research model in a separate environment.
# Weights are not committed or redistributed. First run downloads CPU dependencies
# and CLIP; review upstream model/data terms before commercial use.
param(
    [string]$ModelRoot = (Join-Path (Split-Path (Split-Path $PSScriptRoot -Parent) -Parent) "Building-AI-Models\Text2Floorplan"),
    [int]$Port = 8769,
    [switch]$SkipSetup
)
$ErrorActionPreference = "Stop"
$Studio = Split-Path $PSScriptRoot -Parent
$Revision = "7c78ace2e587ac246a780abc144defb147b838ed"
$Expected = "11fe79209c433ec189b1d19b8626c20ff7319b71aac79915b54e570e89a3c6cb"
function Assert-Exit([string]$What) {
    if ($LASTEXITCODE -ne 0) { throw "$What failed (exit $LASTEXITCODE)" }
}
$ModelRoot = [IO.Path]::GetFullPath($ModelRoot)
if (-not $SkipSetup) {
    if (-not (Test-Path (Join-Path $ModelRoot ".git"))) {
        if (Test-Path $ModelRoot) { throw "ModelRoot already exists but is not a git checkout. Choose a new directory." }
        New-Item -ItemType Directory -Force (Split-Path $ModelRoot -Parent) | Out-Null
        git clone --no-checkout https://github.com/Poierion/Text2Floorplan.git $ModelRoot
        Assert-Exit "Clone upstream model source"
    }
    git -C $ModelRoot fetch origin $Revision
    Assert-Exit "Fetch pinned model source"
    git -C $ModelRoot switch --detach $Revision
    Assert-Exit "Checkout pinned source"
    $Python = Join-Path $ModelRoot ".venv\Scripts\python.exe"
    if (-not (Test-Path $Python)) {
        uv venv --python 3.14 (Join-Path $ModelRoot ".venv")
        Assert-Exit "Create isolated model environment"
    }
    uv pip install --python $Python --index-url https://download.pytorch.org/whl/cpu torch==2.11.0
    Assert-Exit "Install CPU PyTorch"
    uv pip install --python $Python -r (Join-Path $ModelRoot "requirements.txt")
    Assert-Exit "Install upstream inference dependencies"
    $Checkpoint = Join-Path $ModelRoot "checkpoints\flow_matching_best.pth"
    if (-not (Test-Path $Checkpoint)) {
        New-Item -ItemType Directory -Force (Split-Path $Checkpoint -Parent) | Out-Null
        Write-Host "Downloading the published 193 MB inference checkpoint..."
        $Partial = "$Checkpoint.download"
        Invoke-WebRequest -UseBasicParsing -Uri "https://github.com/Simon777hh/Text2Floorplan/releases/download/v1.1.0/flow_matching_best.pth" -OutFile $Partial
        if ((Get-FileHash $Partial -Algorithm SHA256).Hash.ToLowerInvariant() -ne $Expected) {
            throw "Checkpoint hash mismatch; file will not be executed: $Partial"
        }
        Move-Item -LiteralPath $Partial -Destination $Checkpoint
    }
    if ((Get-FileHash $Checkpoint -Algorithm SHA256).Hash.ToLowerInvariant() -ne $Expected) {
        throw "Checkpoint hash mismatch. No model execution."
    }
    if (-not (Test-Path (Join-Path $ModelRoot "models\clip\model.safetensors"))) {
        Push-Location $ModelRoot
        try {
            & $Python scripts/setup_models.py
            Assert-Exit "Download CLIP text encoder"
        } finally { Pop-Location }
    }
}
# SkipSetup must not accidentally start the old engine if model files are missing.
$Checkpoint = Join-Path $ModelRoot "checkpoints\flow_matching_best.pth"
foreach ($File in @(".venv\Scripts\python.exe", "infer.py", "models\clip\config.json", "models\clip\model.safetensors", "checkpoints\flow_matching_best.pth")) {
    if (-not (Test-Path (Join-Path $ModelRoot $File))) { throw "Required learned model file missing: $File. Run without -SkipSetup." }
}
if ((Get-FileHash $Checkpoint -Algorithm SHA256).Hash.ToLowerInvariant() -ne $Expected) {
    throw "Checkpoint hash mismatch. No model execution."
}
$ActualRevision = (git -C $ModelRoot rev-parse HEAD).Trim()
Assert-Exit "Verify model source revision"
if ($ActualRevision -ne $Revision) { throw "Unexpected model source revision. Run without -SkipSetup." }
$TrackedChanges = git -C $ModelRoot status --porcelain --untracked-files=no
Assert-Exit "Verify tracked model source"
if ($TrackedChanges) { throw "Tracked model source changed. Review manually; nothing was overwritten." }
$env:BUILDING_AI_TEXT2FLOORPLAN = $ModelRoot
# Do not open the browser until its local server responds.
Set-Location $Studio
uv sync --locked --extra plan
Assert-Exit "Prepare Studio environment"
$Python = Join-Path $Studio ".venv\Scripts\python.exe"
Write-Host "Starting Studio. Use http://127.0.0.1:$Port/plan/ after the server prints the URL."
& $Python -u -m gateway.dxf_web_app --plan-studio --port $Port
