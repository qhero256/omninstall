#!/bin/sh
# Omnis: add it to your menu and to «Open with» (no root, nothing system-wide).
#   sh install.sh               install for this user, from this folder
#   sh install.sh --remove      take Omnis away, and the apps it installed, as if it had never been there
#                               (it asks first; --keep-apps keeps the apps, --yes does not ask)
# With one command, without downloading anything by hand (Omnis comes from GitHub over HTTPS to ~/.local/share/omnis-app):
#   curl -fsSL https://raw.githubusercontent.com/qhero256/omnis/main/install.sh | sh
#   curl -fsSL https://raw.githubusercontent.com/qhero256/omnis/main/install.sh | sh -s -- --remove
# Everything runs from main(), at the end: a shell that reads this through a pipe has read all of it before it starts.
set -eu
REPO=qhero256/omnis

say() { printf '%s\n%s\n' "$1" "$2" >&2; }

main() {
  PY=$(command -v python3 || true)
  if [ -z "$PY" ]; then
    say "Omnis needs Python 3 (python3). Install it with your package manager and run this again." \
        "Omnis necesita Python 3 (python3). Instálalo con tu gestor de paquetes y vuelve a ejecutar esto."
    exit 1
  fi
  "$PY" -c 'import sys; sys.exit(sys.version_info < (3, 8))' || { say "Omnis needs Python 3.8 or newer." "Omnis necesita Python 3.8 o más nuevo."; exit 1; }
  if [ "$(id -u)" = 0 ]; then
    say "Run it as your user, not as root." "Ejecútalo con tu usuario, no como root."
    exit 1
  fi
  case "$0" in
    */install.sh|install.sh) HERE=$(cd "$(dirname "$0")" && pwd) ;;
    *) HERE= ;;   # read through a pipe
  esac
  if [ -n "$HERE" ] && [ -f "$HERE/bin/omnis" ]; then
    chmod +x "$HERE/bin/omnis" "$HERE/bin/launch.sh"
    exec "$PY" -I -B "$HERE/bin/omnis" setup "$@"
  fi
  fetched "$@"
}

# Omnis from GitHub, in a folder of its own that leaves with it («--remove»). Running it again updates it.
fetched() {
  APP=${XDG_DATA_HOME:-$HOME/.local/share}/omnis-app
  IN=/dev/null   # this script is the pipe: questions go to the terminal, if there is one
  if (: </dev/tty) 2>/dev/null; then IN=/dev/tty; fi
  for a in "$@"; do
    if [ "$a" = --remove ]; then
      if [ ! -f "$APP/bin/omnis" ]; then
        say "Omnis was not installed with this command: nothing to remove." "Omnis no se instaló con esta orden: no hay nada que quitar."
        exit 0
      fi
      exec "$PY" -I -B "$APP/bin/omnis" setup "$@" <"$IN"
    fi
  done
  TMP=$(mktemp -d)
  trap 'rm -rf "$TMP"' EXIT
  SRC=${OMNIS_SOURCE:-https://github.com/$REPO/archive/refs/heads/main.tar.gz}
  case "$SRC" in
    https://*)
      say "Downloading Omnis: $SRC" "Descargando Omnis: $SRC"
      if command -v curl >/dev/null; then curl -fsSL --proto '=https' --tlsv1.2 -o "$TMP/omnis.tar.gz" "$SRC"
      elif command -v wget >/dev/null; then wget -q --https-only -O "$TMP/omnis.tar.gz" "$SRC"
      else say "Install curl or wget and run this again." "Instala curl o wget y vuelve a ejecutar esto."; exit 1
      fi ;;
    /*) cp "$SRC" "$TMP/omnis.tar.gz" ;;   # a copy already on this PC (tests, or a PC without internet)
    *) say "Only https:// addresses or a file on this PC." "Solo direcciones https:// o un archivo de este PC."; exit 1 ;;
  esac
  mkdir "$TMP/x"
  tar -xzf "$TMP/omnis.tar.gz" -C "$TMP/x"
  NEW=$(find "$TMP/x" -mindepth 1 -maxdepth 1 -type d | head -n 1)
  if [ -z "$NEW" ] || [ ! -f "$NEW/bin/omnis" ] || [ ! -f "$NEW/install.sh" ]; then
    say "What was downloaded is not Omnis." "Lo descargado no es Omnis."
    exit 1
  fi
  : >"$NEW/.omnis-managed"   # «--remove» deletes this folder too
  rm -rf "$APP.old"
  if [ -d "$APP" ]; then mv "$APP" "$APP.old"; fi
  mkdir -p "$(dirname "$APP")"
  mv "$NEW" "$APP"
  rm -rf "$APP.old"
  chmod +x "$APP/bin/omnis" "$APP/bin/launch.sh"
  "$PY" -I -B "$APP/bin/omnis" setup "$@" <"$IN"
}

main "$@"
