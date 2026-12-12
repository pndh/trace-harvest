# Sets up a local Docent (backend + worker, no web UI) that judges with an OpenAI-compatible endpoint.
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
if (-not (Get-Command docker -ErrorAction SilentlyContinue)) { throw "Install Docker Desktop first." }
docker info *> $null
if ($LASTEXITCODE -ne 0) { throw "Start Docker Desktop first." }
if (-not (Get-Command git -ErrorAction SilentlyContinue)) { throw "Install Git for Windows first." }
if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
    powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
    New-Item -ItemType File -Force .installed-uv | Out-Null  # uninstall removes uv only if ours
    $env:Path = "$env:USERPROFILE\.local\bin;$env:Path"
}
uv run -q --python 3.12 python setup_docent.py
if ($LASTEXITCODE -ne 0) { throw "Setup failed." }
