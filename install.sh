#!/bin/sh
# Claude+ installer for Linux and macOS. Run:
#   curl -fsSL https://raw.githubusercontent.com/quantumstudent190-netizen/claude-plus/main/install.sh | sh
# Everything goes into your home folder, for your user only: no sudo, nothing of the system is changed.
set -eu
main() {
WORDS=''; T() { t=''; [ -z "$WORDS" ] || t="$(grep -F " \"$1\": \"" "$WORDS" | head -n 1 | sed 's/^ *".*": "//; s/",\{0,1\}$//')"; printf '%s' "${t:-$1}"; }      # a text in the person's language: one line of packs/words/CODE.json
say() { printf 'Claude+: %s\n' "$(T "$1")"; }
stop() { printf 'Claude+: %s\n' "$(T "$1")" >&2; exit 1; }
HOME_="${CLAUDEPLUS_HOME:-$HOME}"; PLUS="$HOME_/.claude-plus"
case "$(uname -m)" in x86_64|amd64) A=x64;; arm64|aarch64) A=arm64;; *) stop "this processor ($(uname -m)) is not supported.";; esac
case "$(uname -s)" in Linux) O=linux;; Darwin) O=darwin;; *) stop "this system ($(uname -s)) is not supported. Windows: install.ps1.";; esac
if [ "$O" = linux ] && ldd --version 2>&1 | grep -qi musl; then stop "this Linux uses musl (Alpine); the ready programs need glibc (Ubuntu, Debian, Fedora, Arch and others)."; fi
case "$O-$A" in
  darwin-arm64) PY=cpython-3.13.18+20261215-aarch64-apple-darwin-install_only_stripped.tar.gz; PYSUM=d48c41b0e03bb060c3a87e18b00e4b1947671fb0286fa6c9066e1637f40c82c8; NODE=node-v22.24.0-darwin-arm64.tar.gz; NODESUM=3c50870c74752340f1413be9b5005f1b1d71dbbe8e1a890a9425568614a75b5b;;
  linux-arm64) PY=cpython-3.13.18+20261215-aarch64-unknown-linux-gnu-install_only_stripped.tar.gz; PYSUM=6ba18019c976442543df14609e3c8d32943a85dff417900cea3fc9290a61748d; NODE=node-v22.24.0-linux-arm64.tar.gz; NODESUM=c43161714546e5d65752727747aa2cec49248b03429bc26d406a8c1b097cee85;;
  darwin-x64) PY=cpython-3.13.18+20261215-x86_64-apple-darwin-install_only_stripped.tar.gz; PYSUM=f42a1c210e73a27dcbecb5bafc0ef6733b5d9f2606c73fc714ecef3e3428cfc0; NODE=node-v22.24.0-darwin-x64.tar.gz; NODESUM=c31d8e8e0312aa534472f9bbc08745cc00df11ec32038a29a52c34a486478741;;
  linux-x64) PY=cpython-3.13.18+20261215-x86_64-unknown-linux-gnu-install_only_stripped.tar.gz; PYSUM=ff74eb4cbfedf13968cb04545b4626bbcd1c05bf976f7dbaa625cb5143ef44b7; NODE=node-v22.24.0-linux-x64.tar.gz; NODESUM=041b90ba23e6cdf953295aa9eb437e4eba1e161eb492d52b63c1860ae428a463;;
