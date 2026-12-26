"""Fail if a file of this repository holds a carriage return.

    python3 tests/repo/check_line_endings.py

Every file here runs or is read on Linux, where a carriage return at the
end of a line breaks a script. The character is named by its number, 13,
so that this file can be typed without it.
"""

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import check_tracked  # noqa: E402

CARRIAGE_RETURN = bytes([13])


def main():
    faults = 0
    checked = 0
    for path in check_tracked.listed(check_tracked.ROOT):
        if not path.is_file():
            continue
        checked += 1
        count = path.read_bytes().count(CARRIAGE_RETURN)
        if count:
            faults += 1
            print("Fail: %s holds %d carriage returns." % (path.relative_to(check_tracked.ROOT).as_posix(), count))
    if faults:
        print("Fail: %d of %d files." % (faults, checked))
        return 1
    print("Pass: %d files, line feeds only." % checked)
    return 0


if __name__ == "__main__":
    sys.exit(main())
