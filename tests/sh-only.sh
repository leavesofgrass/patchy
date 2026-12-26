#!/bin/sh
# sh-only.sh: the stream scripts alone, on a machine with a plain sh and
# no Python, as a small board may be. Nothing real is called: ffmpeg,
# systemctl, systemd-run, ssh and tailscale are the stand-ins.
#
#   sh tests/sh-only.sh [REPO]
set -u
SRC=${1:-$(cd "$(dirname "$0")/.." && pwd)}
WORK=$(mktemp -d)
cp -R "$SRC/patchy" "$SRC/bin" "$WORK/"
mkdir "$WORK/stand-ins" "$WORK/state" "$WORK/home" "$WORK/run"
for NAME in ffmpeg systemctl systemd-run ssh tailscale journalctl; do
    cp "$SRC/tests/stand-ins/$NAME" "$WORK/stand-ins/"
done
chmod +x "$WORK/patchy" "$WORK"/bin/* "$WORK"/stand-ins/*
PATH="$WORK/stand-ins:$PATH"
TEST_STATE="$WORK/state"
HOME="$WORK/home"
XDG_RUNTIME_DIR="$WORK/run"
PATCHY_SETTLE=0
PATCHY_CONF="$WORK/patchy.conf"
PATCHY_TARGETS="$WORK/targets"
PATCHY_PYTHON=no-such-python
export PATH TEST_STATE HOME XDG_RUNTIME_DIR PATCHY_SETTLE PATCHY_CONF PATCHY_TARGETS PATCHY_PYTHON
: >"$PATCHY_CONF"

PASSED=0
FAILED=0
# expect STATUS TEXT WORDS...: run patchy with the words; the exit status
# and one line of what it printed must match.
expect() {
    WANT_CODE="$1"
    WANT_TEXT="$2"
    shift 2
    GOT=$(sh "$WORK/patchy" "$@" 2>&1 </dev/null)
    CODE=$?
    if [ "$CODE" -eq "$WANT_CODE" ] && echo "$GOT" | grep -q -F -e "$WANT_TEXT"; then
        PASSED=$((PASSED + 1))
    else
        FAILED=$((FAILED + 1))
        echo "Fail: patchy $*"
        echo "Wanted exit $WANT_CODE and: $WANT_TEXT"
        echo "Got exit $CODE and:"
        echo "$GOT"
    fi
}

expect 0 "Usage: patchy listen play" listen
expect 0 "Not playing on" listen status
expect 0 "Nothing is heard: no output is set." listen play 5
expect 0 "Playing on" listen status
expect 0 "Quiet:" listen quiet
expect 0 "Nothing was playing" listen quiet
expect 2 "Fail: the minutes are a number, 1 to 480." listen play 500
expect 2 "is not a listen word" listen dance
expect 1 "Fail: no sender is set." listen start
echo "listen-sender bench" >"$PATCHY_CONF"
expect 0 "bench is sending to" listen start 10
expect 0 "Quiet:" listen stop
expect 0 "Pass: the stream arrives and holds sound." listen check
echo "listen-port 99" >"$PATCHY_CONF"
expect 2 "Fail: the port is a number, 1024 to 65535." listen play
: >"$PATCHY_CONF"
expect 0 "Devices to send to: none listed." send list
echo "phone 192.0.2.10 8090" >"$PATCHY_TARGETS"
expect 0 "phone" send list
expect 0 "Nothing was sending to 192.0.2.10 port 8090." send stop phone
expect 1 "Fail: no device is named nobody." send nobody
expect 2 "Fail: the port is a number, 1024 to 65535." send 192.0.2.10 80
# Sending checks its source through the Python side: with no Python it
# must fail in words and start nothing.
expect 1 "Fail: patchy needs Python 3.11 or later." send phone
expect 1 "Fail: patchy needs Python 3.11 or later." status
if grep -q -F -e "patchy-send" "$TEST_STATE/calls.log" && grep -F -e "systemd-run" "$TEST_STATE/calls.log" | grep -q -F -e "patchy-send"; then
    FAILED=$((FAILED + 1))
    echo "Fail: a sender was started with no check of its source."
else
    PASSED=$((PASSED + 1))
fi

# The copy is left in the temporary folder: this script deletes nothing.
if [ "$FAILED" -eq 0 ]; then
    echo "Pass: $PASSED stream checks under a plain sh."
    exit 0
fi
echo "Fail: $FAILED of $((PASSED + FAILED)) stream checks."
exit 1
