"""Lines out, answers in, and the rules for asking before a change.

Every line patchy prints starts with its meaning, in words. A change is
asked about first. A radio's device asks for the whole word yes, typed at
a terminal, each time; with no terminal it is refused, and no option
skips that.
"""

import os
import sys

OK = 0
FAIL = 1
USAGE = 2


class Leave(Exception):
    """The terminal went away, or the person left a question."""


def clean(line):
    """A line with nothing in it that could steer a terminal.

    Device names come from other people's hardware.
    """
    return "".join(ch if ch.isprintable() else " " for ch in str(line))


def say(*lines):
    """Print lines. A call whose first line starts Fail: goes to the
    error stream, so that a pipe carries only results."""
    out = sys.stderr if lines and str(lines[0]).startswith("Fail:") else sys.stdout
    sys.stdout.flush()
    for line in lines:
        print(clean(line), file=out)
    out.flush()


def on_terminal():
    try:
        return sys.stdin.isatty()
    except (AttributeError, ValueError):
        return False


def read_line(prompt):
    """One typed line, without its end. Raises Leave when input ends."""
    sys.stdout.write(prompt)
    sys.stdout.flush()
    # Read one byte at a time and stop at the line's end. A larger read
    # would take keys typed ahead, and the full screen view, which reads
    # the terminal itself, would never see them.
    try:
        handle = sys.stdin.fileno()
    except (AttributeError, OSError, ValueError):
        handle = None
    if handle is None:
        line = sys.stdin.readline()
        ended = line == ""
    else:
        typed = bytearray()
        ended = False
        while True:
            try:
                byte = os.read(handle, 1)
            except InterruptedError:
                continue
            except OSError:
                byte = b""
            if not byte:
                ended = not typed
                break
            if byte == b"\n":
                break
            typed += byte
        line = typed.decode("utf-8", errors="replace")
    if ended:
        print()
        raise Leave()
    return line.strip()


def confirm(question, yes=False):
    """Ask before an ordinary change. True means go on."""
    if yes:
        return True
    if not on_terminal():
        say("Fail: no terminal to confirm at.", "Add --yes to go on without asking.")
        return False
    say(question)
    try:
        answer = read_line("Type y to go on, n to leave it: ")
    except Leave:
        answer = ""
    if answer.lower() in ("y", "yes"):
        return True
    say("Left as it was.")
    return False


def confirm_word(reason, question):
    """Ask for the whole word yes, at a terminal. No option skips this."""
    say(reason)
    if not on_terminal():
        say("Fail: refused, there is no terminal.", "This needs the word yes, typed.")
        return False
    say(question)
    try:
        answer = read_line("Type the word yes to go on: ")
    except Leave:
        answer = ""
    if answer.lower() == "yes":
        return True
    say("Left as it was.")
    return False
