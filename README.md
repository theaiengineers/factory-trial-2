# Opening hours

A small website that shows a shop's opening hours, with the company's policies and articles. `data/hours.json` holds the hours; `python3 -m sitegen` builds the pages into `site/`.

    python3 -m sitegen            # writes site/index.html, site/policies/ and site/articles/
    python3 -m unittest discover -s tests

## Policies and articles

The same line also publishes two kinds of written work, in Markdown:

- **Policies**, in `policies/<name>.md`: the rules Example Co staff work to. Each starts with its details (`title`, `owner`, `version`, `approved`, `review_by`) between two `---` lines, and has the sections Purpose, Scope, Policy, Responsibilities and Exceptions, in that order.
- **Articles**, in `articles/<name>.md`: news and notes. Each starts with `title` (70 characters at most), `author`, `date` and `summary` (160 characters at most), and ends with a `## Sources` section of `https://` links supporting what it says.

Check them before opening a pull request:

    python3 -m doccheck           # prints every problem, or one all-clear line

The `tests` check runs the same checker, so a document with a problem cannot merge. It checks **form**: the details at the top are complete and valid (real dates; a policy's review no more than 12 months after approval; `version` like `1.0`), the policy sections, file names (lower-case words joined by hyphens), that links are `https://` or point at another policy or article that exists, no `TODO`, `TBC` or "lorem ipsum", no `#` heading in the text (the title comes from the details) and no heading that skips a level. For articles it also checks the Sources section, doubled spaces, and the house style in `style/house.txt`: phrases not to use and common misspellings, one rule per line, which editors can change without touching code.

It does **not** check meaning: whether a policy is sensible, approved or consistent with the others, whether an article's statements are true or supported by its sources, or whether the sources still say what they did. That is the reviewer's job (`docs/REVIEW_STANDARD.md`), and policies, articles and the house style are always reviewed, though they are Markdown.

They are published with the opening-hours page: the policy register at `policies/`, each policy at `policies/<name>/`, the articles, newest first, at `articles/`, and each article at `articles/<name>/`. A change to a policy is high risk, so its release waits for a person; an article goes out without one, unless something else in the release holds it.

## Where it runs

The page is published with GitHub Pages, from this repository, at https://theaiengineers.github.io/factory-trial-2/. There is one environment, the public page, and no test copy.

## How it is released

Releases are run by the factory line described in `factory.yml` (the line `pages`):

- A merge to `main` starts the `release` workflow. The factory's release gate decides whether it may go out without a person. When it holds, it opens an issue titled "[ACTION NEEDED] Release of ... is waiting for a person".
- **To release by hand:** Actions, the `release` workflow, "Run workflow" on `main`, and type `release`.
- The release builds the page from the commit, publishes it, and ends green only when the public page shows that commit. It does not ask whether the page is well: that is the watch's question.
- The release's last job, `start-watch`, then starts the `release-watch` workflow on that release (its run is named `watch after release run <id>`). For 30 minutes it keeps asking `scripts/live_check.sh` whether the page is well. Two "not well" answers in a row and it runs `scripts/undo_release.sh`, which publishes again the page that was live before, and opens an issue. Well means the home page shows every day, the total and its commit, and that `policies/` and `articles/` answer with their headings and commit. (So an undo to a commit from before policies and articles existed would leave a page the check calls not well.)

**What the undo puts back, and what it does not.** It puts back the page as it was built from the commit that was live before the release; a release changes nothing else. It does not change `main`: the change that went wrong is still there and would go out again, so revert or fix it before closing the issue. It cannot undo the very first release, because there was no page before it. To put an earlier page back by hand, run the `undo-release` workflow with that commit's full id.

Changes come in by pull request. The `tests` workflow runs the tests on every pull request. The `independent-review` status comes from the factory's gate (`factory-gate`), which starts after the small `factory-pull-request` workflow has run, on a comment, and on a sweep every half hour; a pull request with no status yet gets one from a comment or the next sweep.

This is a throwaway project for trying things out. Nothing here matters to anyone.
