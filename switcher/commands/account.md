---
description: Open the Claude accounts (switch) pop-up
allowed-tools: Bash(powershell:*)
---
!`powershell -NoProfile -Command 'Start-Process -WindowStyle Hidden (Join-Path $env:LOCALAPPDATA "claude-account-switcher\app\open.cmd")'`

The accounts pop-up is open. Reply only: "Accounts window opened."
