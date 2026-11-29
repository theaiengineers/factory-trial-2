import os
import pathlib

from . import ROOT, build

print(build(pathlib.Path(os.environ.get("SITE_OUT") or ROOT / "site"), os.environ.get("SITE_VERSION", "")))

# a comment added to try the review gate
# a second comment, to see the review go stale
