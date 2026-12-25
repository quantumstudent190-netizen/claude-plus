#!/usr/bin/env bash
# release.sh [COMMIT] [go]   The only way a version goes out. Rule of the owner (2026-12-24): every version is for Windows, Linux and macOS.
# Refuses unless every job of both test runs is green for exactly this commit. Without "go" it only looks.
set -euo pipefail
cd "$(dirname "$0")/.."
no() { echo "NO: $*"; exit 1; }
GO=""; C=HEAD; for a in "$@"; do [ "$a" = go ] && GO=1 || C=$a; done
H=$(git rev-parse --verify -q "$C^{commit}") || no "no such commit: $C"
V=$(git show "$H:logger/setup.py" | sed -n 's/^VERSION = "\(.*\)"$/\1/p'); [ -n "$V" ] || no "no version number in logger/setup.py"
git fetch -q origin --tags
git merge-base --is-ancestor origin/main "$H" || no "main has work that this commit does not have"
NOTES=$(git show "$H:CHANGELOG.md" | tr -d '\r' | awk -v v="$V" '/^## /{p=($2==v)} p' | tail -n +2); [ -n "$NOTES" ] || no "CHANGELOG.md has nothing about $V"
! git rev-parse -q --verify "refs/tags/v$V" >/dev/null || no "v$V is out already"
for w in clean-pc.yml systems.yml; do      # clean-pc: Windows; systems: Linux and macOS
  R=$(gh run list --workflow "$w" --commit "$H" --limit 1 --json databaseId,status,conclusion -q '.[0]|select(.)|[.databaseId,.status,.conclusion]|@tsv')
  [ -n "$R" ] || no "$w never ran for ${H:0:7}: push it to a branch, then: gh workflow run $w --ref BRANCH"
  ID=$(echo "$R" | cut -f1); S=$(echo "$R" | cut -f2); E=$(echo "$R" | cut -f3); [ "$S" = completed ] || no "$w is still running"; [ "$E" = success ] || no "$w is not green ($E)"
  BAD=$(gh run view "$ID" --json jobs -q '.jobs[]|select(.conclusion!="success")|.name'); [ -z "$BAD" ] || no "$w, not green: $BAD"
done
echo "Windows, Linux and macOS are green for ${H:0:7}, version $V."; echo "Look at what private_check.py found before you go on:"; python tools/private_check.py | grep NOW || true
[ -n "$GO" ] || { echo "Nothing was sent. To release: tools/release.sh $C go"; exit 0; }
git push origin "$H:refs/heads/main"
gh release create "v$V" --target "$H" --title "Claude+ $V" --notes "$NOTES"
