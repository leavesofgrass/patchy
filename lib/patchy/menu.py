"""The line menu: numbered lines over the plain words.

The menu does nothing a word cannot do. Each choice runs a word, and a
word typed at the prompt runs too. Lines start in the first column, hold
40 characters or fewer where they can, and say their meaning in words.
The menu is printed once; m prints it again.
"""

import shlex

from . import VERSION, blue, patch, settings, sound, words
from .term import Leave, read_line, say

MAIN = (
    ("Sound", (
        ("outputs", "where sound can go"),
        ("inputs", "microphones and line in"),
        ("programs", "what plays where"),
        ("levels", "every level"),
        ("cards", "sound cards and profiles"),
    )),
    ("Patch bay", (
        ("jacks", "sources and destinations"),
        ("links", "what is patched to what"),
    )),
    ("Bluetooth", (
        ("devices", "paired devices"),
        ("scan", "find and pair a new one"),
        ("visible", "wait to be found"),
    )),
    ("More", (
        ("streams", "sound over the network"),
        ("radios", "what is marked a radio's"),
        ("status", "everything, in short"),
    )),
)


def choices():
    return [word for _, rows in MAIN for word, _ in rows]


def head():
    say("", "patchy main menu")
    try:
        default_sink, _, _ = sound.defaults()
        outs = sound.sinks()
        hits = [d for d in outs if d.get("name") == default_sink]
        if hits:
            line = "Output: %s" % sound.label_of(hits[0], outs)
            have = sound.level(hits[0])
            if have is not None:
                line += ", %d percent" % have
            say(line)
        else:
            say("Output: no default set.")
    except sound.NoServer:
        say("Sound server: none.")
    number = 0
    for title, rows in MAIN:
        say("", title)
        for word, does in rows:
            number += 1
            say("%d %s: %s" % (number, word, does))
    say("", "m menu, h help, q quit")


def number_or_back(prompt, count):
    """A number from 1 to count, or None for back."""
    while True:
        answer = read_line(prompt)
        if answer in ("", "0", "b", "back"):
            return None
        if answer.isdigit() and 1 <= int(answer) <= count:
            return int(answer)
        say("No such choice: %s. Enter goes back." % answer)


def typed(prompt):
    answer = read_line(prompt)
    return answer or None


def device_menu(kind):
    """outputs or inputs: list them, pick one, act on it."""
    lister = sound.sinks if kind == "output" else sound.sources
    prefix = "" if kind == "output" else "in"
    while True:
        words.run("%ss" % kind, [])
        try:
            devs = lister()
        except sound.NoServer:
            return
        if not devs:
            return
        say("", "A number changes that %s." % kind, "Enter goes back.")
        pick = number_or_back("%ss> " % kind, len(devs))
        if pick is None:
            return
        dev = devs[pick - 1]
        say("", sound.label_of(dev, devs))
        say("1 default: make it the default", "2 level: set its level")
        say("3 unmute: restore it" if dev.get("mute") else "3 mute: silence it")
        say("Enter goes back.")
        act = number_or_back("%s> " % kind, 3)
        # The device is named by its own name, so a list that changed
        # meanwhile cannot make the number mean another device.
        name = str(dev.get("name"))
        if act == 1:
            words.run(kind, [name])
        elif act == 2:
            percent = typed("Level, 0 to 100: ")
            if percent:
                words.run("%slevel" % prefix, [name, percent])
        elif act == 3:
            words.run("%s%s" % (prefix, "unmute" if dev.get("mute") else "mute"), [name])


def programs_menu():
    words.run("programs", [])
    try:
        plays = sound.playing()
        outs = sound.sinks()
    except sound.NoServer:
        return
    if not plays or not outs:
        return
    say("", "A number moves that playing program.", "Enter goes back.")
    pick = number_or_back("programs> ", len(plays))
    if pick is None:
        return
    say("", "Move it to:")
    for number, name in enumerate(sound.labels(outs), 1):
        mark = ", a radio's" if sound.radio(outs[number - 1]) else ""
        say("%d %s%s" % (number, name, mark))
    say("Enter goes back.")
    to = number_or_back("move to> ", len(outs))
    if to is not None:
        words.run("move", [str(pick), str(outs[to - 1].get("name"))])


def cards_menu():
    words.run("cards", [])
    try:
        found = sound.card_list()
    except sound.NoServer:
        return
    if not found:
        return
    say("", "A number lists that card's profiles.", "Enter goes back.")
    pick = number_or_back("cards> ", len(found))
    if pick is None:
        return
    card = found[pick - 1]
    words.run("profiles", [str(card.get("name"))])
    rows = sound.profile_list(card)
    if not rows:
        return
    say("", "A number picks that profile.", "Enter goes back.")
    to = number_or_back("profile> ", len(rows))
    if to is not None:
        words.run("profile", [str(card.get("name")), rows[to - 1][0]])


