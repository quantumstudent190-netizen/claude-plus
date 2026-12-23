# Claude+ installer. Run:
#   irm https://raw.githubusercontent.com/quantumstudent190-netizen/claude-plus/main/install.ps1 | iex
$ErrorActionPreference = 'Stop'
$src = if ($PSScriptRoot -and (Test-Path (Join-Path $PSScriptRoot 'logger'))) { $PSScriptRoot } else {
  $tmp = Join-Path $env:TEMP ('claudeplus-' + [guid]::NewGuid()); New-Item -ItemType Directory $tmp | Out-Null
  Invoke-WebRequest 'https://github.com/quantumstudent190-netizen/claude-plus/archive/refs/heads/main.zip' -OutFile "$tmp\s.zip"
  Expand-Archive "$tmp\s.zip" $tmp; (Get-ChildItem $tmp -Directory | Select-Object -First 1).FullName }
# CLAUDEPLUS_HOME (tests): install into that folder instead, and leave the switcher, Startup and running programs alone
if (-not $env:CLAUDEPLUS_HOME) {
  Write-Host 'Claude+: installing the account switcher...' -ForegroundColor Cyan
  if (Get-Command python -EA SilentlyContinue) { python (Join-Path $src 'logger\setup.py') remember }   # your settings file, before anything is added
  & (Join-Path $src 'switcher\install.ps1') }
Write-Host 'Claude+: installing into its own folder, .claude-plus...' -ForegroundColor Cyan
python (Join-Path $src 'logger\setup.py') install
if ($LASTEXITCODE -ne 0) { throw 'Claude+ was not switched on (reason above).' }
