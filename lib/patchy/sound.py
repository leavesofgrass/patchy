"""Sound: outputs, inputs, programs, levels, cards and their profiles.

Everything is read through pactl, in its JSON form, which PipeWire's
pulse service and PulseAudio both answer. Where no sound server answers,
the reading words list the ALSA cards, read only, and say so.

Lists are in the order of the alphabet, by the name a person reads, so a
number means the same device until one is plugged in or taken away.
"""

import json
import os
import re

from . import settings, tools
from .term import FAIL, OK, USAGE, confirm, confirm_word, say


MONITOR = "Monitor of "


class NoServer(Exception):
    """No sound server answered. The text says why, in words."""


# ---------------------------------------------------------------------
# Reading


def ask(*words):
    """One pactl list, as Python data."""
    code, out, _ = tools.run(["pactl", "-f", "json", *words])
    if code == tools.MISSING:
        raise NoServer("there is no pactl command here")
    if code != 0:
        plain_code, _, _ = tools.run(["pactl", "info"])
        if plain_code == 0:
            raise NoServer("this pactl is too old; patchy needs pactl 16")
        raise NoServer("no sound server answered")
    try:
        return json.loads(out)
    except ValueError:
        raise NoServer("pactl gave a list patchy cannot read") from None


def props(dev):
    found = dev.get("properties")
    return found if isinstance(found, dict) else {}


def full(dev):
    """The name a person reads."""
    return str(dev.get("description") or props(dev).get("device.description") or dev.get("name") or "no name")


def is_monitor(source):
    return props(source).get("device.class") == "monitor" or str(source.get("name", "")).endswith(".monitor")


def level(dev):
    """The level in percent, the mean of its channels, or None."""
    volume = dev.get("volume")
    if not isinstance(volume, dict):
        return None
    numbers = []
    for channel in volume.values():
        if isinstance(channel, dict):
            digits = re.sub(r"[^0-9]", "", str(channel.get("value_percent", "")))
            if digits:
                numbers.append(int(digits))
    if not numbers:
        return None
    return round(sum(numbers) / len(numbers))


def radio(dev):
    """True when this device is marked as a radio's."""
    more = props(dev)
    return settings.is_radio(
        dev.get("name"),
        dev.get("description"),
        more.get("device.description"),
        more.get("alsa.card_name"),
        more.get("device.nick"),
    )


def ordered(devs):
    return sorted(devs, key=lambda d: (full(d).casefold(), str(d.get("name", ""))))


def labels(devs):
    """A short name for each device, in the same order.

    Where two or more devices of one card start with the card's name, the
    card's name is left off, so that what differs comes first.
    """
    def parts(dev):
        name = full(dev)
        lead = MONITOR if name.startswith(MONITOR) else ""
        return lead, name[len(lead) :], props(dev).get("device.description")

    counts = {}
    for dev in devs:
        lead, rest, card = parts(dev)
        if card and rest.startswith(card + " "):
            counts[(lead, card)] = counts.get((lead, card), 0) + 1
    out = []
    for dev in devs:
        lead, rest, card = parts(dev)
        if card and counts.get((lead, card), 0) >= 2 and rest.startswith(card + " "):
            rest = rest[len(card) + 1 :]
        out.append(lead + settings.short(rest))
    return out


def sinks():
    return ordered(ask("list", "sinks"))


def sources(with_monitors=False):
    found = ask("list", "sources")
    if not with_monitors:
        found = [s for s in found if not is_monitor(s)]
    return ordered(found)


def defaults():
    info = ask("info")
    return info.get("default_sink_name"), info.get("default_source_name"), str(info.get("server_name", ""))


def server_words(server_name):
    """PulseAudio (on PipeWire 1.2.3) reads better as PipeWire 1.2.3."""
    found = re.search(r"PipeWire [0-9][0-9.]*", server_name)
    return found.group() if found else (server_name or "unknown")


