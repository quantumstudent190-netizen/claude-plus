# Takes Claude+ out again. Your notes stay in .claude-plus unless you add -All.
param([switch]$All)
$ErrorActionPreference = 'Stop'
if (-not $env:CLAUDEPLUS_HOME) { & (Join-Path $PSScriptRoot 'switcher\uninstall.ps1') }
$a = @('uninstall'); if ($All) { $a += '--all' }
python (Join-Path $PSScriptRoot 'logger\setup.py') @a
if ($LASTEXITCODE -ne 0) { throw 'Claude+ was not fully removed (reason above).' }
