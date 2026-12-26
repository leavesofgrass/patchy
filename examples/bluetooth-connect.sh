#!/bin/sh
# bluetooth-connect.sh: find a Bluetooth device, pick it from a numbered
# list, and pair, trust and connect it.
#
# Usage: sh bluetooth-connect.sh [SECONDS]
#   SECONDS  how long to scan, 5 to 60, default 15
#
# An example, to copy and change. It needs only bluetoothctl, and it
# works for any kind of device: a headset, a keyboard, a Braille display,
# a radio. Put the device in its pairing mode first.
#
# What it shows, with made-up devices:
#
#   Scanning for 15 seconds. Wait.
#   Devices: 2
#   1 Blue Headset
#   2 Type Board
#   Type a number, or Enter to leave:
#
# A device is known to Bluetooth by its address, six pairs such as
# AA:BB:CC:DD:EE:FF. The list shows names: the address is shown only for
# a device that gives no name.
#
# It asks before it pairs, and it changes nothing with no terminal.
# Exit status: 0 connected, 1 not connected or left alone, 2 usage.
set -u

SECONDS_TO_SCAN=${1:-15}
case "$SECONDS_TO_SCAN" in
    '' | *[!0-9]* | 0*) echo "Fail: the seconds are a number, 5 to 60." >&2; exit 2 ;;
esac
if [ "$SECONDS_TO_SCAN" -lt 5 ] || [ "$SECONDS_TO_SCAN" -gt 60 ]; then
    echo "Fail: the seconds are a number, 5 to 60." >&2
    exit 2
fi
if ! command -v bluetoothctl >/dev/null 2>&1; then
    echo "Fail: there is no bluetoothctl command here." >&2
    exit 1
fi
if [ ! -t 0 ]; then
    echo "Fail: this asks questions, so it needs a terminal." >&2
    exit 1
fi

echo "Scanning for $SECONDS_TO_SCAN seconds. Wait."
bluetoothctl --timeout "$SECONDS_TO_SCAN" scan on >/dev/null 2>&1

# One line a device: its address, a tab, its name. In order of name.
LIST=$(bluetoothctl devices 2>/dev/null | awk '
    $1 == "Device" {
        address = $2
        name = $0
        sub(/^Device [^ ]+ ?/, "", name)
        plain = address
        gsub(/:/, "-", plain)
        if (name == "" || name == plain) name = "No name, " address
        print address "\t" name
    }' | sort -f -t "	" -k 2)
if [ -z "$LIST" ]; then
    echo "Devices: none answered."
    echo "Is it in its pairing mode?"
    exit 1
fi
COUNT=$(echo "$LIST" | wc -l | tr -d ' ')
echo "Devices: $COUNT"
echo "$LIST" | awk -F "\t" '{ print NR " " $2 }'

printf 'Type a number, or Enter to leave: '
read -r PICK || PICK=""
case "$PICK" in
    '') echo "Left alone."; exit 1 ;;
    *[!0-9]*) echo "Fail: $PICK is not a number from the list." >&2; exit 2 ;;
esac
if [ "$PICK" -lt 1 ] || [ "$PICK" -gt "$COUNT" ]; then
    echo "Fail: $PICK is not a number from the list." >&2
    exit 2
fi
ADDRESS=$(echo "$LIST" | awk -F "\t" -v n="$PICK" 'NR == n { print $1 }')
NAME=$(echo "$LIST" | awk -F "\t" -v n="$PICK" 'NR == n { print $2 }')

# is KEY: true when the device's facts say "KEY: yes".
is() {
    bluetoothctl info "$ADDRESS" 2>/dev/null | grep -q -F -e "$1: yes"
}

printf 'Pair and connect %s? Type y or n: ' "$NAME"
read -r ANSWER || ANSWER=""
case "$ANSWER" in
    y | Y | yes) ;;
    *) echo "Left alone."; exit 1 ;;
esac

if is Paired; then
    echo "Already paired: $NAME"
else
    bluetoothctl pair "$ADDRESS" >/dev/null 2>&1
    if ! is Paired; then
        echo "Fail: not paired: $NAME" >&2
        echo "If it shows a code, pair it by hand:" >&2
        echo "bluetoothctl, then: pair ADDRESS" >&2
        exit 1
    fi
    echo "Paired: $NAME"
fi
bluetoothctl trust "$ADDRESS" >/dev/null 2>&1
if is Trusted; then
    echo "Trusted: it may connect by itself."
fi
if ! is Connected; then
    bluetoothctl connect "$ADDRESS" >/dev/null 2>&1
fi
if is Connected; then
    echo "Connected: $NAME"
    exit 0
fi
echo "Fail: paired, but not connected: $NAME" >&2
exit 1