def facts(dev, is_default):
    parts = []
    if radio(dev):
        parts.append("A radio's.")
    if is_default:
        parts.append("The default.")
    have = level(dev)
    if have is not None:
        parts.append("Level %d percent." % have)
    if dev.get("mute"):
        parts.append("Muted.")
    return " ".join(parts) or "No facts read."


def pick(which, devs, what):
    """The one device that a number, a name or part of a name means."""
    names = labels(devs)
    if which.isdigit():
        number = int(which)
        if 1 <= number <= len(devs):
            return devs[number - 1]
        say("Fail: no %s has the number %s." % (what, which))
        return None
    want = which.casefold()
    for test in (
        lambda d, n: d.get("name") == which,
        lambda d, n: n.casefold() == want or full(d).casefold() == want,
        lambda d, n: want in n.casefold() or want in full(d).casefold() or want in str(d.get("name", "")).casefold(),
    ):
        hits = [d for d, n in zip(devs, names) if test(d, n)]
        if len(hits) == 1:
            return hits[0]
        if len(hits) > 1:
            say("Fail: %d %ss match %s." % (len(hits), what, which), "Say more of the name, or its number.")
            return None
    say("Fail: no %s matches %s." % (what, which))
    return None


def label_of(dev, devs):
    return labels(devs)[devs.index(dev)]


# ---------------------------------------------------------------------
# ALSA, where there is no sound server


def alsa_cards():
    """The card names in /proc/asound/cards. Read only."""
    path = os.path.join(os.environ.get("PATCHY_ASOUND", "/proc/asound"), "cards")
    try:
        with open(path, encoding="utf-8", errors="replace") as handle:
            text = handle.read()
    except OSError:
        return None
    names = []
    for line in text.splitlines():
        found = re.match(r"^\s*[0-9]+\s+\[.*?\]:\s+\S+\s+-\s+(.+)$", line)
        if found:
            names.append(found.group(1).strip())
    return sorted(names, key=str.casefold)


def say_no_server(reason):
    say("Sound server: none.", "Why: %s." % reason)
    cards = alsa_cards()
    if cards is None:
        say("ALSA cards: could not be read.")
    elif not cards:
        say("ALSA cards: none.")
    else:
        say("ALSA cards, read only: %d" % len(cards))
        for number, name in enumerate(cards, 1):
            mark = " A radio's." if settings.is_radio(name) else ""
            say("%d %s.%s" % (number, name, mark))
        say("Without a sound server, patchy reads", "these cards and changes nothing.")


def reading(word):
    """A reading word: with no sound server it lists the ALSA cards."""

    def run(args):
        try:
            return word(args)
        except NoServer as none:
            say_no_server(str(none))
            return OK

    return run


def changing(word):
    """A changing word: with no sound server it fails, in words."""

    def run(args, yes=False):
        try:
            return word(args, yes)
        except NoServer as none:
            say("Fail: nothing changed.", "Why: %s." % none)
            return FAIL

    return run


# ---------------------------------------------------------------------
# Reading words


def list_devices(devs, default_name, title):
    if not devs:
        say("%s: none." % title)
        return
    say("%s: %d" % (title, len(devs)))
    for number, (dev, name) in enumerate(zip(devs, labels(devs)), 1):
        say("%d %s" % (number, name))
        say(facts(dev, dev.get("name") == default_name))


@reading
def outputs(args):
    default_sink, _, _ = defaults()
    list_devices(sinks(), default_sink, "Outputs")
    return OK


@reading
def inputs(args):
    _, default_source, _ = defaults()
    everything = args[:1] == ["all"]
    found = sources(with_monitors=everything)
    list_devices(found, default_source, "Inputs")
    if not everything:
        hidden = len(sources(with_monitors=True)) - len(found)
        if hidden:
            say("Monitors of outputs, not listed: %d" % hidden, "To list them too: patchy inputs all")
    return OK


def program_name(stream):
    more = props(stream)
    app = more.get("application.name") or more.get("node.name") or "A program"
    media = more.get("media.name")
    if media and media != app:
        return "%s, %s" % (app, media)
    return str(app)


