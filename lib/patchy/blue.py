"""Bluetooth: the controller, the devices, and pairing.

Everything goes through bluetoothctl, one plain command at a time. Its
answers are checked by reading the device again, not by its exit code.

Two lists, each in the order of the alphabet, with no kind first:
    devices   those this machine has paired
    nearby    those that answered a scan and are not paired
"""

import re

from . import settings, tools
from .term import FAIL, OK, USAGE, confirm, confirm_word, say

ESCAPES = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]|[\x00-\x08\x0b-\x1f]")
ADDRESS = re.compile(r"^[0-9A-Fa-f]{2}(:[0-9A-Fa-f]{2}){5}$")
KINDS = {
    "input-keyboard": "Keyboard.",
    "input-mouse": "Mouse.",
    "input-tablet": "Tablet.",
    "input-gaming": "Game controller.",
    "audio-headset": "Headset.",
    "audio-headphones": "Headphones.",
    "audio-card": "Sound device.",
}


def ctl(*words, timeout=20, text_in=None):
    code, out, err = tools.run(["bluetoothctl", *words], timeout=timeout, text_in=text_in)
    return code, ESCAPES.sub("", out), ESCAPES.sub("", err)


def fields(text):
    """The Key: value lines of a bluetoothctl answer."""
    found = {}
    for line in text.splitlines():
        if not line.startswith(("\t", " ")):
            continue
        key, colon, value = line.strip().partition(": ")
        if colon and key not in found:
            found[key] = value.strip()
    return found


def controller():
    """The controller's facts, or (None, why)."""
    code, out, _ = ctl("show")
    if code == tools.MISSING:
        return None, "there is no bluetoothctl command here"
    if code == tools.TOO_LONG:
        return None, "the Bluetooth service did not answer"
    if "Controller " not in out:
        return None, "this machine shows no Bluetooth controller"
    return fields(out), None


def known():
    """Every device the service knows: a list of dicts, by name."""
    code, out, _ = ctl("devices")
    devs = []
    for line in out.splitlines():
        parts = line.split(" ", 2)
        if len(parts) >= 2 and parts[0] == "Device" and ADDRESS.match(parts[1]):
            _, info, _ = ctl("info", parts[1])
            facts = fields(info)
            facts["Address"] = parts[1].upper()
            if "Name" not in facts and "Alias" not in facts and len(parts) == 3:
                facts["Alias"] = parts[2]
            devs.append(facts)
    return sorted(devs, key=lambda d: (name_of(d).casefold(), d["Address"]))


def name_of(dev):
    alias = dev.get("Alias") or dev.get("Name") or ""
    # A device with no name is given its address with dashes.
    if not alias or alias.replace("-", ":").upper() == dev["Address"]:
        return "No name, %s" % dev["Address"]
    return alias


def yes(dev, key):
    return dev.get(key) == "yes"


def paired():
    return [d for d in known() if yes(d, "Paired")]


def unpaired():
    return [d for d in known() if not yes(d, "Paired")]


def facts_line(dev):
    line = "Connected." if yes(dev, "Connected") else "Not connected."
    if not yes(dev, "Paired"):
        line += " Not paired."
    elif yes(dev, "Trusted"):
        line += " Trusted."
    else:
        line += " Not trusted."
    if yes(dev, "Blocked"):
        line += " Blocked."
    kind = KINDS.get(dev.get("Icon", ""))
    if kind:
        line += " " + kind
    if settings.is_radio(dev.get("Name"), dev.get("Alias")):
        line += " A radio's."
    return line


def list_devices(devs, title, none_line):
    if not devs:
        say(none_line)
        return
    say("%s: %d" % (title, len(devs)))
    for number, dev in enumerate(devs, 1):
        say("%d %s" % (number, name_of(dev)))
        say(facts_line(dev))


def need_controller():
    facts, why = controller()
    if facts is None:
        say("Bluetooth: none.", "Why: %s." % why)
    return facts


# ---------------------------------------------------------------------
# Reading words


def state_line(facts):
    if facts.get("Powered") != "yes":
        return "Bluetooth: switched off."
    return "Bluetooth: on."


