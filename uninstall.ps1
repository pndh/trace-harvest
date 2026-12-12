# Removes what install added (see uninstall.py), then uv if install put it there.
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
$env:Path = "$env:USERPROFILE\.local\bin;$env:Path"
uv run -q --python 3.12 python uninstall.py
if ($LASTEXITCODE -ne 0) { throw "Uninstall failed." }
if (Test-Path .installed-uv) {
    uv cache clean -q
    $pyDir = uv python dir
    Remove-Item -Recurse -Force $pyDir -ErrorAction SilentlyContinue
    Remove-Item -Force "$env:USERPROFILE\.local\bin\uv.exe", "$env:USERPROFILE\.local\bin\uvx.exe", "$env:USERPROFILE\.local\bin\uvw.exe" -ErrorAction SilentlyContinue
    Remove-Item -Force .installed-uv
    Write-Output "removed uv (install added it)"
}