def playing():
    found = ask("list", "sink-inputs")
    return sorted(found, key=lambda s: (program_name(s).casefold(), s.get("index", 0)))


def recording():
    found = ask("list", "source-outputs")
    return sorted(found, key=lambda s: (program_name(s).casefold(), s.get("index", 0)))


def where(stream, key, devs):
    """The device a stream is on, or None."""
    for dev in devs:
        if dev.get("index") == stream.get(key):
            return dev
    return None


@reading
def programs(args):
    outs = sinks()
    ins = sources(with_monitors=True)
    plays = playing()
    records = recording()
    if not plays:
        say("Programs playing: none.")
    else:
        say("Programs playing: %d" % len(plays))
        for number, stream in enumerate(plays, 1):
            say("%d %s" % (number, program_name(stream)))
            dev = where(stream, "sink", outs)
            if dev is None:
                say("Plays on: an output not listed.")
            else:
                say("Plays on: %s" % full(dev))
                if radio(dev):
                    say("That output is a radio's.")
    if not records:
        say("Programs recording: none.")
    else:
        say("Programs recording: %d" % len(records))
        for number, stream in enumerate(records, 1):
            say("%d %s" % (number, program_name(stream)))
            dev = where(stream, "source", ins)
            if dev is None:
                say("Records from: an input not listed.")
            else:
                say("Records from: %s" % full(dev))
                if radio(dev):
                    say("That input is a radio's.")
    return OK


def level_lines(devs, title):
    if not devs:
        say("%s: none." % title)
        return
    say("%s:" % title)
    for number, (dev, name) in enumerate(zip(devs, labels(devs)), 1):
        # The level comes before the name, so a long name cannot push it
        # past the fortieth cell.
        have = level(dev)
        words = "level not read" if have is None else "at %d percent" % have
        if dev.get("mute"):
            words += ", muted"
        say("%d %s: %s" % (number, words, name))


@reading
def levels(args):
    level_lines(sinks(), "Output levels")
    level_lines(sources(), "Input levels")
    return OK


def card_list():
    return ordered(ask("list", "cards"))


def profile_list(card):
    """The card's profiles as (name, description, available), by description."""
    found = card.get("profiles")
    rows = []
    if isinstance(found, dict):
        for name, value in found.items():
            value = value if isinstance(value, dict) else {}
            rows.append((name, str(value.get("description") or name), value.get("available", True) is not False))
    elif isinstance(found, list):
        for value in found:
            if isinstance(value, dict) and value.get("name"):
                rows.append((value["name"], str(value.get("description") or value["name"]), value.get("available", True) is not False))
    rows = [(name, settings.short(description), available) for name, description, available in rows]
    return sorted(rows, key=lambda row: (row[1].casefold(), row[0]))


def profile_words(card):
    active = card.get("active_profile")
    for name, description, _ in profile_list(card):
        if name == active:
            return description
    return str(active or "none")


@reading
def cards(args):
    found = card_list()
    if not found:
        say("Cards: none.")
        return OK
    say("Cards: %d" % len(found))
    for number, card in enumerate(found, 1):
        say("%d %s" % (number, full(card)))
        if radio(card):
            say("A radio's.")
        say("Profile: %s" % profile_words(card))
    return OK


@reading
def profiles(args):
    if len(args) != 1:
        say("Fail: say which card.", "See the cards with: patchy cards")
        return USAGE
    found = card_list()
    card = pick(args[0], found, "card")
    if card is None:
        return FAIL
    rows = profile_list(card)
    if not rows:
        say("Profiles of %s: none." % full(card))
        return OK
    say("Profiles of %s: %d" % (full(card), len(rows)))
    for number, (name, description, available) in enumerate(rows, 1):
        # What is so of it comes before its name, which can be long.
        marks = ""
        if name == card.get("active_profile"):
            marks = "in use: "
        elif not available:
            marks = "not available: "
        say("%d %s%s" % (number, marks, description))
    return OK


