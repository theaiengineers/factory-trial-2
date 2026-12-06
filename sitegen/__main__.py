import os
import pathlib
import sys

from . import ROOT, build
from .documents import BuildRefused

try:
    print(build(pathlib.Path(os.environ.get("SITE_OUT") or ROOT / "site"), os.environ.get("SITE_VERSION", "")))
except BuildRefused as refused:
    sys.exit(str(refused))
