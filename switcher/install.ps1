# Claude Account Switcher installer (Windows). Run:
#   irm https://raw.githubusercontent.com/quantumstudent190-netizen/claude-plus/main/install.ps1 | iex   (Claude+ installs this)
$ErrorActionPreference = 'Stop'
$repo = 'quantumstudent190-netizen/claude-plus'   # the switcher lives in Claude+ (old repo removed 2026-12-21)
$dest = Join-Path $env:LOCALAPPDATA 'claude-account-switcher'
if (-not (Get-Command T -CommandType Function -EA SilentlyContinue)) { function T($text, $a = '') { $text.Replace('{0}', [string]$a) } }      # Claude+ brings the words in the person's language; alone it is English
Write-Host "Claude Account Switcher: $(T 'installing...')" -ForegroundColor Cyan

# 1. Python (the switcher is a small Python app)
$py = Get-Command python -EA SilentlyContinue
if (-not $py -or (& python -c "import sys;print(sys.version_info>=(3,9))") -ne 'True') {
  Write-Host "  $(T 'Installing Python 3.12 (winget)...')"
  winget install -e --id Python.Python.3.12 --scope user --silent --accept-package-agreements --accept-source-agreements | Out-Null
  $env:Path = [Environment]::GetEnvironmentVariable('Path','User') + ';' + [Environment]::GetEnvironmentVariable('Path','Machine')
}
$pyexe = (& python -c "import sys;print(sys.executable)").Trim()
Write-Host "  Python: $pyexe"
& $pyexe -m pip install --quiet --disable-pip-version-check --user 'pywebview<7' 'pystray<1' 'pillow<14' 'psutil<8' 'uiautomation<3'

# 2. The app files (from this folder when run locally, else from GitHub)
$src = if ($PSScriptRoot -and (Test-Path (Join-Path $PSScriptRoot 'app\switch.py'))) { $PSScriptRoot } else {
  $tmp = Join-Path $env:TEMP ('cas-' + [guid]::NewGuid()); New-Item -ItemType Directory $tmp | Out-Null
  Invoke-WebRequest "https://github.com/$repo/archive/refs/heads/main.zip" -OutFile "$tmp\s.zip"
  Expand-Archive "$tmp\s.zip" $tmp; Join-Path (Get-ChildItem $tmp -Directory | Select-Object -First 1).FullName 'switcher' }
Get-Process pythonw -EA SilentlyContinue | Where-Object { $_.Path -and (Get-CimInstance Win32_Process -Filter "ProcessId=$($_.Id)").CommandLine -match 'claude-account-switcher' } | Stop-Process -Force
New-Item -ItemType Directory -Force "$dest\app" | Out-Null
Get-ChildItem "$src\app" -File | Where-Object { $_.Extension -in '.py','.html','.png','.svg','.ico' -and $_.Name -notlike 'test_*' } | Copy-Item -Destination "$dest\app" -Force
Get-ChildItem "$dest\app" -File | Where-Object { $_.Extension -in '.py','.html','.png','.svg','.ico' -and ($_.Name -like 'test_*' -or -not (Test-Path (Join-Path "$src\app" $_.Name))) } | Remove-Item -Force   # what an older version brought and this one does not
$pyw = Join-Path (Split-Path $pyexe) 'pythonw.exe'
function Short($p) { foreach ($n in 'LOCALAPPDATA', 'USERPROFILE') { $v = [Environment]::GetEnvironmentVariable($n); if ($v -and $p.StartsWith($v, 'OrdinalIgnoreCase')) { return "%$n%" + $p.Substring($v.Length) } }; $p }   # a user name with letters like é never stands in the file itself
Set-Content "$dest\app\python.cmd" "@`"$(Short $pyexe)`" %*" -Encoding oem
Set-Content "$dest\app\open.cmd" "@start `"`" `"$(Short $pyw)`" `"$(Short "$dest\app\ui.py")`"" -Encoding oem

# 3. Tray icon, started with Windows
$startup = [Environment]::GetFolderPath('Startup')
Set-Content "$startup\Claude account switcher.vbs" "CreateObject(`"WScript.Shell`").Run `"`"`"$pyw`"`" `"`"$dest\app\tray.py`"`"`", 0, False" -Encoding unicode
Start-Process $pyw "`"$dest\app\tray.py`"" -WindowStyle Hidden

# 4. The Claude Code plugin: right-click menu rows, "Accounts..." opens the window (our old /account command goes away, your own stays)
$acc = Join-Path $env:USERPROFILE '.claude\commands\account.md'
if ((Test-Path $acc) -and (Select-String -Path $acc -Pattern 'claude-account-switcher|claude-switch' -Quiet)) { Remove-Item $acc -Force }
$ErrorActionPreference = 'Continue'   # from here on a warning of the claude command is no reason to stop
if (Get-Command claude -EA SilentlyContinue) {
  $mk = Join-Path $dest 'menu'; Remove-Item $mk -Recurse -Force -EA SilentlyContinue; New-Item -ItemType Directory -Force $mk | Out-Null   # a copy that stays: the download folder goes away, and Claude Code reads the plugin from here
  foreach ($x in '.claude-plugin', 'plugin') { Copy-Item (Join-Path $src $x) $mk -Recurse }
  claude plugin marketplace remove claude-account-switcher 2>&1 | Out-Null   # an older version had named the download folder
  claude plugin marketplace add $mk 2>&1 | Out-Null
  claude plugin install account-switcher@claude-account-switcher 2>&1 | Out-Null
  claude plugin update account-switcher@claude-account-switcher 2>&1 | Out-Null
  $feed = Join-Path $dest 'feed'; Remove-Item $feed -Recurse -Force -EA SilentlyContinue; New-Item -ItemType Directory -Force $feed | Out-Null   # the live usage numbers come from Claude Code itself
  foreach ($x in '.claude-plugin', 'usage-feed') { $from = Join-Path (Split-Path $src) $x; if (Test-Path $from) { Copy-Item $from $feed -Recurse } }
  claude plugin marketplace add $feed 2>&1 | Out-Null
  claude plugin install plus-usage-feed@plus-tools 2>&1 | Out-Null
  claude plugin update plus-usage-feed@plus-tools 2>&1 | Out-Null
  Write-Host "  $(T 'Claude Code plugin installed.')"
} else { Write-Host "  $(T 'Claude Code CLI not found: the tray icon works; for the in-app menu install Claude Code, then run this again.')" -ForegroundColor Yellow }

Write-Host (T 'Done. Restart Claude once, then right-click in a chat (or use the tray icon) to switch.') -ForegroundColor Green
