#!/bin/sh
# Kept for old menu entries: Omnis now starts with bin/omnis.
exec "$(dirname "$(readlink -f "$0")")/omnis" "$@"
