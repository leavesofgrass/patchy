"""Running the system's own commands: pactl, bluetoothctl and the like."""

import os
import subprocess

MISSING = 127
TOO_LONG = 124


def sound_server():
    """The address of another sound server to use, or an empty text.

    The environment's PULSE_SERVER wins; then the sound-server setting.
    This is how patchy inside a container reaches the machine's own
    sound server, through a socket mounted into the container.
    """
    named = os.environ.get("PULSE_SERVER")
    if named:
        return named
    from . import settings

    _, pairs, _ = settings.read()
    for word, value in pairs:
        if word == "sound-server":
            return value
    return ""


def in_container():
    """True where the usual marks of a container are found."""
    return any(os.path.exists(mark) for mark in ("/.dockerenv", "/run/.containerenv"))


def run(args, timeout=20, text_in=None):
    """Run one command. Returns (exit code, what it printed, its errors).

    The command reads nothing from the terminal: its input is text_in, or
    empty. Messages are asked for in plain English, so they can be read.
    """
    env = dict(os.environ)
    env["LC_ALL"] = "C"
    env["NO_COLOR"] = "1"
    server = sound_server()
    if server:
        env["PULSE_SERVER"] = server
    try:
        done = subprocess.run(
            args,
            input=text_in if text_in is not None else "",
            capture_output=True,
            text=True,
            errors="replace",
            timeout=timeout,
            env=env,
        )
    except FileNotFoundError:
        return MISSING, "", "no command named %s" % args[0]
    except subprocess.TimeoutExpired as late:
        out = late.stdout or ""
        if isinstance(out, bytes):
            out = out.decode("utf-8", "replace")
        return TOO_LONG, out, "no answer in %d seconds" % timeout
    except OSError as error:
        return MISSING, "", error.strerror or str(error)
    return done.returncode, done.stdout, done.stderr
