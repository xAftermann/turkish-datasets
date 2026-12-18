#!/usr/bin/env python3
"""One entry point for all tools.
(xafterman · woldan · xaeonn · wno91x)

  python tdc.py validate <file.jsonl>
  python tdc.py review-sample <submissions/handle.jsonl> [--rate 0.1]
  python tdc.py review-set <datasets/name> [--n 100]   (one sample over all files, for model-generated data)
  python tdc.py review-score  <reviews/handle.csv> [--meta datasets/x/meta.json]
  python tdc.py contamination <data.jsonl> <bench.jsonl> ... [--meta ...]
  python tdc.py build <datasets/x>
  python tdc.py card  <datasets/x>
  python tdc.py score <data.jsonl> [score.py options]
  python tdc.py compare <a.jsonl:field1,field2> <b.jsonl:text> ...
  python tdc.py prefs check|sample|score ...  (preference pairs for DPO)
  python tdc.py pairgen <datasets/name>       (rule-based preference pairs)
  python tdc.py test
"""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
S = os.path.join(ROOT, "scoring")
CMDS = {
    "validate": [os.path.join(S, "validate.py")],
    "review-sample": [os.path.join(S, "review.py"), "sample"],
    "review-set": [os.path.join(S, "review.py"), "sample-set"],
    "review-score": [os.path.join(S, "review.py"), "score"],
    "contamination": [os.path.join(S, "contamination.py")],
    "build": [os.path.join(S, "build.py")],
    "card": [os.path.join(S, "card.py")],
    "score": [os.path.join(S, "score.py")],
    "compare": [os.path.join(S, "compare.py")],
    "prefs": [os.path.join(S, "prefs.py")],
    "pairgen": [os.path.join(S, "pairgen.py")],
}


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        sys.exit(__doc__)
    cmd, rest = sys.argv[1], sys.argv[2:]
    if cmd == "test":
        r = subprocess.run([sys.executable, "-I", "-m", "unittest", "discover", "-s",
                            os.path.join(ROOT, "tests"), "-p", "*tests.py", "-v"], cwd=ROOT)
        sys.exit(r.returncode)
    if cmd not in CMDS:
        sys.exit(f"unknown command '{cmd}'\n" + __doc__)
    sys.exit(subprocess.run([sys.executable, "-I"] + CMDS[cmd] + rest).returncode)


if __name__ == "__main__":
    main()
