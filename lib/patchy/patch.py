"""The patch bay: jacks, and the links between them.

A jack is anything in the sound server's graph with ports: a device, a
program, a monitor. A source jack gives sound; a destination jack takes
it. A link is a cable from a source to a destination. These are read and
made with pw-link, which PipeWire brings. Without pw-link the words say
so and change nothing.

A link lasts for now: it ends when either end goes away. To make one
program play somewhere else and nowhere twice, use the word move.
"""

from . import settings, sound, tools
from .term import FAIL, OK, USAGE, confirm, confirm_word, say


class NoGraph(Exception):
    """pw-link is missing or gave no answer. The text says why."""


def pw(*words):
    code, out, err = tools.run(["pw-link", *words])
    if code == tools.MISSING:
        raise NoGraph("there is no pw-link command here")
    if code == tools.TOO_LONG:
        raise NoGraph("PipeWire did not answer")
    return code, out, err


def split(port):
    """node:port, cut at the last colon."""
    node, _, name = port.rpartition(":")
    return (node or port), name


def port_list(flag):
    """The ports of one direction, grouped by jack, in pw-link's order."""
    code, out, _ = pw(flag)
    if code != 0:
        raise NoGraph("PipeWire did not answer")
    jacks = {}
    for line in out.splitlines():
        line = line.strip()
        if line:
            jacks.setdefault(split(line)[0], []).append(line)
    return jacks


def port_links():
    """Every link, as (source port, destination port)."""
    code, out, _ = pw("-l")
    if code != 0:
        raise NoGraph("PipeWire did not answer")
    pairs = []
    here = None
    for line in out.splitlines():
        text = line.strip()
        if not text:
            continue
        if text.startswith("|->"):
            pair = (here, text[3:].strip())
        elif text.startswith("|<-"):
            pair = (text[3:].strip(), here)
        else:
            here = text
            continue
        if pair[0] and pair[1] and pair not in pairs:
            pairs.append(pair)
    return pairs


def names():
    """Readable names for the jacks that are sound devices."""
    found = {}
    try:
        for devs in (sound.sinks(), sound.sources(with_monitors=False)):
            for dev, short in zip(devs, sound.labels(devs)):
                found[str(dev.get("name"))] = (dev, short)
    except sound.NoServer:
        pass
    return found


def label(jack, devices, out=False):
    """A jack's readable name. An output seen as a source is its monitor."""
    if jack not in devices:
        return jack
    dev, short = devices[jack]
    if out and dev.get("monitor_source"):
        return sound.MONITOR + short
    return short


def is_radio(jack, devices):
    if jack in devices:
        return sound.radio(devices[jack][0])
    return settings.is_radio(jack)


def ordered(jacks, devices, out=False):
    return sorted(jacks, key=lambda j: (label(j, devices, out).casefold(), j))


def no_graph(reason):
    say("Links: not read.", "Why: %s." % reason)
    return OK


# ---------------------------------------------------------------------
# Reading words


def jacks(args):
    try:
        outs = port_list("-o")
        ins = port_list("-i")
    except NoGraph as none:
        return no_graph(str(none))
    devices = names()
    for title, found in (("Sources", outs), ("Destinations", ins)):
        if not found:
            say("%s: none." % title)
            continue
        say("%s: %d" % (title, len(found)))
        out = title == "Sources"
        for number, jack in enumerate(ordered(found, devices, out), 1):
            mark = ", a radio's" if is_radio(jack, devices) else ""
            say("%d %s%s" % (number, label(jack, devices, out), mark))
    return OK


def jack_links():
    """Links between jacks: (source jack, destination jack), no repeats."""
    pairs = []
    for out_port, in_port in port_links():
        pair = (split(out_port)[0], split(in_port)[0])
        if pair not in pairs:
            pairs.append(pair)
    return pairs


def links(args):
    try:
        pairs = jack_links()
    except NoGraph as none:
        return no_graph(str(none))
    devices = names()
    if not pairs:
        say("Links: none.")
        return OK
    rows = sorted(pairs, key=lambda p: (label(p[0], devices, True).casefold(), label(p[1], devices).casefold()))
    say("Links: %d" % len(rows))
    for number, (source, destination) in enumerate(rows, 1):
        say("%d %s" % (number, label(source, devices, True)))
        mark = " A radio's." if is_radio(source, devices) or is_radio(destination, devices) else ""
        say("Goes to: %s.%s" % (label(destination, devices), mark))
    return OK