# ---------------------------------------------------------------------
# Changing words

KINDS = {
    "output": ("sink", sinks, 0),
    "input": ("source", sources, 1),
}


def do(args, done_line):
    """Run one pactl change and say how it went."""
    code, _, err = tools.run(["pactl", *args])
    if code != 0:
        say("Fail: the sound server refused.")
        last = [line for line in err.splitlines() if line.strip()]
        if last:
            say("It said: %s" % last[-1].strip())
        return FAIL
    say(done_line)
    return OK


def agree(dev, name, question, yes):
    """Ask before a change to one device, by the rule for its kind."""
    if radio(dev):
        return confirm_word("A radio's device: %s" % name, question)
    return confirm(question, yes)


def set_default(kind, args, yes):
    pulse, lister, slot = KINDS[kind]
    if len(args) != 1:
        say("Fail: say which %s." % kind, "See them with: patchy %ss" % kind)
        return USAGE
    devs = lister()
    dev = pick(args[0], devs, kind)
    if dev is None:
        return FAIL
    name = label_of(dev, devs)
    if dev.get("name") == defaults()[slot]:
        say("Already the default %s: %s" % (kind, name))
        return OK
    if not agree(dev, name, "Make %s the default %s?" % (name, kind), yes):
        return FAIL
    result = do(["set-default-%s" % pulse, dev["name"]], "Default %s is now: %s" % (kind, name))
    if result == OK and defaults()[slot] != dev.get("name"):
        say("Fail: the default %s did not change." % kind)
        return FAIL
    return result


def set_level(kind, args, yes):
    pulse, lister, _ = KINDS[kind]
    word = "level" if kind == "output" else "inlevel"
    if len(args) != 2:
        say("Fail: say which %s, then a percent." % kind, "Like this: patchy %s 1 60" % word)
        return USAGE
    percent = args[1].rstrip("%")
    if not percent.isdigit() or int(percent) > 100:
        say("Fail: the level is a number, 0 to 100.")
        return USAGE
    devs = lister()
    dev = pick(args[0], devs, kind)
    if dev is None:
        return FAIL
    name = label_of(dev, devs)
    if not agree(dev, name, "Set %s to %d percent?" % (name, int(percent)), yes):
        return FAIL
    return do(
        ["set-%s-volume" % pulse, dev["name"], "%d%%" % int(percent)],
        "Level is now %d percent: %s" % (int(percent), name),
    )


def set_mute(kind, muted, args, yes):
    pulse, lister, _ = KINDS[kind]
    if len(args) != 1:
        say("Fail: say which %s." % kind, "See them with: patchy %ss" % kind)
        return USAGE
    devs = lister()
    dev = pick(args[0], devs, kind)
    if dev is None:
        return FAIL
    name = label_of(dev, devs)
    if bool(dev.get("mute")) == muted:
        say("Already %s: %s" % ("muted" if muted else "not muted", name))
        return OK
    if not agree(dev, name, "%s %s?" % ("Mute" if muted else "Unmute", name), yes):
        return FAIL
    return do(
        ["set-%s-mute" % pulse, dev["name"], "1" if muted else "0"],
        "%s: %s" % ("Muted" if muted else "Not muted now", name),
    )


@changing
def output(args, yes):
    return set_default("output", args, yes)


@changing
def input_(args, yes):
    return set_default("input", args, yes)


@changing
def level_word(args, yes):
    return set_level("output", args, yes)


@changing
def inlevel(args, yes):
    return set_level("input", args, yes)


@changing
def mute(args, yes):
    return set_mute("output", True, args, yes)


@changing
def unmute(args, yes):
    return set_mute("output", False, args, yes)


@changing
def inmute(args, yes):
    return set_mute("input", True, args, yes)


@changing
def inunmute(args, yes):
    return set_mute("input", False, args, yes)


