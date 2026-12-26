#!/bin/sh
# run-on-windows.sh: the tests, in containers with no network, from Git
# Bash on a Windows computer with Docker. The repository is mounted read
# only. Words after it go to unittest, for example: -k menu
#
#   sh tests/run-on-windows.sh
#
# It uses two images that must be there already; it downloads nothing:
#   python:3.11-slim-bookworm   the Python-driven tests
#   debian:12-slim              the stream scripts alone, under dash
REPO=$(cd "$(dirname "$0")/.." && pwd -W)
echo "Python tests, in python:3.11-slim-bookworm:"
MSYS_NO_PATHCONV=1 timeout 900 docker run --rm --pull never --network none -v "$REPO:/repo:ro" python:3.11-slim-bookworm sh /repo/tests/run.sh /repo "$@"
FIRST=$?
echo "Stream scripts, in debian:12-slim:"
MSYS_NO_PATHCONV=1 timeout 300 docker run --rm --pull never --network none -v "$REPO:/repo:ro" debian:12-slim sh /repo/tests/sh-only.sh /repo
SECOND=$?
if [ "$FIRST" -eq 0 ] && [ "$SECOND" -eq 0 ]; then
    echo "Pass: both test runs."
    exit 0
fi
echo "Fail: Python tests exit $FIRST, stream scripts exit $SECOND."
exit 1
