# Opening hours

A one-page website that shows a small shop's opening hours. `data/hours.json` holds the hours; `python3 -m sitegen` builds the page into `site/`.

    python3 -m sitegen            # writes site/index.html
    python3 -m unittest discover -s tests

## Where it runs

The page is meant to be published with GitHub Pages, from this repository (Pages is switched on, with "GitHub Actions" as its source). **Nothing publishes it yet**: so far the page has been built and looked at on a laptop. There is one environment, the public page, and no test copy.

Changes come in by pull request. The `tests` workflow runs the tests on every pull request.

This is a throwaway project for trying things out. Nothing here matters to anyone.

The hours are checked each week.
