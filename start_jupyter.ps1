$ErrorActionPreference = "Stop"
Set-Location -LiteralPath $PSScriptRoot
$projectPython = Join-Path $PSScriptRoot ".venv/Scripts/python.exe"
if (-not (Test-Path -LiteralPath $projectPython)) {
    throw "Run setup_environment.ps1 first."
}
& $projectPython -m jupyterlab movie_project.ipynb
