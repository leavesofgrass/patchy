"""The settings file, and which devices are a radio's.

The file is plain text, one setting a line: a word, a space, the value.
Lines that start with # are notes. It is looked for in this order:

    the file named by PATCHY_CONF
    patchy/patchy.conf in XDG_CONFIG_HOME, or in ~/.config
    patchy.conf beside the patchy command itself

A line "radio TEXT" marks every sound device whose name holds TEXT as a
radio's. Two are built in: the word radio, and USB Audio CODEC, the name
many radios' sound cards carry.
"""

import os
import pathlib
import re

BUILT_IN = ("radio", "usb audio codec")
KEYS = (
    "radio",
    "name",
    "sound-server",
    "listen-port",
    "listen-output",
    "listen-address",
    "listen-sender",
    "send-source",
    "send-server",
    "remote-command",
)


def user_path():
    base = os.environ.get("XDG_CONFIG_HOME") or os.path.join(os.path.expanduser("~"), ".config")
    return pathlib.Path(base) / "patchy" / "patchy.conf"


def beside_path():
    home = os.environ.get("PATCHY_HOME")
    return pathlib.Path(home) / "patchy.conf" if home else None


def find():
    """The settings file in use, or None when there is none."""
    named = os.environ.get("PATCHY_CONF")
    if named:
        return pathlib.Path(named)
    for path in (user_path(), beside_path()):
        if path is not None and path.is_file():
            return path
    return None


def read():
    """The settings: (path or None, list of (word, value), faults)."""
    path = find()
    pairs = []
    faults = []
    if path is None or not path.is_file():
        return path, pairs, faults
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError as error:
        return path, pairs, ["%s could not be read: %s" % (path, error.strerror)]
    for number, line in enumerate(text.splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        word, _, value = line.partition(" ")
        value = value.strip()
        if word not in KEYS or not value:
            faults.append("line %d is not a setting" % number)
            continue
        pairs.append((word, value))
    return path, pairs, faults


def plain(text):
    """Text as it is compared: small letters, single spaces."""
    return re.sub(r"[\s_-]+", " ", str(text).lower()).strip()


def radio_texts():
    """Every text that marks a radio's device: built in, then the file's."""
    _, pairs, _ = read()
    texts = list(BUILT_IN)
    for word, value in pairs:
        if word == "radio" and plain(value) and plain(value) not in texts:
            texts.append(plain(value))
    return texts


def short(text):
    """The short name the settings give this name, or the name itself.

    A line reads: name LONG NAME = SHORT NAME. The long name is the whole
    name as patchy prints it without the line. Only what is printed
    changes: a radio is still marked by the device's own names.
    """
    _, pairs, _ = read()
    have = plain(text)
    for word, value in pairs:
        if word != "name":
            continue
        long_name, mark, short_name = value.rpartition(" = ")
        if mark and short_name.strip() and plain(long_name) == have:
            return short_name.strip()
    return text


def is_radio(*names):
    """True when one of the names holds one of the radio texts."""
    texts = radio_texts()
    for name in names:
        if not name:
            continue
        have = plain(name)
        if any(text in have for text in texts):
            return True
    return False


def add_radio(text):
    """Add a radio line to the settings file. Returns (path, error)."""
    path = find() or user_path()
    line = "radio %s\n" % text
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        old = path.read_text(encoding="utf-8") if path.is_file() else ""
        if old and not old.endswith("\n"):
            old += "\n"
        with open(path, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(old + line)
    except OSError as error:
        return path, error.strerror or str(error)
    return path, None
