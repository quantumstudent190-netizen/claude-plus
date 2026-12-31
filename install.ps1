# Claude+ installer. Run:
#   irm https://raw.githubusercontent.com/quantumstudent190-netizen/claude-plus/main/install.ps1 | iex
$ErrorActionPreference = 'Stop'
$src = if ($PSScriptRoot -and (Test-Path (Join-Path $PSScriptRoot 'logger'))) { $PSScriptRoot } else {
  $tmp = Join-Path $env:TEMP ('claudeplus-' + [guid]::NewGuid()); New-Item -ItemType Directory $tmp | Out-Null
  Invoke-WebRequest 'https://github.com/quantumstudent190-netizen/claude-plus/archive/refs/heads/main.zip' -OutFile "$tmp\s.zip"
  Expand-Archive "$tmp\s.zip" $tmp; (Get-ChildItem $tmp -Directory | Select-Object -First 1).FullName }
# The person's language, as logger/hooks/say.py finds it: the one set in Claude Code, else the one of the Claude app, else English
function Read-Key($file, $key) { try { [string](Get-Content $file -Raw -Encoding UTF8 -EA Stop | ConvertFrom-Json).$key } catch { '' } }
$words = ''; $said = Read-Key "$(if ($env:CLAUDE_CONFIG_DIR) { $env:CLAUDE_CONFIG_DIR } else { "$HOME\.claude" })\settings.json" 'language'; if (-not $said) { $said = Read-Key "$env:APPDATA\Claude\config.json" 'locale' }
$names = Get-Content "$src\logger\hooks\say.py" -Raw -Encoding UTF8      # its table of names: "de": "german deutsch"
$code = if ($said -match '^([a-z]{2})([-_]|$)') { $Matches[1] } else { $said.ToLower() -split '[^\p{L}\p{M}]+' | Where-Object { $_ } | ForEach-Object { if ($names -match ('"([a-z]{2})": "([^"]* )?' + [regex]::Escape($_) + '[ "]')) { $Matches[1] } } | Select-Object -First 1 }
if ($code -and (Test-Path "$src\logger\packs\words\$code.json")) { $words = Get-Content "$src\logger\packs\words\$code.json" -Raw -Encoding UTF8 }
function T($text, $a = '') { $m = [regex]::Match($words, '(?m)^ *"' + [regex]::Escape($text) + '": "([^"\\]+)"'); $(if ($m.Success) { $m.Groups[1].Value } else { $text }).Replace('{0}', [string]$a) }      # one line of the file; ConvertFrom-Json takes "None" and "none" for the same
# What a new PC may lack, from its makers and only when it is missing: Python (runs everything) and Node.js (the clicking browser)
function Test-Python { $ErrorActionPreference = 'Continue'; try { (& python -c 'import sys;print(sys.version_info>=(3,9))' 2>$null) -eq 'True' } catch { $false } }      # a new Windows has a "python" that only opens the Store
function Add-UserPath($dir) {                                             # for you, not for the whole PC; the entries that are there stay as they are written
  $k = [Microsoft.Win32.Registry]::CurrentUser.OpenSubKey('Environment', $true); $was = [string]$k.GetValue('Path', '', 'DoNotExpandEnvironmentNames')
  if (($was -split ';') -notcontains $dir) { $k.SetValue('Path', (@($dir) + @($was -split ';' | Where-Object { $_ })) -join ';', 'ExpandString'); [Environment]::SetEnvironmentVariable('CLAUDEPLUS_PATH_SET', $null, 'User') }      # the second call tells Windows
  $k.Close(); $env:Path = "$dir;$env:Path" }
if (-not (Test-Python)) {
  Write-Host "Claude+: $(T 'this PC has no Python. Fetching Python 3.13 from python.org, for your user only...')" -ForegroundColor Cyan
  $f = Join-Path $env:TEMP 'claudeplus-python.exe'; $d = "$env:LOCALAPPDATA\Programs\Python\Python313"; $ProgressPreference = 'SilentlyContinue'
  Invoke-WebRequest 'https://www.python.org/ftp/python/3.13.17/python-3.13.17-amd64.exe' -OutFile $f -UseBasicParsing
  $sig = Get-AuthenticodeSignature $f; if ($sig.Status -ne 'Valid' -or $sig.SignerCertificate.Subject -notmatch 'Python Software Foundation') { throw (T 'The Python download is not signed by its makers. Nothing was installed.') }
  $r = Start-Process $f -ArgumentList '/quiet', 'InstallAllUsers=0', 'PrependPath=1', 'Include_launcher=0', 'Include_test=0', "TargetDir=`"$d`"" -Wait -PassThru; Remove-Item $f
  $env:Path = "$d;$d\Scripts;$env:Path"; if ($r.ExitCode -or -not (Test-Python)) { throw (T 'Python could not be installed (code {0}). Install it from python.org, then run this line again.' $r.ExitCode) } }
if (-not (Get-Command npm -EA SilentlyContinue)) {
  try {
    Write-Host "Claude+: $(T 'this PC has no Node.js. Fetching it from nodejs.org, for your user only...')" -ForegroundColor Cyan
    $z = Join-Path $env:TEMP 'claudeplus-node.zip'; $n = "$env:LOCALAPPDATA\Programs\nodejs"; $ProgressPreference = 'SilentlyContinue'
    Invoke-WebRequest 'https://nodejs.org/dist/v22.24.0/node-v22.24.0-win-x64.zip' -OutFile $z -UseBasicParsing
    if ((Get-FileHash $z -Algorithm SHA256).Hash -ne '4263b6f719b291ceec663d4416100e745429f3981e76eb97d362409e635e3366') { throw (T 'the download is not the file we checked') }
    if (-not (Test-Path "$n\node.exe")) { New-Item -ItemType Directory -Force $n | Out-Null; & "$env:SystemRoot\System32\tar.exe" -xf $z -C $n --strip-components 1 }
    Remove-Item $z; if (-not (Test-Path "$n\npm.cmd")) { throw (T 'it did not unpack') }; Add-UserPath $n
  } catch { Write-Host (T 'Left out, Node.js: {0}. Only the clicking browser needs it.' $_.Exception.Message) -ForegroundColor Yellow } }
# CLAUDEPLUS_HOME (tests): install into that folder instead, and leave the switcher, Startup and running programs alone
if (-not $env:CLAUDEPLUS_HOME) {
  Write-Host "Claude+: $(T 'installing the account switcher...')" -ForegroundColor Cyan
  if (Get-Command python -EA SilentlyContinue) { python (Join-Path $src 'logger\setup.py') remember }   # your settings file, before anything is added
  & (Join-Path $src 'switcher\install.ps1') }
Write-Host "Claude+: $(T 'installing into its own folder, .claude-plus...')" -ForegroundColor Cyan
python (Join-Path $src 'logger\setup.py') install
if ($LASTEXITCODE -ne 0) { throw (T 'Claude+ was not switched on (reason above).') }
