# Removes the switcher. Your saved accounts stay in %USERPROFILE%\.claude\claude-switch unless you add -Purge.
param([switch]$Purge, [string]$Said = 'Claude Account Switcher removed.')      # Claude+ gives the sentence in the person's language
$dest = Join-Path $env:LOCALAPPDATA 'claude-account-switcher'
Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match 'claude-account-switcher' -and $_.Name -like 'python*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }
Remove-Item "$([Environment]::GetFolderPath('Startup'))\Claude account switcher.vbs" -EA SilentlyContinue
if (Get-Command claude -EA SilentlyContinue) { claude plugin uninstall account-switcher@claude-account-switcher 2>&1 | Out-Null; claude plugin marketplace remove claude-account-switcher 2>&1 | Out-Null; claude plugin uninstall plus-usage-feed@plus-tools 2>&1 | Out-Null; claude plugin marketplace remove plus-tools 2>&1 | Out-Null }
$acc = "$env:USERPROFILE\.claude\commands\account.md"
if ((Test-Path $acc) -and (Select-String -Path $acc -Pattern 'claude-account-switcher|claude-switch' -Quiet)) { Remove-Item $acc }
Remove-Item $dest -Recurse -Force -EA SilentlyContinue
if ($Purge) { Remove-Item "$env:USERPROFILE\.claude\claude-switch" -Recurse -Force -EA SilentlyContinue }
Write-Host $Said
