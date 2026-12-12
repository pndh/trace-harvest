# Upload local agent sessions to the local Docent, then rank them. Extra args go to harvest.py (e.g. --limit 30).
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
$env:Path = "$env:USERPROFILE\.local\bin;$env:Path"
$env:DOCENT_SERVER_URL = "http://localhost:8888"
$env:DOCENT_WEB_URL = "http://localhost:3000"
$env:DOCENT_API_KEY = (Get-Content .docent-key -Raw).Trim()
uv run -q --python 3.12 --with ./docent/docent --with requests python harvest.py @args
if ($LASTEXITCODE -ne 0) { throw "Harvest failed." }
uv run -q --python 3.12 --with requests python rank.py
