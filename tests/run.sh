#!/bin/sh
# tests/run.sh: every Python-driven test, on a Linux machine or in a
# container. Nothing real is called: see tests/harness.py.
#
#   sh tests/run.sh [REPO] [unittest words]
#
# It works on a copy, so the repository can be mounted read only.
set -u
SRC=${1:-$(cd "$(dirname "$0")/.." && pwd)}
[ "$#" -gt 0 ] && shift
WORK=$(mktemp -d)
for ITEM in patchy lib bin tests examples; do
    if [ -e "$SRC/$ITEM" ]; then
        cp -R "$SRC/$ITEM" "$WORK/"
    fi
done
chmod +x "$WORK/patchy" "$WORK"/bin/* "$WORK"/tests/stand-ins/*
cd "$WORK" || exit 2
python3 --version
python3 -B -m unittest discover -s tests -t tests "$@"
# The copy is left in the temporary folder: this script deletes nothing.
