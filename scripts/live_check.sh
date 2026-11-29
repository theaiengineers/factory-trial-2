#!/usr/bin/env bash
# Is the live page well? Run by the watch after a release, and by the release itself before it ends.
#
#   exit 0    it is well
#   exit 10   it is NOT well (two of these in a row and the watch undoes the release)
#   anything else: could not tell (the page could not be fetched at all)
#
# Well means: the public page answers, shows every day of the week and the week's total, and says which commit it
# was built from. When the watch (or the release) says which commit was released, in FACTORY_RELEASE_HEAD, the
# page must be built from that commit. Run by hand with nothing set, any commit will do.
#
# After the watch has undone a release it runs this once more, still naming the release it undid. The page then
# shows the commit that was put back, so this answers "not well": the page is not that release. That is expected.
set -u
here=$(cd "$(dirname "$0")" && pwd)

page=$(bash "$here/release/live_page.sh")
case $? in
  0) ;;
  4) echo "NOT WELL: there is no page at the public address (404)."; exit 10 ;;
  *) echo "Could not tell: the live page could not be fetched."; exit 3 ;;
esac

for day in Monday Tuesday Wednesday Thursday Friday Saturday Sunday; do
  case "$page" in
    *"<th>$day</th>"*) ;;
    *) echo "NOT WELL: the page does not show $day."; exit 10 ;;
  esac
done

if ! printf '%s\n' "$page" | grep -Eq '<p>Open [0-9]+(\.[0-9]+)? hours a week\.</p>'; then
  echo "NOT WELL: the page does not show the week's total."; exit 10
fi

live=$(printf '%s\n' "$page" | bash "$here/release/version_of.sh")
if [ -z "$live" ]; then
  echo "NOT WELL: the page does not say which commit it was built from."; exit 10
fi
if [ -n "${FACTORY_RELEASE_HEAD:-}" ] && [ "$live" != "$FACTORY_RELEASE_HEAD" ]; then
  echo "NOT WELL: the page is built from $live, not from the release $FACTORY_RELEASE_HEAD."; exit 10
fi

echo "Well: the page shows every day and the total, built from $live."
exit 0
