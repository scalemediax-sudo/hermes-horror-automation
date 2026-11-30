$ErrorActionPreference = 'Stop'
$python = Join-Path $PSScriptRoot '.local/runtime/hermes-agent/venv/Scripts/python.exe'
if (-not (Test-Path -LiteralPath $python)) { throw 'Finish onboarding first.' }
& $python (Join-Path $PSScriptRoot 'runtime/apply_recovery.py')
if ($LASTEXITCODE -ne 0) { throw 'Recovery settings were not applied completely. Check the reported error.' }
