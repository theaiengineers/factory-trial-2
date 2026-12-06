#!/usr/bin/env bash
# Fetches the live page, past the cache, for the release, the live check and the undo.
#
#   live_page.sh            the home page (what the release and the undo read: keep it that way)
#   live_page.sh PATH       a page under it, for example `policies/` (used by the live check)
#
#   prints the page and exits 0     the page answered
#   exit 4                          there is no page (404)
#   anything else                   it could not be fetched (the network, or GitHub Pages itself in trouble)
set -u

LIVE_URL=${LIVE_URL:-https://theaiengineers.github.io/factory-trial-2/}
out=$(mktemp)
code=$(curl --silent --show-error --max-time 20 --output "$out" --write-out '%{http_code}' \
  "${LIVE_URL}${1:-}?fresh=$(date +%s)-$RANDOM") || { rm -f "$out"; exit 3; }
case "$code" in
  200) cat "$out"; rm -f "$out"; exit 0 ;;
  404) rm -f "$out"; exit 4 ;;
  *)   echo "the live page answered $code" >&2; rm -f "$out"; exit 3 ;;
esac
