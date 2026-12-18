# Claude Account Switcher installer (Windows). Run:
#   irm https://raw.githubusercontent.com/quantumstudent190-netizen/claude-account-switcher/main/install.ps1 | iex
$ErrorActionPreference = 'Stop'
$repo = 'quantumstudent190-netizen/claude-account-switcher'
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
  Expand-Archive "$tmp\s.zip" $tmp; (Get-ChildItem $tmp -Directory | Select-Object -First 1).FullName }
Get-Process pythonw -EA SilentlyContinue | Where-Object { $_.Path -and (Get-CimInstance Win32_Process -Filter "ProcessId=$($_.Id)").CommandLine -match 'claude-account-switcher' } | Stop-Process -Force
New-Item -ItemType Directory -Force "$dest\app" | Out-Null
Copy-Item "$src\app\switch.py","$src\app\ui.py","$src\app\tray.py","$src\app\badge.py","$src\app\claude_look.py","$src\app\browser_ext.py","$src\app\ui.html" "$dest\app" -Force
Remove-Item "$dest\app\test_switch.py" -EA SilentlyContinue
$pyw = Join-Path (Split-Path $pyexe) 'pythonw.exe'
Set-Content "$dest\app\python.cmd" "@`"$pyexe`" %*" -Encoding ascii
Set-Content "$dest\app\open.cmd" "@start `"`" `"$pyw`" `"$dest\app\ui.py`"" -Encoding ascii

# 3. Tray icon, started with Windows
$startup = [Environment]::GetFolderPath('Startup')
Set-Content "$startup\Claude account switcher.vbs" "CreateObject(`"WScript.Shell`").Run `"`"`"$pyw`"`" `"`"$dest\app\tray.py`"`"`", 0, False" -Encoding ascii
Start-Process $pyw "`"$dest\app\tray.py`"" -WindowStyle Hidden

# 4. The Claude Code plugin (account button under the message box, right-click menu rows)
if (Get-Command claude -EA SilentlyContinue) {
  $mk = if ($src -eq $PSScriptRoot) { $src } else { $repo }
  claude plugin marketplace add $mk 2>&1 | Out-Null
  claude plugin install account-switcher@claude-account-switcher 2>&1 | Out-Null
  claude plugin update account-switcher@claude-account-switcher 2>&1 | Out-Null
  Write-Host '  Claude Code plugin installed.'
} else { Write-Host '  Claude Code CLI not found: the tray icon works; for the in-app menu install Claude Code, then run this again.' -ForegroundColor Yellow }

Write-Host 'Done. Your account name shows in the middle of the bar under the Claude message box: click it to switch. Right-click in a chat, or use the tray icon, too.' -ForegroundColor Green
