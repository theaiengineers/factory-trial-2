# Notes for agents working here

**How changes are made here.** Every change goes in by pull request. Run the tests before you open one: `python3 -m unittest discover -s tests`. Do not review your own change and do not post a review record for it. When the checks are green, ask for an independent review as `docs/REVIEW_STANDARD.md` describes. A new commit after a review needs a new review. Changes to `factory.yml` and the review standard are always high risk, and so is anything in the risk areas `factory.yml` lists (the workflows, and anything that publishes the page). If a check blocks you, say so; do not look for a way round it.

**Policies and articles.** If you change anything in `policies/`, `articles/` or `style/`, run `python3 -m doccheck` and fix every problem it prints before opening a pull request. These documents are always reviewed, even though they are Markdown, and a policy change is high risk.
