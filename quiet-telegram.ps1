$ErrorActionPreference = 'Stop'
$python = Join-Path $PSScriptRoot '.local/runtime/hermes-agent/venv/Scripts/python.exe'
if (-not (Test-Path -LiteralPath $python)) { throw 'Finish onboarding first. Quiet Telegram settings are automatic for new installs.' }
& $python (Join-Path $PSScriptRoot 'runtime/quiet_telegram.py')
if ($LASTEXITCODE -ne 0) { throw 'Quiet Telegram configuration was not applied.' }