def bluetooth(args):
    facts = need_controller()
    if facts is None:
        return OK
    say(state_line(facts))
    say("This machine's Bluetooth name: %s" % (facts.get("Alias") or facts.get("Name") or "none"))
    say("Can be found by others: %s" % ("yes" if facts.get("Discoverable") == "yes" else "no"))
    say("Accepts pairing: %s" % ("yes" if facts.get("Pairable") == "yes" else "no"))
    say("Scanning now: %s" % ("yes" if facts.get("Discovering") == "yes" else "no"))
    devs = paired()
    say("Paired devices: %d. Connected: %d." % (len(devs), len([d for d in devs if yes(d, "Connected")])))
    return OK


def devices(args):
    if need_controller() is None:
        return OK
    list_devices(paired(), "Bluetooth devices, paired", "Bluetooth devices, paired: none.")
    return OK


def nearby(args):
    if need_controller() is None:
        return OK
    found = unpaired()
    list_devices(found, "Nearby, not paired", "Nearby, not paired: none.")
    if not found:
        say("To look for some: patchy scan")
    return OK


def pick(which, devs, what):
    if which.isdigit():
        number = int(which)
        if 1 <= number <= len(devs):
            return devs[number - 1]
        say("Fail: no %s has the number %s." % (what, which))
        return None
    if ADDRESS.match(which):
        hits = [d for d in devs if d["Address"] == which.upper()]
    else:
        want = which.casefold()
        hits = [d for d in devs if name_of(d).casefold() == want] or [d for d in devs if want in name_of(d).casefold()]
    if len(hits) == 1:
        return hits[0]
    if hits:
        say("Fail: %d devices match %s." % (len(hits), which), "Say more of the name, or its number.")
    else:
        say("Fail: no %s matches %s." % (what, which))
    return None


def device(args):
    if len(args) != 1:
        say("Fail: say which device.", "See them with: patchy devices")
        return USAGE
    if need_controller() is None:
        return FAIL
    dev = pick(args[0], paired(), "paired device")
    if dev is None:
        return FAIL
    say("Device: %s" % name_of(dev))
    say(facts_line(dev))
    say("Address: %s" % dev["Address"])
    if dev.get("Name") and dev.get("Name") != name_of(dev):
        say("Its own name: %s" % dev["Name"])
    return OK


# ---------------------------------------------------------------------
# Changing words


def need_power():
    facts = need_controller()
    if facts is None:
        return False
    if facts.get("Powered") != "yes":
        say("Fail: Bluetooth is switched off.", "To switch it on: bluetoothctl power on")
        return False
    return True


def seconds(args, default, low, high, word):
    """The number of seconds a word was given, or None after saying why."""
    if not args:
        return default
    if len(args) > 1 or not args[0].isdigit() or not low <= int(args[0]) <= high:
        say("Fail: %s takes seconds, %d to %d." % (word, low, high))
        return None
    return int(args[0])


def scan(args, agreed=False):
    length = seconds(args, 15, 5, 60, "scan")
    if length is None:
        return USAGE
    if not need_power():
        return FAIL
    say("Scanning for %d seconds. Wait." % length)
    ctl("--timeout", str(length), "scan", "on", timeout=length + 15)
    list_devices(unpaired(), "Answered, not paired", "Answered, not paired: none.")
    say("To pair one: patchy pair NUMBER")
    return OK


def refresh(address):
    for dev in known():
        if dev["Address"] == address:
            return dev
    return None


def last_line(text):
    lines = [line.strip() for line in text.splitlines() if line.strip() and not line.startswith("DBG")]
    return lines[-1] if lines else ""


def step(words, address, key, done, failed, timeout=45):
    """One bluetoothctl step, judged by reading the device again."""
    _, out, _ = ctl(*words, address, timeout=timeout)
    now = refresh(address)
    if now is not None and yes(now, key):
        say(done)
        return True
    say(failed)
    said = last_line(out)
    if said:
        say("It said: %s" % said)
    return False


