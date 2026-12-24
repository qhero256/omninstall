#!/bin/sh
# Copyright © 2026 Qhero (https://qhero.net) · No warranty · Additional terms (GPL section 7): LEGAL.md
# SPDX-License-Identifier: GPL-3.0-or-later
# Omninstall: add it to your menu and to «Open with» (no root, nothing system-wide).
#   sh install.sh               install for this user, from this folder
#   sh install.sh --remove      take Omninstall away, and the apps it installed, as if it had never been there
#                               (it asks first; --keep-apps keeps the apps, --yes does not ask)
# With one command, without downloading anything by hand (Omninstall comes from GitHub over HTTPS to ~/.local/share/omninstall-app):
#   curl -fsSL https://raw.githubusercontent.com/qhero256/omninstall/main/install.sh | sh
#   curl -fsSL https://raw.githubusercontent.com/qhero256/omninstall/main/install.sh | sh -s -- --remove
# Everything runs from main(), at the end: a shell that reads this through a pipe has read all of it before it starts.
set -eu
REPO=qhero256/omninstall

say() { printf '%s\n%s\n' "$1" "$2" >&2; }

nofetch() {
  say "Omninstall could not be downloaded. Check your internet connection and run this again." \
      "No se pudo descargar Omninstall. Mira tu conexión a internet y vuelve a ejecutar esto."
  exit 1
}

main() {
  PY=$(command -v python3 || true)
  if [ -z "$PY" ]; then
    say "Omninstall needs Python 3 (python3). Install it with your package manager and run this again." \
        "Omninstall necesita Python 3 (python3). Instálalo con tu gestor de paquetes y vuelve a ejecutar esto."
    exit 1
  fi
  "$PY" -c 'import sys; sys.exit(sys.version_info < (3, 8))' || { say "Omninstall needs Python 3.8 or newer." "Omninstall necesita Python 3.8 o más nuevo."; exit 1; }
  if [ "$(id -u)" = 0 ]; then
    say "Run it as your user, not as root." "Ejecútalo con tu usuario, no como root."
    exit 1
  fi
  case "$0" in
    */install.sh|install.sh) HERE=$(cd "$(dirname "$0")" && pwd) ;;
    *) HERE= ;;   # read through a pipe
  esac
  if [ -n "$HERE" ] && [ -f "$HERE/bin/omninstall" ]; then
    chmod +x "$HERE/bin/omninstall" "$HERE/bin/launch.sh"
    exec "$PY" -I -B "$HERE/bin/omninstall" setup "$@"
  fi
  fetched "$@"
}

# Omninstall from GitHub, in a folder of its own that leaves with it («--remove»). Running it again updates it.
fetched() {
  APP=${XDG_DATA_HOME:-$HOME/.local/share}/omninstall-app
  IN=/dev/null   # this script is the pipe: questions go to the terminal, if there is one
  if (: </dev/tty) 2>/dev/null; then IN=/dev/tty; fi
  for a in "$@"; do
    if [ "$a" = --remove ]; then
      OLD=${APP%/*}/omnis-app   # its name until 2026-12-22
      if [ ! -f "$APP/bin/omninstall" ] && [ -f "$OLD/bin/omnis" ]; then exec "$PY" -I -B "$OLD/bin/omnis" setup "$@" <"$IN"; fi
      if [ ! -f "$APP/bin/omninstall" ]; then
        say "Omninstall was not installed with this command: nothing to remove." "Omninstall no se instaló con esta orden: no hay nada que quitar."
        exit 0
      fi
      exec "$PY" -I -B "$APP/bin/omninstall" setup "$@" <"$IN"
    fi
  done
  TMP=$(mktemp -d)
  trap 'rm -rf "$TMP"' EXIT
  SRC=${OMNINSTALL_SOURCE:-https://github.com/$REPO/archive/refs/heads/main.tar.gz}
  case "$SRC" in
    https://*)
      say "Downloading Omninstall: $SRC" "Descargando Omninstall: $SRC"
      if command -v curl >/dev/null; then curl -fsSL --proto '=https' --tlsv1.2 -o "$TMP/omninstall.tar.gz" "$SRC" || nofetch
      elif command -v wget >/dev/null; then wget -q --https-only -O "$TMP/omninstall.tar.gz" "$SRC" || nofetch
      else say "Install curl or wget and run this again." "Instala curl o wget y vuelve a ejecutar esto."; exit 1
      fi ;;
    /*) cp "$SRC" "$TMP/omninstall.tar.gz" ;;   # a copy already on this PC (tests, or a PC without internet)
    *) say "Only https:// addresses or a file on this PC." "Solo direcciones https:// o un archivo de este PC."; exit 1 ;;
  esac
  mkdir "$TMP/x"
  tar -xzf "$TMP/omninstall.tar.gz" -C "$TMP/x"
  NEW=$(find "$TMP/x" -mindepth 1 -maxdepth 1 -type d | head -n 1)
  if [ -z "$NEW" ] || [ ! -f "$NEW/bin/omninstall" ] || [ ! -f "$NEW/install.sh" ]; then
    say "What was downloaded is not Omninstall." "Lo descargado no es Omninstall."
    exit 1
  fi
  # «--remove» deletes this folder too, and the folders it had to create (setup keeps the list)
  for d in "$HOME/.local" "${APP%/*}"; do if [ ! -d "$d" ]; then printf '%s\n' "$d"; fi; done >"$NEW/.omninstall-managed"
  rm -rf "$APP.old"
  if [ -d "$APP" ]; then mv "$APP" "$APP.old"; fi
  mkdir -p "${APP%/*}"
  if ! mv "$NEW" "$APP"; then   # a full disk: the one that was there comes back
    rm -rf "$APP"
    if [ -d "$APP.old" ]; then mv "$APP.old" "$APP"; fi
    exit 1
  fi
  rm -rf "$APP.old"
  chmod +x "$APP/bin/omninstall" "$APP/bin/launch.sh"
  "$PY" -I -B "$APP/bin/omninstall" setup "$@" <"$IN"
}

main "$@"
