$ErrorActionPreference = "Stop"
Set-Location -LiteralPath $PSScriptRoot

if (-not (Test-Path -LiteralPath ".venv/Scripts/python.exe")) {
    python -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw "Python virtual environment creation failed." }
}

$projectPython = Join-Path $PSScriptRoot ".venv/Scripts/python.exe"
& $projectPython -m ensurepip --upgrade
if ($LASTEXITCODE -ne 0) { throw "pip initialization failed." }
& $projectPython -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) { throw "pip upgrade failed." }
if (Test-Path -LiteralPath "requirements.lock.txt") {
    & $projectPython -m pip install -r requirements.lock.txt
    if ($LASTEXITCODE -ne 0) { throw "Locked dependency installation failed." }
} else {
    & $projectPython -m pip install torch --index-url https://download.pytorch.org/whl/cu128
    if ($LASTEXITCODE -ne 0) { throw "PyTorch installation failed." }
    & $projectPython -m pip install -r requirements.txt
    if ($LASTEXITCODE -ne 0) { throw "Project dependency installation failed." }
}
& $projectPython -m ipykernel install --user --name tusul-movies --display-name "Tusul Movies"
if ($LASTEXITCODE -ne 0) { throw "Jupyter kernel registration failed." }
& $projectPython -c "import torch; print('PyTorch', torch.__version__); print('CUDA', torch.cuda.is_available()); print(torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'CPU')"
if ($LASTEXITCODE -ne 0) { throw "Environment verification failed." }
