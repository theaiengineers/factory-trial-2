#!/usr/bin/env bash
# Puts back the page that was live before a release. Run by the watch, once, when a release has gone wrong.
#
#   exit 0    the page that was there before is live again
#   anything else: the undo did not finish; a person has to look
#
# The watch gives FACTORY_RELEASE_RUN (the run that released) and FACTORY_RELEASE_HEAD (the commit that went
# wrong). Every release publishes `replaced.txt` beside the page: the commit of the page it took the place of.
# This reads that from the release run's own artifact (not from the live page, which may be the thing that is
# broken), starts the `undo-release` workflow to build and publish that commit again, and waits until the live
# page shows it.
#
# What this does NOT put back: nothing else is changed by a release, so there is nothing else to put back. But
# the branch still holds the change that went wrong; revert or fix it there before the next release.
# It cannot undo the very first release (there was no page before it): that is left to a person.
set -u
here=$(cd "$(dirname "$0")" && pwd)
export GH_TOKEN=${GH_TOKEN:-${GITHUB_TOKEN:-}}
repo=${GITHUB_REPOSITORY:?GITHUB_REPOSITORY is not set}
run=${FACTORY_RELEASE_RUN:?FACTORY_RELEASE_RUN is not set: which release is to be undone?}

work=$(mktemp -d)
if ! gh run download "$run" --repo "$repo" --name github-pages --dir "$work"; then
  echo "The undo did not finish: the page artifact of release run $run could not be read."; exit 1
fi
before=$(tar -xOf "$work/artifact.tar" ./replaced.txt 2>/dev/null | tr -d '[:space:]')
case "$before" in
  none) echo "The undo did not finish: there was no page before this release, so there is nothing to put back."; exit 1 ;;
esac
if ! printf '%s' "$before" | grep -Eq '^[0-9a-f]{40}$'; then
  echo "The undo did not finish: the release did not record which page it replaced."; exit 1
fi

if [ "$before" = "${FACTORY_RELEASE_HEAD:-}" ]; then
  echo "The undo did not finish: the release recorded its own commit as the page it replaced (it was run twice), so what was there before is not known."; exit 1
fi

echo "Putting back the page built from $before."
if ! gh workflow run undo-release.yml --repo "$repo" --ref main -f commit="$before"; then
  echo "The undo did not finish: the undo-release workflow could not be started."; exit 1
fi

# Up to twelve minutes for that workflow to publish; the watch allows the undo fifteen.
for _ in $(seq 1 48); do
  sleep 15
  live=$(bash "$here/release/live_page.sh" 2>/dev/null | bash "$here/release/version_of.sh")
  if [ "$live" = "$before" ]; then
    echo "The page built from $before is live again."
    exit 0
  fi
done
echo "The undo did not finish: after twelve minutes the live page still does not show $before. Look at the runs of the undo-release workflow."
exit 1