esac
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
sum() { if command -v sha256sum >/dev/null 2>&1; then sha256sum "$1"; else shasum -a 256 "$1"; fi | cut -d' ' -f1; }
fetch() { curl -fsSL --retry 3 -o "$2" "$1" || stop "$1 could not be downloaded. Run this again later."; [ "$(sum "$2")" = "$3" ] || stop "$1 is not the file we checked. Nothing was installed."; }
# the source: beside this file, or the newest from GitHub
case "$0" in *install.sh) SRC="$(cd "$(dirname "$0")" && pwd)";; *) SRC=;; esac      # piped into sh: never a folder that happens to be open
if [ -z "$SRC" ] || [ ! -f "$SRC/logger/setup.py" ]; then
  say 'fetching Claude+...'; curl -fsSL --retry 3 https://github.com/quantumstudent190-netizen/claude-plus/archive/refs/heads/main.tar.gz | tar -xz -C "$TMP" || true; SRC="$(ls -d "$TMP"/claude-plus-* 2>/dev/null || true)"; [ -f "$SRC/logger/setup.py" ] || stop 'Claude+ could not be downloaded. Run this again later.'; fi
# the person's language, as logger/hooks/say.py finds it: the one set in Claude Code, else the one of the Claude app, else English
key() { [ ! -f "$1" ] || sed -n "s/.*\"$2\": *\"\([^\"]*\)\".*/\1/p" "$1" | head -n 1; }
if [ "$O" = darwin ]; then APP="$HOME/Library/Application Support/Claude/config.json"; else APP="${XDG_CONFIG_HOME:-$HOME/.config}/Claude/config.json"; fi
L="$(key "${CLAUDE_CONFIG_DIR:-$HOME/.claude}/settings.json" language)"; [ -n "$L" ] || L="$(key "$APP" locale)"
case "$L" in [a-z][a-z]|[a-z][a-z][-_]*) L="$(printf '%.2s' "$L")";; *)      # a name: the table of names in say.py, "de": "german deutsch"
  C=''; for w in $(printf '%s' "$L" | tr 'A-Z' 'a-z' | tr -s '"[](){}|*.+?^$/\\,;:_-' ' '); do [ -n "$C" ] || C="$(LC_ALL=C grep -aoE "\"[a-z]{2}\": \"([^\"]* )?$w[ \"]" "$SRC/logger/hooks/say.py" | head -n 1 | cut -c2-3)"; done; L="$C";; esac
W="$SRC/logger/packs/words/$L.json"; [ ! -f "$W" ] || WORDS="$W"
# its own Python, from the makers of uv, checked: the one of the system may be missing, too old, or closed to additions
mkdir -p "$PLUS"; PYTHON="$PLUS/python/bin/python3"
if ! "$PYTHON" -c 'import sys; sys.exit(sys.version_info < (3, 13))' 2>/dev/null; then
  say 'fetching its own Python 3.13 (about 30 MB)...'; fetch "https://github.com/astral-sh/python-build-standalone/releases/download/20261215/$PY" "$TMP/python.tar.gz" "$PYSUM"
  rm -rf "$PLUS/python.new"; mkdir "$PLUS/python.new"; tar -xzf "$TMP/python.tar.gz" -C "$PLUS/python.new" --strip-components 1; rm -rf "$PLUS/python"; mv "$PLUS/python.new" "$PLUS/python"; fi
"$PYTHON" -c 'import psutil' 2>/dev/null || "$PYTHON" -m pip install -q --disable-pip-version-check 'psutil<8' || say 'left out, psutil: the parts that watch programs stay off.'
if ! command -v npm >/dev/null 2>&1 && [ ! -x "$PLUS/node/bin/node" ]; then
  say 'fetching Node.js from nodejs.org, for the clicking browser...'; fetch "https://nodejs.org/dist/v22.24.0/$NODE" "$TMP/node.tar.gz" "$NODESUM"; mkdir -p "$PLUS/node"; tar -xzf "$TMP/node.tar.gz" -C "$PLUS/node" --strip-components 1; fi
[ -x "$PLUS/node/bin/node" ] && PATH="$PLUS/node/bin:$PATH" && export PATH
say 'installing into its own folder, ~/.claude-plus...'
"$PYTHON" "$SRC/logger/setup.py" install </dev/null || stop 'it was not switched on (reason above).'
}
main "$@"      # at the very end: a download that breaks off in the middle runs nothing
