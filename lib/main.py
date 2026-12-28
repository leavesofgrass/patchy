"""The way in for the patchy command. The sh file named patchy runs this."""

import os
import pathlib
import sys

if sys.version_info < (3, 11):
    print("Fail: patchy needs Python 3.11 or later.")
    print("This one is Python %d.%d." % sys.version_info[:2])
    sys.exit(1)

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from patchy import words  # noqa: E402


def reader_left():
    """The reader of our lines has gone, as with a pipe into head.

    Point standard output at nothing, so that Python's last flush on the
    way out has somewhere to go and prints no complaint.
    """
    try:
        nothing = os.open(os.devnull, os.O_WRONLY)
        os.dup2(nothing, sys.stdout.fileno())
        os.close(nothing)
    except (AttributeError, OSError, ValueError):
        pass


def run(args):
    try:
        try:
            status = words.main(args)
        except SystemExit as leave:
            status = leave.code
        # Flush here, where a closed pipe can still be caught.
        sys.stdout.flush()
    except KeyboardInterrupt:
        print()
        print("Stopped.")
        status = 130
    except BrokenPipeError:
        reader_left()
        status = 1
    return status


if __name__ == "__main__":
    sys.exit(run(sys.argv[1:]))
