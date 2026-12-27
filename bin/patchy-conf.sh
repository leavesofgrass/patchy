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

# Where patchy keeps its small working files. A container often has no
# runtime folder, so a folder under the temporary one stands in.
if [ -d "$XDG_RUNTIME_DIR" ] && [ -w "$XDG_RUNTIME_DIR" ]; then
    RUN_DIR="$XDG_RUNTIME_DIR"
else
    RUN_DIR="${TMPDIR:-/tmp}/patchy-$(id -u)"
    mkdir -p "$RUN_DIR" && chmod 700 "$RUN_DIR"
fi

# Another sound server to use, such as the machine's own socket mounted
# into a container. The environment wins over the setting.
if [ -z "${PULSE_SERVER:-}" ]; then
    PULSE_SERVER=$(conf_get sound-server "")
    if [ -n "$PULSE_SERVER" ]; then
        export PULSE_SERVER
    else
        unset PULSE_SERVER
    fi
fi

# How a sender or a player is kept running: as a systemd user service
# where there is one, and directly where there is none, as in a
# container. PATCHY_JOBS, set to systemd or direct, decides it by hand.
case "${PATCHY_JOBS:-}" in
    systemd | direct)
        JOBS="$PATCHY_JOBS"
        ;;
    *)
        if command -v systemd-run >/dev/null 2>&1 && systemctl --user show-environment >/dev/null 2>&1; then
            JOBS=systemd
        else
            JOBS=direct
        fi
        ;;
esac

# job_pid UNIT: the process number of a directly run job, or nothing.
job_pid() {
    JOB_PID=$(cat "$RUN_DIR/$1.pid" 2>/dev/null)
    case "$JOB_PID" in
        "" | *[!0-9]*) return 1 ;;
    esac
    if kill -0 "$JOB_PID" 2>/dev/null; then
        echo "$JOB_PID"
        return 0
    fi
    return 1
}

# job_running UNIT
job_running() {
    if [ "$JOBS" = "systemd" ]; then
        systemctl --user is-active --quiet "$1"
    else
        job_pid "$1" >/dev/null
    fi
}

# job_need: the commands this way of running needs.
job_need() {
    if [ "$JOBS" = "systemd" ]; then
        need_command systemd-run
    else
        need_command timeout
    fi
}

# job_start UNIT SECONDS COMMAND...: run the command for at most that
# long. JOB_SETENV, when set, is NAME=VALUE for the command.
job_start() {
    JOB_UNIT="$1"
    JOB_TIME="$2"
    shift 2
    if [ "$JOBS" = "systemd" ]; then
        if [ -n "${JOB_SETENV:-}" ]; then
            systemd-run --user --quiet --collect --unit="$JOB_UNIT" -p RuntimeMaxSec="$JOB_TIME" -p TimeoutStopSec=2 --setenv="$JOB_SETENV" "$@"
        else
            systemd-run --user --quiet --collect --unit="$JOB_UNIT" -p RuntimeMaxSec="$JOB_TIME" -p TimeoutStopSec=2 "$@"
        fi
        return $?
    fi
    # Directly: it goes on after this command ends, and timeout ends it.
    nohup timeout -k 3 "$JOB_TIME" "$@" >"$RUN_DIR/$JOB_UNIT.log" 2>&1 </dev/null &
    echo "$!" >"$RUN_DIR/$JOB_UNIT.pid"
    date >"$RUN_DIR/$JOB_UNIT.since"
    return 0
}

# job_stop UNIT: true when it was running.
job_stop() {
    if [ "$JOBS" = "systemd" ]; then
        if systemctl --user is-active --quiet "$1"; then
            systemctl --user stop "$1"
            systemctl --user reset-failed "$1" >/dev/null 2>&1
            return 0
        fi
        systemctl --user reset-failed "$1" >/dev/null 2>&1
        return 1
    fi
    if JOB_OLD=$(job_pid "$1"); then
        kill "$JOB_OLD" 2>/dev/null
        for JOB_WAIT in 1 2 3; do
            kill -0 "$JOB_OLD" 2>/dev/null || break
            sleep 1
        done
        kill -9 "$JOB_OLD" 2>/dev/null
        : >"$RUN_DIR/$1.pid"
        return 0
    fi
    return 1
}

# job_last UNIT: the job's last lines, for a failure.
job_last() {
    if [ "$JOBS" = "systemd" ]; then
        journalctl --user-unit "$1" -n 5 --no-pager -o cat 2>/dev/null
    else
        tail -n 5 "$RUN_DIR/$1.log" 2>/dev/null
    fi
}

# job_since UNIT: when it started.
job_since() {
    if [ "$JOBS" = "systemd" ]; then
        systemctl --user show "$1" -p ActiveEnterTimestamp --value
    else
        cat "$RUN_DIR/$1.since" 2>/dev/null
    fi
}

# job_list PREFIX: the running jobs whose names start with the prefix.
job_list() {
    if [ "$JOBS" = "systemd" ]; then
        systemctl --user list-units --no-legend --plain --state=active "$1*" 2>/dev/null | cut -d" " -f1 | sed -e "s/[.]service$//"
        return 0
    fi
    for JOB_FILE in "$RUN_DIR/$1"*.pid; do
        [ -e "$JOB_FILE" ] || continue
        JOB_NAME=$(basename "$JOB_FILE" .pid)
        if job_running "$JOB_NAME"; then
            echo "$JOB_NAME"
        fi
    done
    return 0
}

need_command() {
    if ! command -v "$1" >/dev/null 2>&1; then
        echo "Fail: this machine has no $1 command." >&2
        return 1
    fi
    return 0
}
