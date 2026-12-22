#!/bin/sh
# Omnis: add it to your menu and to «Open with» (no root, nothing system-wide).
#   ./install.sh            install for this user
#   ./install.sh --remove   take Omnis away, and the apps it installed, as if it had never been there
#                           (it asks first; --keep-apps keeps the apps, --yes does not ask)
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
PY=$(command -v python3 || true)
if [ -z "$PY" ]; then
  echo "Omnis needs Python 3 (python3). Install it with your package manager and run this again." >&2
  echo "Omnis necesita Python 3 (python3). Instálalo con tu gestor de paquetes y vuelve a ejecutar esto." >&2
  exit 1
fi
"$PY" -c 'import sys; sys.exit(sys.version_info < (3, 8))' || { echo "Omnis needs Python 3.8+ / Omnis necesita Python 3.8 o más nuevo." >&2; exit 1; }
if [ "$(id -u)" = 0 ]; then
  echo "Run it as your user, not as root / Ejecútalo con tu usuario, no como root." >&2
  exit 1
fi
chmod +x "$HERE/bin/omnis" "$HERE/bin/launch.sh"
exec "$PY" -I -B "$HERE/bin/omnis" setup "$@"
