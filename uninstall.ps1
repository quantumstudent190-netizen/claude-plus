# Takes Claude+ out again. Run:
#   irm https://raw.githubusercontent.com/quantumstudent190-netizen/claude-plus/main/uninstall.ps1 | iex
# Your notes stay in .claude-plus. To delete them too: python "$env:USERPROFILE\.claude-plus\setup.py" uninstall --all   (instead of this)
param([switch]$All)
$ErrorActionPreference = 'Stop'
$root = if ($env:CLAUDEPLUS_HOME) { $env:CLAUDEPLUS_HOME } else { $env:USERPROFILE }
$a = @('uninstall'); if ($All) { $a += '--all' }
python (Join-Path $root '.claude-plus\setup.py') @a
if ($LASTEXITCODE -ne 0) { throw 'Claude+ was not fully removed (reason above).' }
if (-not $env:CLAUDEPLUS_HOME) { Invoke-Expression (Invoke-RestMethod 'https://raw.githubusercontent.com/quantumstudent190-netizen/claude-plus/main/switcher/uninstall.ps1') }