def pick_program(which, plays):
    if which.isdigit():
        number = int(which)
        if 1 <= number <= len(plays):
            return plays[number - 1]
        say("Fail: no program has the number %s." % which)
        return None
    want = which.casefold()
    hits = [s for s in plays if want in program_name(s).casefold()]
    if len(hits) == 1:
        return hits[0]
    if hits:
        say("Fail: %d programs match %s." % (len(hits), which), "Say more of the name, or its number.")
    else:
        say("Fail: no playing program matches %s." % which)
    return None


@changing
def move(args, yes):
    if len(args) != 2:
        say("Fail: say which program, then which output.", "Like this: patchy move 1 2", "See them with: patchy programs")
        return USAGE
    plays = playing()
    if not plays:
        say("Fail: no program is playing now.")
        return FAIL
    stream = pick_program(args[0], plays)
    if stream is None:
        return FAIL
    outs = sinks()
    dev = pick(args[1], outs, "output")
    if dev is None:
        return FAIL
    name = label_of(dev, outs)
    who = program_name(stream)
    now = where(stream, "sink", outs)
    if now is dev:
        say("Already there: %s plays on %s" % (who, name))
        return OK
    question = "Move %s to %s?" % (who, name)
    if radio(dev):
        if not confirm_word("A radio's device: %s" % name, question):
            return FAIL
    elif now is not None and radio(now):
        if not confirm_word("%s plays on a radio's device now." % who, question):
            return FAIL
    elif not confirm(question, yes):
        return FAIL
    return do(["move-sink-input", str(stream.get("index")), dev["name"]], "Moved: %s now plays on %s" % (who, name))


@changing
def profile(args, yes):
    if len(args) != 2:
        say("Fail: say which card, then which profile.", "Like this: patchy profile 1 2", "See them with: patchy profiles 1")
        return USAGE
    found = card_list()
    card = pick(args[0], found, "card")
    if card is None:
        return FAIL
    rows = profile_list(card)
    which = args[1]
    chosen = None
    if which.isdigit():
        if 1 <= int(which) <= len(rows):
            chosen = rows[int(which) - 1]
    else:
        want = which.casefold()
        hits = [row for row in rows if row[0] == which] or [row for row in rows if want in row[1].casefold()]
        if len(hits) == 1:
            chosen = hits[0]
    if chosen is None:
        say("Fail: no one profile matches %s." % which, "See them with: patchy profiles %s" % args[0])
        return FAIL
    name, description, available = chosen
    if name == card.get("active_profile"):
        say("Already in use: %s" % description)
        return OK
    if not available:
        say("Note: that profile is not available now.")
    if not agree(card, full(card), "Use %s on %s?" % (description, full(card)), yes):
        return FAIL
    return do(["set-card-profile", card["name"], name], "Profile is now: %s" % description)


# ---------------------------------------------------------------------
# For the stream scripts


def allow(args):
    """Exit 0 when a stream may use this output or input.

    patchy allow output NAME, or patchy allow source NAME. A radio's
    device asks for the word yes at a terminal. The stream scripts call
    this, so the rule lives in one place.
    """
    if len(args) != 2 or args[0] not in ("output", "source"):
        say("Fail: allow takes output or source, then a name.")
        return USAGE
    kind, name = args
    try:
        if kind == "output":
            devs = sinks()
            what = "output"
        else:
            devs = sources(with_monitors=True)
            what = "input"
            if name == "@DEFAULT_MONITOR@":
                default_sink = defaults()[0]
                name = "%s.monitor" % default_sink
        hits = [d for d in devs if d.get("name") == name]
    except NoServer as none:
        say("Fail: %s." % none)
        return FAIL
    if not hits:
        say("Fail: no %s is named %s." % (what, name), "See them with: patchy %ss" % what)
        return FAIL
    dev = hits[0]
    if radio(dev):
        if not confirm_word("A radio's device: %s" % full(dev), "Use it for this stream?"):
            return FAIL
    return OK
