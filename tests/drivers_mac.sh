#!/bin/bash
# Copyright © 2026 Qhero (https://qhero.net) · No warranty · Additional terms (GPL section 7): LEGAL.md
# SPDX-License-Identifier: GPL-3.0-or-later
# drivers/Omninstall-Drivers-Mac.js against what macOS says by other roads. GitHub Actions runs it on real Macs.
cd "$(dirname "$0")/.." || exit 1
F=drivers/Omninstall-Drivers-Mac.js; T="${RUNNER_TEMP:-$TMPDIR}"; fails=0
check() { if [ "$2" = "$3" ]; then echo "ok    $1 ($2)"; else echo "WRONG $1: $2 / $3"; fails=$((fails + 1)); fi; }
time osascript -l JavaScript $F --json > "$T/r.json" || exit 1
osascript -l JavaScript $F --list --all 2>/dev/null
field() { python3 -c "import json,sys; r=json.load(open(sys.argv[1])); print(eval(sys.argv[2]))" "$T/r.json" "$1"; }
count() { ioreg -r -c "$1" -l -w0 | grep -cE "^\W*\+-o .*<class $1,"; }
check "PCI devices" "$(field "sum(1 for d in r['devices'] if any(i.startswith('pci:') for i in d['ids']))")" "$(ioreg -l -w0 | grep -cE '^\W*"class-code" = ')"
check "USB devices" "$(field "sum(1 for d in r['devices'] if any(i.startswith('usb:') for i in d['ids']))")" "$(ioreg -l -w0 | grep -cE '\+-o .*<class IOUSBHostDevice,')"
check "macOS" "$(field "r['system']['macos']")" "$(sw_vers -productVersion)"
check "from a pipe" "$(curl -fsS "file://$PWD/$F" | osascript -l JavaScript - --list 2>/dev/null | head -1)" "$(osascript -l JavaScript $F --list 2>/dev/null | head -1)"
check "nobody else's drivers here are Apple's" "$(field "[d['name'] for d in r['devices'] if d['third'] and d['from'] == 'Apple']")" "[]"
check "in Japanese" "$(OMN_LANG=ja osascript -l JavaScript $F --list 2>/dev/null | grep -m1 -c 'デバイス')" 1
softwareupdate --list 2>&1 | tail -12
for l in en ar; do   # the page and its question, also in Arabic (from right to left)
  OMN_LANG=$l osascript -l JavaScript $F > "$T/out.txt" 2>&1 & pid=$!
  sleep "${WAIT:-75}"; screencapture -x "$T/window-$l.png"; cat "$T/out.txt"; kill $pid 2>/dev/null
  cp "$(python3 -c 'import tempfile; print(tempfile.gettempdir())')/omninstall-drivers.html" "$T/page-$l.html" 2>/dev/null
  check "the page ($l)" "$(grep -c "<html lang=\"$l\".*" "$T/page-$l.html") $(grep -c '</html>' "$T/page-$l.html")" "1 1"
done
echo "$fails wrong"; exit $fails
