# patchy-conf.sh: read by the stream scripts with the dot command.
# It finds patchy's folder and its settings file, and reads one setting.
# The settings file is plain text: a word, a space, the value.

if [ -z "${PATCHY_HOME:-}" ]; then
    PATCHY_HOME=$(cd "$(dirname "$0")/.." && pwd)
    export PATCHY_HOME
fi

if [ -z "${XDG_RUNTIME_DIR:-}" ]; then
    XDG_RUNTIME_DIR="/run/user/$(id -u)"
    export XDG_RUNTIME_DIR
fi

CONFIG_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/patchy"

# The same order as the Python side: the named file, the user's, then one
# beside the patchy command.
CONF=
if [ -n "${PATCHY_CONF:-}" ]; then
    CONF="$PATCHY_CONF"
elif [ -f "$CONFIG_DIR/patchy.conf" ]; then
    CONF="$CONFIG_DIR/patchy.conf"
elif [ -f "$PATCHY_HOME/patchy.conf" ]; then
    CONF="$PATCHY_HOME/patchy.conf"
fi

# conf_get WORD DEFAULT: the value of the first line that starts with WORD.
conf_get() {
    CONF_VALUE=
    if [ -n "$CONF" ] && [ -r "$CONF" ]; then
        CONF_VALUE=$(WANTED="$1" awk '$1 == ENVIRON["WANTED"] { $1 = ""; sub(/^ +/, ""); print; exit }' "$CONF")
    fi
    echo "${CONF_VALUE:-$2}"
}

# check_minutes N: 1 to 480.
check_minutes() {
    case "$1" in
        "" | *[!0-9]* | 0* | ????*)
            echo "Fail: the minutes are a number, 1 to 480." >&2
            return 1
            ;;
    esac
    if [ "$1" -gt 480 ]; then
        echo "Fail: the minutes are a number, 1 to 480." >&2
        return 1
    fi
    return 0
}

# check_port N: 1024 to 65535.
check_port() {
    case "$1" in
        "" | *[!0-9]* | 0* | ??????*)
            echo "Fail: the port is a number, 1024 to 65535." >&2
            return 1
            ;;
    esac
    if [ "$1" -lt 1024 ] || [ "$1" -gt 65535 ]; then
        echo "Fail: the port is a number, 1024 to 65535." >&2
        return 1
    fi
    return 0
}

need_command() {
    if ! command -v "$1" >/dev/null 2>&1; then
        echo "Fail: this machine has no $1 command." >&2
        return 1
    fi
    return 0
}
