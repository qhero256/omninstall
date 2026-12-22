#!/bin/sh
# Kept for old menu entries: Omninstall now starts with bin/omninstall.
exec "$(dirname "$(readlink -f "$0")")/omninstall" "$@"
