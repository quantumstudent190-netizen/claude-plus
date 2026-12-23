# Claude Account Switcher installer (Windows). Run:
#   irm https://raw.githubusercontent.com/quantumstudent190-netizen/claude-plus/main/install.ps1 | iex   (Claude+ installs this)
$ErrorActionPreference = 'Stop'
$repo = 'quantumstudent190-netizen/claude-plus'   # the switcher lives in Claude+ (old repo removed 2026-12-21)
$dest = Join-Path $env:LOCALAPPDATA 'claude-account-switcher'
Write-Host 'Claude Account Switcher: installing...' -ForegroundColor Cyan

# 1. Python (the switcher is a small Python app)
$py = Get-Command python -EA SilentlyContinue
if (-not $py -or (& python -c "import sys;print(sys.version_info>=(3,9))") -ne 'True') {
  Write-Host '  Installing Python 3.12 (winget)...'
  winget install -e --id Python.Python.3.12 --scope user --silent --accept-package-agreements --accept-source-agreements | Out-Null
  $env:Path = [Environment]::GetEnvironmentVariable('Path','User') + ';' + [Environment]::GetEnvironmentVariable('Path','Machine')
}
$pyexe = (& python -c "import sys;print(sys.executable)").Trim()
Write-Host "  Python: $pyexe"
& $pyexe -m pip install --quiet --disable-pip-version-check --user pywebview pystray pillow psutil uiautomation

# 2. The app files (from this folder when run locally, else from GitHub)
$src = if ($PSScriptRoot -and (Test-Path (Join-Path $PSScriptRoot 'app\switch.py'))) { $PSScriptRoot } else {
  $tmp = Join-Path $env:TEMP ('cas-' + [guid]::NewGuid()); New-Item -ItemType Directory $tmp | Out-Null
  Invoke-WebRequest "https://github.com/$repo/archive/refs/heads/main.zip" -OutFile "$tmp\s.zip"
  Expand-Archive "$tmp\s.zip" $tmp; Join-Path (Get-ChildItem $tmp -Directory | Select-Object -First 1).FullName 'switcher' }
Get-Process pythonw -EA SilentlyContinue | Where-Object { $_.Path -and (Get-CimInstance Win32_Process -Filter "ProcessId=$($_.Id)").CommandLine -match 'claude-account-switcher' } | Stop-Process -Force
New-Item -ItemType Directory -Force "$dest\app" | Out-Null
Get-ChildItem "$src\app" -File | Where-Object { $_.Extension -in '.py','.html' -and $_.Name -notlike 'test_*' } | Copy-Item -Destination "$dest\app" -Force
Remove-Item "$dest\app\test_*.py" -EA SilentlyContinue
$pyw = Join-Path (Split-Path $pyexe) 'pythonw.exe'
Set-Content "$dest\app\python.cmd" "@`"$pyexe`" %*" -Encoding ascii
Set-Content "$dest\app\open.cmd" "@start `"`" `"$pyw`" `"$dest\app\ui.py`"" -Encoding ascii

# 3. Tray icon, started with Windows
$startup = [Environment]::GetFolderPath('Startup')
Set-Content "$startup\Claude account switcher.vbs" "CreateObject(`"WScript.Shell`").Run `"`"`"$pyw`"`" `"`"$dest\app\tray.py`"`"`", 0, False" -Encoding ascii
Start-Process $pyw "`"$dest\app\tray.py`"" -WindowStyle Hidden

# 4. /account in Claude, and the Claude Code plugin (right-click menu rows)
$cmds = Join-Path $env:USERPROFILE '.claude\commands'
New-Item -ItemType Directory -Force $cmds | Out-Null
$acc = "$cmds\account.md"      # your own /account command stays yours
if (-not (Test-Path $acc) -or (Select-String -Path $acc -Pattern 'claude-account-switcher|claude-switch' -Quiet)) { Copy-Item "$src\commands\account.md" $cmds -Force }
else { Write-Host '  You have your own /account command, so ours was not added. Use the tray icon.' -ForegroundColor Yellow }
if (Get-Command claude -EA SilentlyContinue) {
  $mk = $src   # the switcher's marketplace is its own folder (Claude+ keeps it under switcher/)
  claude plugin marketplace add $mk 2>&1 | Out-Null
  claude plugin install account-switcher@claude-account-switcher 2>&1 | Out-Null
  claude plugin update account-switcher@claude-account-switcher 2>&1 | Out-Null
  Write-Host '  Claude Code plugin installed.'
} else { Write-Host '  Claude Code CLI not found: the tray icon works; for the in-app menu install Claude Code, then run this again.' -ForegroundColor Yellow }

Write-Host 'Done. Restart Claude once, then type /account in Claude (or use the tray icon) to switch.' -ForegroundColor Green
