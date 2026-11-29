#!/usr/bin/env bash
# Builds the page for publishing:  build.sh SOURCE COMMIT OUT
#
# Builds SOURCE (a checkout of COMMIT) into OUT, and writes OUT/replaced.txt: the commit of the page that is
# live now and is about to be replaced (`none` when there is no page yet). The undo reads it to know what to
# put back. Fails, publishing nothing, when it cannot find out what is live.
set -eu
src=$1 commit=$2 out=$3
here=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$out"
out=$(cd "$out" && pwd)

(cd "$src" && SITE_VERSION="$commit" SITE_OUT="$out" python3 -m sitegen)

set +e
page=$(bash "$here/live_page.sh"); answered=$?
set -e
case $answered in
  0) replaced=$(printf '%s\n' "$page" | bash "$here/version_of.sh")
     [ -n "$replaced" ] || { echo "The live page does not say which commit it was built from: stopping, since it could not be put back."; exit 1; } ;;
  4) replaced=none ;;
  *) echo "Could not read the live page to note what is being replaced: stopping."; exit 1 ;;
esac
printf '%s\n' "$replaced" > "$out/replaced.txt"
echo "Built $commit into $out; it replaces: $replaced"
