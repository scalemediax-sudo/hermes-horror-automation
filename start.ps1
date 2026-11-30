$ErrorActionPreference = 'Stop'
$python = Join-Path $PSScriptRoot '.local\runtime\hermes-agent\venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $python)) { throw 'Say onboarding in your coding agent or run .\onboard.ps1 first.' }
& $python (Join-Path $PSScriptRoot 'runtime\manage.py') start
if ($LASTEXITCODE -ne 0) { throw 'Hermes did not become ready. Check the printed health report.' }