# ---------------------------------------------------------------------
# Changing words


def pick(which, found, devices, what, out=False):
    rows = ordered(found, devices, out)
    if which.isdigit():
        if 1 <= int(which) <= len(rows):
            return rows[int(which) - 1]
        say("Fail: no %s has the number %s." % (what, which))
        return None
    want = which.casefold()
    hits = [j for j in rows if j == which] or [j for j in rows if want in j.casefold() or want in label(j, devices, out).casefold()]
    if len(hits) == 1:
        return hits[0]
    if hits:
        say("Fail: %d %ss match %s." % (len(hits), what, which), "Say more of the name, or its number.")
    else:
        say("Fail: no %s matches %s." % (what, which))
    return None


def both_ends(args, joiner, word):
    """The two jacks a link or unlink names, with their ports."""
    if len(args) != 3 or args[1] != joiner:
        say("Fail: say it as: patchy %s A %s B" % (word, joiner), "See the jacks with: patchy jacks")
        return None
    outs = port_list("-o")
    ins = port_list("-i")
    devices = names()
    source = pick(args[0], outs, devices, "source", True)
    if source is None:
        return None
    destination = pick(args[2], ins, devices, "destination")
    if destination is None:
        return None
    return source, destination, outs[source], ins[destination], devices


def agree(source, destination, devices, question, yes):
    for jack in (destination, source):
        if is_radio(jack, devices):
            say("A patch into a radio can transmit.")
            return confirm_word("A radio's device: %s" % label(jack, devices), question)
    return confirm(question, yes)


def link(args, yes=False):
    try:
        ends = both_ends(args, "to", "link")
        if ends is None:
            return USAGE if len(args) != 3 or args[1] != "to" else FAIL
        source, destination, out_ports, in_ports, devices = ends
        have = port_links()
    except NoGraph as none:
        say("Fail: nothing changed.", "Why: %s." % none)
        return FAIL
    a, b = label(source, devices, True), label(destination, devices)
    if source == destination:
        say("Fail: a jack cannot be patched to itself.")
        return FAIL
    # One port feeds every port; many ports pair off in order.
    if len(out_ports) == 1:
        wanted = [(out_ports[0], port) for port in in_ports]
    elif len(in_ports) == 1:
        wanted = [(port, in_ports[0]) for port in out_ports]
    else:
        wanted = list(zip(out_ports, in_ports))
    todo = [pair for pair in wanted if pair not in have]
    if not todo:
        say("Already linked: %s to %s" % (a, b))
        return OK
    if not agree(source, destination, devices, "Link %s to %s?" % (a, b), yes):
        return FAIL
    for out_port, in_port in todo:
        code, _, err = pw(out_port, in_port)
        if code != 0:
            say("Fail: PipeWire refused the link.")
            last = [line.strip() for line in err.splitlines() if line.strip()]
            if last:
                say("It said: %s" % last[-1])
            return FAIL
    say("Linked: %s to %s" % (a, b), "For now: it ends if either goes away.")
    return OK


def unlink(args, yes=False):
    try:
        ends = both_ends(args, "from", "unlink")
        if ends is None:
            return USAGE if len(args) != 3 or args[1] != "from" else FAIL
        source, destination, _, _, devices = ends
        todo = [p for p in port_links() if split(p[0])[0] == source and split(p[1])[0] == destination]
    except NoGraph as none:
        say("Fail: nothing changed.", "Why: %s." % none)
        return FAIL
    a, b = label(source, devices, True), label(destination, devices)
    if not todo:
        say("No such link: %s to %s" % (a, b), "Nothing changed.")
        return OK
    if not agree(source, destination, devices, "Unlink %s from %s?" % (a, b), yes):
        return FAIL
    for out_port, in_port in todo:
        code, _, err = pw("-d", out_port, in_port)
        if code != 0:
            say("Fail: PipeWire refused.")
            last = [line.strip() for line in err.splitlines() if line.strip()]
            if last:
                say("It said: %s" % last[-1])
            return FAIL
    say("Unlinked: %s from %s" % (a, b))
    return OK