def links_menu():
    words.run("links", [])
    say("", "1 link: patch source to destination", "2 unlink: take a patch out", "Enter goes back.")
    act = number_or_back("links> ", 2)
    if act is None:
        return
    words.run("jacks", [])
    source = typed("Source number: ")
    if not source:
        return
    destination = typed("Destination number: ")
    if not destination:
        return
    if act == 1:
        words.run("link", [source, "to", destination])
    else:
        words.run("unlink", [source, "from", destination])


def bluetooth_devices_menu():
    while True:
        words.run("devices", [])
        devs = blue.paired() if blue.controller()[0] is not None else []
        if not devs:
            return
        say("", "A number picks that device.", "Enter goes back.")
        pick = number_or_back("devices> ", len(devs))
        if pick is None:
            return
        dev = devs[pick - 1]
        address = dev["Address"]
        say("", blue.name_of(dev))
        say("1 connect", "2 disconnect", "3 trust: let it connect itself", "4 facts: all that is known", "5 forget: end the pairing", "Enter goes back.")
        act = number_or_back("device> ", 5)
        if act is not None:
            words.run(("connect", "disconnect", "trust", "device", "forget")[act - 1], [address])


def scan_menu():
    if words.run("scan", []) != 0:
        return
    devs = blue.unpaired()
    if not devs:
        return
    say("", "A number pairs that device.", "Enter goes back.")
    pick = number_or_back("pair> ", len(devs))
    if pick is not None:
        words.run("pair", [devs[pick - 1]["Address"]])


def streams_menu():
    say(
        "",
        "Streams",
        "1 status: is a stream playing here",
        "2 play: play an arriving stream",
        "3 quiet: stop playing",
        "4 list: devices to send to",
        "5 send: send sound to a device",
        "6 stop: stop sending to a device",
        "Enter goes back.",
    )
    act = number_or_back("streams> ", 6)
    if act == 1:
        words.run("listen", ["status"])
    elif act == 2:
        minutes = typed("Minutes, Enter for 60: ")
        words.run("listen", ["play"] + ([minutes] if minutes else []))
    elif act == 3:
        words.run("listen", ["quiet"])
    elif act == 4:
        words.run("send", ["list"])
    elif act == 5:
        name = typed("Device name: ")
        if name:
            words.run("send", [name])
    elif act == 6:
        name = typed("Device name: ")
        if name:
            words.run("send", ["stop", name])


SUBMENUS = {
    "outputs": lambda: device_menu("output"),
    "inputs": lambda: device_menu("input"),
    "programs": programs_menu,
    "cards": cards_menu,
    "links": links_menu,
    "devices": bluetooth_devices_menu,
    "scan": scan_menu,
    "streams": streams_menu,
}


def greet():
    say(
        "patchy %s" % VERSION,
        "A patch bay for sound and Bluetooth.",
        "It reads freely, and asks before",
        "it changes anything.",
        "Type a number or a word, then Enter.",
    )
    path = settings.find()
    if path is None or not path.is_file():
        say(
            "",
            "First run: no settings file yet.",
            "A radio's sound card is marked by",
            "its name. To check: type radios",
            "To mark one: protect TEXT",
        )


def main():
    greet()
    head()
    names = choices()
    while True:
        try:
            line = read_line("patchy> ")
        except Leave:
            return 0
        if not line:
            continue
        try:
            parts = shlex.split(line)
        except ValueError:
            say("That line has an open quote.")
            continue
        first = parts[0]
        if first in ("q", "quit", "exit", "0"):
            say("73, patchy out.")
            return 0
        if first in ("m", "menu"):
            head()
            continue
        if first in ("h", "?"):
            parts = ["help"] + parts[1:]
            first = "help"
        if first.isdigit():
            if not 1 <= int(first) <= len(names):
                say("No such choice: %s. Type m for menu." % first)
                continue
            first = names[int(first) - 1]
            parts = [first]
        try:
            if len(parts) == 1 and first in SUBMENUS:
                SUBMENUS[first]()
            else:
                words.run(first, parts[1:])
        except Leave:
            return 0
        except KeyboardInterrupt:
            say("", "Stopped that. Still in the menu.")
        except patch.NoGraph as none:
            say("Links: not read.", "Why: %s." % none)
