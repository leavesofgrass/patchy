"""The way in for the patchy command. The sh file named patchy runs this."""

import pathlib
import sys

if sys.version_info < (3, 11):
    print("Fail: patchy needs Python 3.11 or later.")
    print("This one is Python %d.%d." % sys.version_info[:2])
    sys.exit(1)

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from patchy import words  # noqa: E402

if __name__ == "__main__":
    try:
        sys.exit(words.main(sys.argv[1:]))
    except KeyboardInterrupt:
        print()
        print("Stopped.")
        sys.exit(130)
    except BrokenPipeError:
        sys.exit(1)
