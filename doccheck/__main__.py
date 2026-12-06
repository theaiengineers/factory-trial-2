import sys

from . import ROOT, check_all

problems = check_all(ROOT)
for problem in problems:
    print(problem)
if problems:
    print(f"{len(problems)} problem{'s' if len(problems) != 1 else ''} in the policies and articles.")
    sys.exit(1)
print("All clear: every policy and article passes the checks.")
