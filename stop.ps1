$ErrorActionPreference = 'Stop'
$python = Join-Path $PSScriptRoot '.local\runtime\hermes-agent\venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $python)) { throw 'No local Hermes installation found.' }
& $python (Join-Path $PSScriptRoot 'runtime\manage.py') stop
if ($LASTEXITCODE -ne 0) { throw 'Could not stop the selected student gateway.' }
