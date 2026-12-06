# Opening hours

A one-page website that shows a small shop's opening hours. `data/hours.json` holds the hours; `python3 -m sitegen` builds the page into `site/`.

    python3 -m sitegen            # writes site/index.html
    python3 -m unittest discover -s tests

## Where it runs

The page is published with GitHub Pages, from this repository, at https://theaiengineers.github.io/factory-trial-2/. There is one environment, the public page, and no test copy.

## How it is released

Releases are run by the factory line described in `factory.yml` (the line `pages`):

- A merge to `main` starts the `release` workflow. The factory's release gate decides whether it may go out without a person. When it holds, it opens an issue titled "[ACTION NEEDED] Release of ... is waiting for a person".
- **To release by hand:** Actions, the `release` workflow, "Run workflow" on `main`, and type `release`.
- The release builds the page from the commit, publishes it, and ends green only when the public page shows that commit. It does not ask whether the page is well: that is the watch's question.
- The release's last job, `start-watch`, then starts the `release-watch` workflow on that release (its run is named `watch after release run <id>`). For 30 minutes it keeps asking `scripts/live_check.sh` whether the page is well. Two "not well" answers in a row and it runs `scripts/undo_release.sh`, which publishes again the page that was live before, and opens an issue.

**What the undo puts back, and what it does not.** It puts back the page as it was built from the commit that was live before the release; a release changes nothing else. It does not change `main`: the change that went wrong is still there and would go out again, so revert or fix it before closing the issue. It cannot undo the very first release, because there was no page before it. To put an earlier page back by hand, run the `undo-release` workflow with that commit's full id.

Changes come in by pull request. The `tests` workflow runs the tests on every pull request. The `independent-review` status comes from the factory's gate (`factory-gate`), which starts after the small `factory-pull-request` workflow has run, on a comment, and on a sweep every half hour; a pull request with no status yet gets one from a comment or the next sweep.

This is a throwaway project for trying things out. Nothing here matters to anyone.
