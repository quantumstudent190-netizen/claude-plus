# Claude+ installer: account switcher + logger. Run:
#   irm https://raw.githubusercontent.com/quantumstudent190-netizen/claude-plus/main/install.ps1 | iex
$ErrorActionPreference = 'Stop'
$src = if ($PSScriptRoot -and (Test-Path (Join-Path $PSScriptRoot 'logger'))) { $PSScriptRoot } else {
  $tmp = Join-Path $env:TEMP ('claudeplus-' + [guid]::NewGuid()); New-Item -ItemType Directory $tmp | Out-Null
  Invoke-WebRequest 'https://github.com/quantumstudent190-netizen/claude-plus/archive/refs/heads/main.zip' -OutFile "$tmp\s.zip"
  Expand-Archive "$tmp\s.zip" $tmp; (Get-ChildItem $tmp -Directory | Select-Object -First 1).FullName }
# CLAUDEPLUS_HOME (tests): install into that folder instead, and leave the switcher, Startup and running programs alone
$root = if ($env:CLAUDEPLUS_HOME) { $env:CLAUDEPLUS_HOME } else { $env:USERPROFILE }
if (-not $env:CLAUDEPLUS_HOME) {
  Write-Host 'Claude+: installing the account switcher...' -ForegroundColor Cyan
  & (Join-Path $src 'switcher\install.ps1') }
$mine = @('hooks\directives.md')      # files you write in: never replaced
function Save-Old($file) {            # every version that was yours is kept: a backup is never written over
  $hash = (Get-FileHash -LiteralPath $file).Hash; $b = "$file.bak-claudeplus"; $n = 1
  while (Test-Path -LiteralPath $b) { if ((Get-FileHash -LiteralPath $b).Hash -eq $hash) { return }; $n++; $b = "$file.bak-claudeplus-$n" }
  Copy-Item -LiteralPath $file $b }
Write-Host 'Claude+: installing the logger (a changed file is kept as NAME.bak-claudeplus, then updated)...' -ForegroundColor Cyan
$home2 = Join-Path $root '.claude'; $new = 0; $upd = 0
foreach ($d in 'logger','hooks','jobs','watchdog','agents','mind') {
  $from = Join-Path $src "logger\$d"; if (-not (Test-Path -LiteralPath $from)) { continue }
  Get-ChildItem -LiteralPath $from -Recurse -File | ForEach-Object {
    $to = Join-Path $home2 ($d + $_.FullName.Substring($from.Length))
    if (-not (Test-Path -LiteralPath $to)) { New-Item -ItemType Directory -Force (Split-Path $to) | Out-Null; Copy-Item -LiteralPath $_.FullName $to; $new++ }
    elseif ($mine -contains ($d + $_.FullName.Substring($from.Length))) { }
    elseif ((Get-FileHash -LiteralPath $to).Hash -ne (Get-FileHash -LiteralPath $_.FullName).Hash) { Save-Old $to; Copy-Item -LiteralPath $_.FullName $to -Force; $upd++ } } }
Write-Host "Logger: $new new file(s), $upd updated (old copies beside them as .bak-claudeplus)." -ForegroundColor Cyan
python (Join-Path $src 'logger\merge_settings.py')
if ($LASTEXITCODE -ne 0) { throw 'Claude+: the files are installed, but the settings were not changed (reason above).' }
Write-Host 'Done. Everything is on. Restart Claude Code once so it loads the logger.' -ForegroundColor Green
