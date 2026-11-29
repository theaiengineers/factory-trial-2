#!/usr/bin/env bash
# Reads a page on standard input and prints the commit it was built from (the 40 characters in its
# `<!-- version: ... -->` line), or nothing when it has none.
set -u
sed -n 's/^<!-- version: \([0-9a-f]\{40\}\) -->$/\1/p' | head -1
