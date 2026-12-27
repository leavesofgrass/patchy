"""The words of patchy: one word does one thing.

    patchy            the menu, on a terminal
    patchy WORD ...   one word
    patchy help       the words

Exit status: 0 done, or already so. 1 tried and failed, or left as it
was. 2 the words were not understood.
"""

import os
import subprocess

from . import VERSION, blue, settings, sound, tools
from .term import FAIL, OK, USAGE, confirm, on_terminal, say

# word, what follows it, what it does, group. Each help line fits 40 cells
# where it can.
TABLE = (
    ("status", "", "everything, in short", "Read"),
    ("outputs", "", "where sound can go", "Read"),
    ("inputs", "[all]", "microphones and line in", "Read"),
    ("programs", "", "what plays where", "Read"),
    ("levels", "", "every level", "Read"),
    ("cards", "", "sound cards", "Read"),
    ("profiles", "CARD", "a card's profiles", "Read"),
    ("jacks", "", "sources and destinations", "Read"),
    ("links", "", "what is patched to what", "Read"),
    ("bluetooth", "", "the controller's state", "Read"),
    ("devices", "", "paired Bluetooth devices", "Read"),
    ("nearby", "", "found, not yet paired", "Read"),
    ("device", "WHICH", "one device's facts", "Read"),
    ("radios", "", "what is marked a radio's", "Read"),
    ("output", "WHICH", "set the default output", "Change sound"),
    ("input", "WHICH", "set the default input", "Change sound"),
    ("level", "WHICH PERCENT", "an output's level", "Change sound"),
    ("inlevel", "WHICH PERCENT", "an input's level", "Change sound"),
    ("mute", "WHICH", "silence an output", "Change sound"),
    ("unmute", "WHICH", "restore an output", "Change sound"),
    ("inmute", "WHICH", "silence an input", "Change sound"),
    ("inunmute", "WHICH", "restore an input", "Change sound"),
    ("move", "PROGRAM OUTPUT", "move a program", "Change sound"),
    ("profile", "CARD PROFILE", "pick a profile", "Change sound"),
    ("link", "FROM to TO", "patch one to another", "Change sound"),
    ("unlink", "FROM from TO", "take a patch out", "Change sound"),
    ("scan", "[SECONDS]", "look for new devices", "Change Bluetooth"),
    ("pair", "WHICH", "pair, trust, connect", "Change Bluetooth"),
    ("trust", "WHICH", "let it connect itself", "Change Bluetooth"),
    ("connect", "WHICH", "connect a paired one", "Change Bluetooth"),
    ("disconnect", "WHICH", "drop a connection", "Change Bluetooth"),
    ("forget", "WHICH", "end a pairing", "Change Bluetooth"),
    ("visible", "[SECONDS]", "wait to be found", "Change Bluetooth"),
    ("listen", "...", "play an arriving stream", "Streams"),
    ("send", "...", "send sound to a device", "Streams"),
    ("protect", "TEXT", "mark a radio's devices", "Other"),
    ("menu", "", "the numbered menu", "Other"),
    ("screen", "", "the full screen view", "Other"),
    ("help", "[WORD]", "these words", "Other"),
    ("version", "", "the version", "Other"),
)


def help_word(args):
    if args:
        rows = [row for row in TABLE if row[0] == args[0]]
        if not rows:
            say("Fail: %s is not a patchy word." % args[0], "The words: patchy help")
            return USAGE
        word, follows, does, group = rows[0]
        say("%s: %s" % (word, does))
        say("Usage: patchy %s" % (word + (" " + follows if follows else "")))
        say("Group: %s" % group)
        if group.startswith("Change"):
            say("It asks before it changes anything.", "Add --yes to skip the question.", "A radio's device always asks.")
        if word in ("listen", "send"):
            say("Its own words: patchy %s help" % word)
        say("More: docs/guide.md")
        return OK
    say("patchy %s" % VERSION, "A patch bay for sound and Bluetooth.", "Usage: patchy WORD, or patchy alone.")
    group_now = None
    for word, follows, does, group in TABLE:
        if group != group_now:
            say("", group)
            group_now = group
        say("%s: %s" % ((word + " " + follows).strip(), does))
    say("", "WHICH is a number from a list,", "or part of a name.", "One word's help: patchy help WORD")
    return OK


def version(args):
    say("patchy %s" % VERSION)
    return OK


def marked():
    """Every sound device marked as a radio's, as lines."""
    lines = []
    try:
        for title, devs in (("Output", sound.sinks()), ("Input", sound.sources()), ("Card", sound.card_list())):
            for dev in devs:
                if sound.radio(dev):
                    lines.append("%s: %s" % (title, sound.full(dev)))
    except sound.NoServer:
        for name in sound.alsa_cards() or []:
            if settings.is_radio(name):
                lines.append("Card: %s" % name)
    return lines


def radios(args):
    path, _, faults = settings.read()
    texts = settings.radio_texts()
    say("Radio texts: %d" % len(texts))
    for number, text in enumerate(texts, 1):
        where = "built in" if text in settings.BUILT_IN else "from the settings"
        say("%d %s, %s" % (number, text, where))
    lines = marked()
    if lines:
        say("Devices marked as a radio's: %d" % len(lines))
        for number, line in enumerate(lines, 1):
            say("%d %s" % (number, line))
    else:
        say("Devices marked as a radio's: none.")
    say("A marked device asks for the word yes.")
    if path is not None and path.is_file():
        say("Settings file:", str(path))
    else:
        say("Settings file: none yet.", "To mark more: patchy protect TEXT")
    for fault in faults:
        say("Settings fault: %s." % fault)
    return OK