def pair(args, agreed=False):
    if len(args) != 1:
        say("Fail: say which device to pair.", "See them with: patchy scan")
        return USAGE
    if not need_power():
        return FAIL
    dev = pick(args[0], unpaired(), "nearby device")
    if dev is None and ADDRESS.match(args[0]):
        say("Looking for it for 10 seconds. Wait.")
        ctl("--timeout", "10", "scan", "on", timeout=25)
        dev = pick(args[0], unpaired(), "nearby device")
    if dev is None:
        say("To look again: patchy scan")
        return FAIL
    name = name_of(dev)
    address = dev["Address"]
    if not confirm("Pair with %s?" % name, agreed):
        return FAIL
    say("Pairing with %s. Wait." % name)
    if not step(("pair",), address, "Paired", "Paired: %s" % name, "Fail: not paired: %s" % name, timeout=60):
        say("If it asks for a code, pair by hand:", "bluetoothctl, then: pair %s" % address)
        return FAIL
    step(("trust",), address, "Trusted", "Trusted: it may connect by itself.", "Note: it could not be marked trusted.")
    if step(("connect",), address, "Connected", "Connected: %s" % name, "Note: paired, but not connected now."):
        say("Its sound, if it has any: patchy outputs")
    return OK


def act(args, word, key, want, command, done, already, agreed):
    """trust, connect and disconnect: one device, one step."""
    if len(args) != 1:
        say("Fail: say which device.", "See them with: patchy devices")
        return USAGE
    if not need_power():
        return FAIL
    dev = pick(args[0], paired(), "paired device")
    if dev is None:
        return FAIL
    name = name_of(dev)
    if yes(dev, key) == want:
        say("%s: %s" % (already, name))
        return OK
    if not confirm("%s %s?" % (word, name), agreed):
        return FAIL
    say("Working. Wait.")
    _, out, _ = ctl(command, dev["Address"], timeout=45)
    now = refresh(dev["Address"])
    if now is not None and yes(now, key) == want:
        say("%s: %s" % (done, name))
        return OK
    say("Fail: %s did not change." % name)
    said = last_line(out)
    if said:
        say("It said: %s" % said)
    return FAIL


def trust(args, agreed=False):
    return act(args, "Trust", "Trusted", True, "trust", "Trusted", "Already trusted", agreed)


def connect(args, agreed=False):
    return act(args, "Connect", "Connected", True, "connect", "Connected", "Already connected", agreed)


def disconnect(args, agreed=False):
    return act(args, "Disconnect", "Connected", False, "disconnect", "Disconnected", "Already disconnected", agreed)


def forget(args, agreed=False):
    if len(args) != 1:
        say("Fail: say which device to forget.", "See them with: patchy devices")
        return USAGE
    if need_controller() is None:
        return FAIL
    dev = pick(args[0], paired(), "paired device")
    if dev is None:
        return FAIL
    name = name_of(dev)
    if not confirm_word("Forgetting ends the pairing: %s" % name, "Forget %s?" % name):
        return FAIL
    _, out, _ = ctl("remove", dev["Address"], timeout=30)
    if refresh(dev["Address"]) is None or not yes(refresh(dev["Address"]), "Paired"):
        say("Forgotten: %s" % name, "To use it again, pair it again.")
        return OK
    say("Fail: %s is still paired." % name)
    said = last_line(out)
    if said:
        say("It said: %s" % said)
    return FAIL


def visible(args, agreed=False):
    """Wait to be found: let another device find and pair this machine."""
    length = seconds(args, 180, 30, 600, "visible")
    if length is None:
        return USAGE
    if not need_power():
        return FAIL
    before_facts, _ = controller()
    before = {d["Address"] for d in paired()}
    say("For %d seconds, any device near" % length, "can find and pair this machine.")
    if not confirm("Open that window now?", agreed):
        return FAIL
    ctl("discoverable", "on")
    ctl("pairable", "on")
    say("Open: start pairing on the device now.")
    try:
        ctl("--timeout", str(length), timeout=length + 15, text_in="agent NoInputNoOutput\ndefault-agent\n")
    finally:
        # Put both back as they were found.
        if before_facts.get("Pairable") != "yes":
            ctl("pairable", "off")
        if before_facts.get("Discoverable") != "yes":
            ctl("discoverable", "off")
    say("Closed: the window is over.")
    new = [d for d in paired() if d["Address"] not in before]
    if not new:
        say("Newly paired: none.")
        return OK
    say("Newly paired: %d" % len(new))
    for number, dev in enumerate(new, 1):
        say("%d %s" % (number, name_of(dev)))
    return OK
