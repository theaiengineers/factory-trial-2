#!/usr/bin/env bash
# Is the live page well? Run by the watch after a release.
#
#   exit 0    it is well
#   exit 10   it is NOT well (two of these in a row and the watch undoes the release)
#   anything else: could not tell (the page could not be fetched at all)
#
# Well means: the public page answers, shows every day of the week and the week's total, and says which commit it
# was built from; and the policy register (policies/) and the list of articles (articles/) answer, each shows its
# heading, and each says which commit it was built from.
#
# It does NOT ask whether the page is the release being watched. Whether a release has arrived is the release's
# own last step. If this compared the page with FACTORY_RELEASE_HEAD it would answer "not well" for a healthy
# page whenever a later release went out during the watch, and again after every undo (the page then shows the
# commit that was put back): both happened, and the first raised a false alarm.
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

for section in policies:Policies articles:Articles; do
  path=${section%%:*}/ heading=${section#*:}
  sub=$(bash "$here/release/live_page.sh" "$path")
  case $? in
    0) ;;
    4) echo "NOT WELL: there is no $path page at the public address (404)."; exit 10 ;;
    *) echo "Could not tell: the $path page could not be fetched."; exit 3 ;;
  esac
  case "$sub" in
    *"<h1>$heading</h1>"*) ;;
    *) echo "NOT WELL: the $path page does not show its heading, $heading."; exit 10 ;;
  esac
  if [ -z "$(printf '%s\n' "$sub" | bash "$here/release/version_of.sh")" ]; then
    echo "NOT WELL: the $path page does not say which commit it was built from."; exit 10
  fi
done

echo "Well: the page shows every day and the total, built from $live; the policies and articles pages answer."
exit 0