def protect(args, yes=False):
    if len(args) < 1:
        say("Fail: say a text from the device's name.", "Like this: patchy protect TM-D750")
        return USAGE
    text = " ".join(args)
    if settings.plain(text) in settings.radio_texts():
        say("Already marked: %s" % text)
        return OK
    if len(settings.plain(text)) < 3:
        say("Fail: the text needs 3 letters or more.")
        return USAGE
    say("Every sound device whose name holds", "%s will be marked as a radio's." % text)
    if not confirm("Add it to the settings?", yes):
        return FAIL
    path, error = settings.add_radio(text)
    if error:
        say("Fail: %s was not written: %s" % (path, error))
        return FAIL
    say("Marked: %s" % text, "Settings file:", str(path))
    lines = marked()
    say("Devices marked as a radio's now: %d" % len(lines))
    return OK


def status(args):
    say("patchy %s" % VERSION)
    try:
        default_sink, default_source, server = sound.defaults()
        outs = sound.sinks()
        ins = sound.sources()
        say("Sound: %s" % sound.server_words(server))
        for title, devs, default in (("Output", outs, default_sink), ("Input", ins, default_source)):
            hits = [d for d in devs if d.get("name") == default]
            if not hits:
                say("%s: no default set." % title)
                continue
            line = "%s: %s" % (title, sound.label_of(hits[0], devs))
            have = sound.level(hits[0])
            if have is not None:
                line += ", %d percent" % have
            if hits[0].get("mute"):
                line += ", muted"
            if sound.radio(hits[0]):
                line += ", a radio's"
            say(line)
        say("Outputs: %d. Inputs: %d. Playing: %d." % (len(outs), len(ins), len(sound.playing())))
    except sound.NoServer as none:
        sound.say_no_server(str(none))
    facts, why = blue.controller()
    if facts is None:
        say("Bluetooth: none. %s." % (why[0].upper() + why[1:]))
    elif facts.get("Powered") != "yes":
        say("Bluetooth: switched off.")
    else:
        devs = blue.paired()
        say("Bluetooth: on. Paired %d, connected %d." % (len(devs), len([d for d in devs if blue.yes(d, "Connected")])))
    say("Radio devices marked: %d" % len(marked()))
    path = settings.find()
    if path is not None and path.is_file():
        say("Settings file:", str(path))
    else:
        say("Settings: none yet.")
    server = tools.sound_server()
    if server:
        say("Sound server used:", server)
    if tools.in_container():
        say("This is inside a container.")
    return OK


def stream(word, args):
    """The stream words live in sh scripts; run one, on this terminal."""
    home = os.environ.get("PATCHY_HOME")
    if not home:
        say("Fail: start patchy by its own command.")
        return FAIL
    script = os.path.join(home, "bin", "patchy-%s" % word)
    try:
        return subprocess.call(["sh", script, *args])
    except OSError as error:
        say("Fail: %s did not start: %s" % (script, error.strerror))
        return FAIL


def links_word(args):
    from . import patch

    return patch.links(args)


def jacks_word(args):
    from . import patch

    return patch.jacks(args)


def link_word(args, yes=False):
    from . import patch

    return patch.link(args, yes)


def unlink_word(args, yes=False):
    from . import patch

    return patch.unlink(args, yes)


READ = {
    "status": status,
    "outputs": sound.outputs,
    "inputs": sound.inputs,
    "programs": sound.programs,
    "levels": sound.levels,
    "cards": sound.cards,
    "profiles": sound.profiles,
    "links": links_word,
    "jacks": jacks_word,
    "bluetooth": blue.bluetooth,
    "devices": blue.devices,
    "nearby": blue.nearby,
    "device": blue.device,
    "radios": radios,
    "help": help_word,
    "version": version,
    "allow": sound.allow,
}
CHANGE = {
    "output": sound.output,
    "input": sound.input_,
    "level": sound.level_word,
    "inlevel": sound.inlevel,
    "mute": sound.mute,
    "unmute": sound.unmute,
    "inmute": sound.inmute,
    "inunmute": sound.inunmute,
    "move": sound.move,
    "profile": sound.profile,
    "link": link_word,
    "unlink": unlink_word,
    "scan": blue.scan,
    "pair": blue.pair,
    "trust": blue.trust,
    "connect": blue.connect,
    "disconnect": blue.disconnect,
    "forget": blue.forget,
    "visible": blue.visible,
    "protect": protect,
}
# Words another spelling reaches.
ALSO = {"destinations": "outputs", "sources": "inputs", "bt": "bluetooth", "drop": "disconnect", "-h": "help", "--help": "help", "--version": "version"}


def run(word, args):
    """Run one word. Returns its exit status."""
    yes = False
    rest = []
    literal = False
    for arg in args:
        if literal:
            rest.append(arg)
        elif arg == "--":
            literal = True
        elif arg in ("--yes", "-y"):
            yes = True
        elif arg in ("-h", "--help"):
            return help_word([ALSO.get(word, word)])
        else:
            rest.append(arg)
    word = ALSO.get(word, word)
    if word in ("listen", "send"):
        return stream(word, rest)
    if word in READ:
        return READ[word](rest)
    if word in CHANGE:
        return CHANGE[word](rest, yes)
    say("Fail: %s is not a patchy word." % word, "The words: patchy help")
    return USAGE


def main(args):
    if args == ["screen"]:
        from . import screen

        code = screen.main()
        if code is not None:
            return code
        if not on_terminal():
            return FAIL
        args = ["menu"]
    if not args or args == ["menu"]:
        if not on_terminal():
            if args:
                say("Fail: the menu needs a terminal.", "The words: patchy help")
                return USAGE
            help_word([])
            return USAGE
        from . import menu

        return menu.main()
    return run(args[0], args[1:])
