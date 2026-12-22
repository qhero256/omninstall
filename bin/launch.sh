#!/bin/sh
# Copyright © 2026 Qhero (https://qhero.net) · No warranty · Additional terms (GPL section 7): LEGAL.md
# SPDX-License-Identifier: GPL-3.0-or-later
# Kept for old menu entries: Omninstall now starts with bin/omninstall.
exec "$(dirname "$(readlink -f "$0")")/omninstall" "$@"
