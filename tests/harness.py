"""What every test shares: a made-up machine, and ways to run patchy on it.

Nothing real is called. The commands patchy runs are the stand-ins in
tests/stand-ins, first on the search path, and they answer from files in
a folder made for each test. No sound, no window, no Bluetooth.
"""
import fcntl
import json
import os
import pathlib
import pty
import select
import shutil
import stat
import struct
import subprocess
import sys
import tempfile
import termios
import unittest

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tests" / "fixtures"))
import make_fixtures  # noqa: E402


class Case(unittest.TestCase):
    stand_ins = None  # None means all of them

    def setUp(self):
        self.state = pathlib.Path(tempfile.mkdtemp(prefix="patchy-test-"))
        self.addCleanup(shutil.rmtree, self.state, True)
        for name, data in (("sound.json", make_fixtures.sound), ("blue.json", make_fixtures.blue), ("graph.json", make_fixtures.graph)):
            (self.state / name).write_text(json.dumps(data), encoding="utf-8")
        bin_dir = self.state / "bin"
        bin_dir.mkdir()
        for source in sorted((REPO / "tests" / "stand-ins").iterdir()):
            if self.stand_ins is not None and source.name not in self.stand_ins:
                continue
            target = bin_dir / source.name
            shutil.copyfile(source, target)
            target.chmod(target.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
        for folder in ("home", "run", "asound"):
            (self.state / folder).mkdir()
        self.conf = self.state / "home" / ".config" / "patchy" / "patchy.conf"
        self.env = {
            "PATH": "%s:%s" % (bin_dir, os.environ.get("PATH", "/usr/bin:/bin")),
            "HOME": str(self.state / "home"),
            "TEST_STATE": str(self.state),
            "XDG_RUNTIME_DIR": str(self.state / "run"),
            "PATCHY_ASOUND": str(self.state / "asound"),
            "PATCHY_SETTLE": "0",
            "TERM": "dumb",
        }

    # ------------------------------------------------------------------

    def mood(self, name):
        """Make a file the stand-ins look for."""
        (self.state / name).write_text("", encoding="utf-8")

    def settings(self, *lines):
        self.conf.parent.mkdir(parents=True, exist_ok=True)
        self.conf.write_text("".join(line + "\n" for line in lines), encoding="utf-8")

    def data(self, name):
        return json.loads((self.state / name).read_text(encoding="utf-8"))

    def put(self, name, data):
        (self.state / name).write_text(json.dumps(data), encoding="utf-8")

    def calls(self, start=""):
        """The lines the stand-ins wrote down that begin with start."""
        log = self.state / "calls.log"
        if not log.exists():
            return []
        return [line for line in log.read_text(encoding="utf-8").splitlines() if line.startswith(start)]

    def changes(self):
        """The calls that would change a real machine."""
        quiet = (
            "pactl -f json",
            "pactl info",
            "bluetoothctl show",
            "bluetoothctl devices",
            "bluetoothctl info",
            "pw-link -o",
            "pw-link -i",
            "pw-link -l",
            "systemctl --user is-active",
            "systemctl --user show",
            "systemctl --user list-units",
            "systemctl --user reset-failed",
            "tailscale",
            "journalctl",
            "ffmpeg -hide_banner -devices",
        )
        return [line for line in self.calls() if not line.startswith(quiet)]

    def patchy(self, *args):
        """Run patchy with no terminal. Returns (exit status, all it printed)."""
        done = subprocess.run(
            ["sh", str(REPO / "patchy"), *args],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            env=self.env,
            text=True,
            timeout=60,
        )
        return done.returncode, done.stdout

    def typed(self, args, lines, timeout=60, script=None):
        """Run patchy at a made-up terminal, with these lines typed.

        With script, that sh script of the repository is run in its place.
        """
        master, slave = pty.openpty()
        process = subprocess.Popen(
            ["sh", str(REPO / (script or "patchy")), *args],
            stdin=slave,
            stdout=slave,
            stderr=slave,
            env=self.env,
            start_new_session=True,
        )
        os.close(slave)
        # The end-of-input key last, so a question never waits for ever.
        os.write(master, ("".join(line + "\n" for line in lines) + "\x04").encode())
        chunks = []
        while True:
            ready, _, _ = select.select([master], [], [], timeout)
            if not ready:
                process.kill()
                self.fail("patchy did not end. So far: %r" % b"".join(chunks))
            try:
                chunk = os.read(master, 4096)
            except OSError:
                break
            if not chunk:
                break
            chunks.append(chunk)
        os.close(master)
        code = process.wait(timeout=timeout)
        text = b"".join(chunks).decode("utf-8", "replace").replace("\r\n", "\n")
        return code, text

    def session(self, args, steps, size=(24, 80), timeout=30):
        """Run patchy at a made-up terminal of this size, a step at a time.

        Each step is (text to wait for, keys to send then). After the last
        step patchy must end by itself. Returns (status, all it printed).
        """
        master, slave = pty.openpty()
        fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", size[0], size[1], 0, 0))
        process = subprocess.Popen(
            ["sh", str(REPO / "patchy"), *args],
            stdin=slave,
            stdout=slave,
            stderr=slave,
            env=self.env,
            start_new_session=True,
        )
        os.close(slave)
        seen = b""
        mark = 0
        steps = list(steps)
        while True:
            if steps and steps[0][0].encode() in seen[mark:]:
                mark = len(seen)
                os.write(master, steps.pop(0)[1].encode())
            ready, _, _ = select.select([master], [], [], timeout)
            if not ready:
                process.kill()
                waiting = steps[0][0] if steps else "the end"
                self.fail("patchy stopped answering, waiting for %r. So far: %r" % (waiting, seen))
            try:
                chunk = os.read(master, 4096)
            except OSError:
                break
            if not chunk:
                break
            seen += chunk
        os.close(master)
        code = process.wait(timeout=timeout)
        self.assertEqual(steps, [], "these steps were never reached; so far: %r" % seen)
        return code, seen.decode("utf-8", "replace").replace(chr(13) + chr(10), chr(10))

    def lines_fit(self, text, width=40):
        long = [line for line in text.splitlines() if len(line) > width]
        self.assertEqual(long, [], "lines over %d characters" % width)
