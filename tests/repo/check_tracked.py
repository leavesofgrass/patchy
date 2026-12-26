"""Fail if a file of this repository names a real machine, person or address.

    python3 tests/repo/check_tracked.py            every file git would track
    python3 tests/repo/check_tracked.py FILE ...   these files
    python3 tests/repo/check_tracked.py --hash WORD ...   print word hashes

patchy is written for any Linux machine and tied to none, so that it can
be given to others. No tracked file may hold:

  - a machine address (IPv4), other than the ones kept for documents;
  - a tailnet name;
  - a Bluetooth address, other than the made-up AA:BB:CC:DD:EE:FF and
    the range kept for documents, 00:00:5E:00:53:xx;
  - one of the listed names of machines and people.

The listed names are kept here as hashes, so this file does not hold them
either. To add one: run this file with --hash and the word, and put the
line it prints into NAMES.

It prints the file, the line number and the kind, never the thing found.
Exit 0 pass, 1 fail, 2 the check could not run.
"""

import hashlib
import ipaddress
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]

ALLOWED = [ipaddress.ip_network(n) for n in ("127.0.0.1/32", "0.0.0.0/32", "192.0.2.0/24", "198.51.100.0/24", "203.0.113.0/24")]
TAILNET = ipaddress.ip_network((100 << 24 | 64 << 16, 10))
IPV4 = re.compile(r"(?<![0-9])(?<![0-9]\.)[0-9]{1,3}(?:\.[0-9]{1,3}){3}(?![0-9])(?!\.[0-9])")
TSNET = re.compile(r"[a-z0-9-]+\.ts\.net(?![a-z0-9-])", re.IGNORECASE)
BLUETOOTH = re.compile(r"(?<![0-9A-Fa-f])[0-9A-Fa-f]{2}(?:[:_-][0-9A-Fa-f]{2}){5}(?![0-9A-Fa-f])")
WORD = re.compile(r"[a-z0-9]+")

# sha256 of each listed name, in small letters. See --hash.
NAMES = {
    "092cda390b47416151199357c71b71d07dbc1fc70a57399d2c91fe246691112c",
    "8a88fbb234ec0452991a71276cb1be9e6aca02cafbe4718831d165373b968a9b",
    "2c2b76080bad0b14e742ca55683d0548b451e61cc9f18bec94992346d48249bf",
    "bfef4adc39f01b033fe749bb5f28f10b581fef319d34445d21a7bc63fe732fa3",
    "23c03436f216d0e3f823deb87278b50ae905bcc2ca8d6df3b1e935fdc3900f95",
    "add1743eae5bbd8ea17b3d3b3531d0f3de072d10599edc0d8e107af90e52245a",
    "3d1c54cff0dc4d60ad4f30b72331c02936c4871f29f8b153ddeb5b8677254f0f",
    "59db5852ff391853dcabf29319bc4881765c6024076d132187ac400ce11a4b5c",
    "bb472edb86809a761936d90c70aeb4346618aa71da7a00c16e334863499108fd",
    "0810040dd92ffa55bcf77f31d57366fcc35c03b2f755d913f85c8970fbc5d999",
    "feaf2e8638e905e7bb73a891588895c184e5939cef0ec00c5fa9009ba2d5cb18",
    "2c6e8357afb23450e26261b0f91872d8587f7557e415fb379b9f8b41d7f26b90",
}
SKIP = {".git", ".tmp", "__pycache__"}


def word_hash(word):
    return hashlib.sha256(word.lower().encode("utf-8")).hexdigest()


def kinds(line):
    """The kinds of thing found in one line."""
    found = []
    for match in IPV4.finditer(line):
        parts = [int(p) for p in match.group().split(".")]
        if max(parts) > 255:
            continue
        address = ipaddress.ip_address(bytes(parts))
        if any(address in net for net in ALLOWED):
            continue
        if address in TAILNET:
            found.append("tailnet address")
        elif address.is_private:
            found.append("private address")
        else:
            found.append("address")
    for match in TSNET.finditer(line):
        if match.group().lower() != "name.ts.net":
            found.append("tailnet name")
    for match in BLUETOOTH.finditer(line):
        plain = re.sub(r"[:_-]", ":", match.group().upper())
        if plain == "AA:BB:CC:DD:EE:FF" or plain.startswith("00:00:5E:00:53:"):
            continue
        found.append("Bluetooth address")
    for word in WORD.findall(line.lower()):
        if word_hash(word) in NAMES:
            found.append("listed name")
    return found


def listed(root):
    """Every file git tracks or would track; without git, every file."""
    try:
        done = subprocess.run(
            ["git", "-C", str(root), "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
            capture_output=True,
            timeout=60,
        )
        if done.returncode == 0:
            names = done.stdout.decode("utf-8").split("\0")
            return [root / name for name in sorted(set(names)) if name]
    except (OSError, subprocess.SubprocessError):
        pass
    return sorted(p for p in root.rglob("*") if p.is_file() and not SKIP.intersection(p.relative_to(root).parts))


def main(words):
    if words[:1] == ["--hash"]:
        for word in words[1:]:
            print('    "%s",' % word_hash(word))
        return 0
    paths = [pathlib.Path(w) for w in words] or listed(ROOT)
    if not paths:
        print("Fail: no files to check.")
        return 2
    faults = 0
    checked = 0
    for path in paths:
        name = path.as_posix() if words else path.relative_to(ROOT).as_posix()
        if not path.is_file():
            continue
        try:
            text = path.read_bytes().decode("latin-1")
        except OSError as error:
            print("Fail: %s could not be read: %s" % (name, error.strerror))
            return 2
        checked += 1
        for kind in kinds(name):
            faults += 1
            print("Fail: %s, in its name: %s" % (name, kind))
        for number, line in enumerate(text.splitlines(), 1):
            for kind in kinds(line):
                faults += 1
                print("Fail: %s line %d: %s" % (name, number, kind))
    if faults:
        print("Fail: %d found in %d files." % (faults, checked))
        return 1
    print("Pass: %d files, no machine, person or address." % checked)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
