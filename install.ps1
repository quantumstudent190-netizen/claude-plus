# Claude+ installer: account switcher + logger. Run:
#   irm https://raw.githubusercontent.com/quantumstudent190-netizen/claude-plus/main/install.ps1 | iex
$ErrorActionPreference = 'Stop'
$src = if ($PSScriptRoot -and (Test-Path (Join-Path $PSScriptRoot 'logger'))) { $PSScriptRoot } else {
  $tmp = Join-Path $env:TEMP ('claudeplus-' + [guid]::NewGuid()); New-Item -ItemType Directory $tmp | Out-Null
  Invoke-WebRequest 'https://github.com/quantumstudent190-netizen/claude-plus/archive/refs/heads/main.zip' -OutFile "$tmp\s.zip"
  Expand-Archive "$tmp\s.zip" $tmp; (Get-ChildItem $tmp -Directory | Select-Object -First 1).FullName }
Write-Host 'Claude+: installing the account switcher...' -ForegroundColor Cyan
& (Join-Path $src 'switcher\install.ps1')
Write-Host 'Claude+: installing the logger (a changed file is kept as NAME.bak-claudeplus, then updated)...' -ForegroundColor Cyan
$home2 = Join-Path $env:USERPROFILE '.claude'; $new = 0; $upd = 0
foreach ($d in 'logger','hooks','jobs','watchdog','agents','mind') {
  $from = Join-Path $src "logger\$d"; if (-not (Test-Path $from)) { continue }
  Get-ChildItem $from -Recurse -File | ForEach-Object {
    $to = Join-Path $home2 ($d + $_.FullName.Substring($from.Length))
    if (-not (Test-Path $to)) { New-Item -ItemType Directory -Force (Split-Path $to) | Out-Null; Copy-Item $_.FullName $to; $new++ }
    elseif ((Get-FileHash $to).Hash -ne (Get-FileHash $_.FullName).Hash) { Copy-Item $to "$to.bak-claudeplus" -Force; Copy-Item $_.FullName $to -Force; $upd++ } } }
Write-Host "Logger: $new new file(s), $upd updated (old copies beside them as .bak-claudeplus)." -ForegroundColor Cyan
python (Join-Path $src 'logger\merge_settings.py')
if ($LASTEXITCODE -ne 0) { throw 'Claude+: the files are installed, but the settings were not changed (reason above).' }
Write-Host 'Done. Everything is on. Restart Claude Code once so it loads the logger.' -ForegroundColor Green
