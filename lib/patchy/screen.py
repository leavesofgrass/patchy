"""patchy screen: the optional full-screen view.

It is started by its own word and is never the default. It is a way to
look at the same lists: every list is read by running a plain patchy
word, and every change is made by leaving the screen and running the
plain word at the terminal, where it asks its own question. So the
rules for a radio's device are the same here as everywhere.

Made to be read by ear and on a Braille display:
  - no boxes, no color; the chosen line starts with ">" and holds the
    terminal's cursor, which is what a Braille display follows;
  - the top line says which list this is, the bottom line says what
    just happened, the meaning first;
  - the keyboard only.

When it cannot start, it says why in words and the line menu opens.
"""

import os
import re
import subprocess
import sys

from .term import OK, clean, read_line, say

MAIN = os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir, "main.py")
SMALLEST = (10, 40)
COUNT_LINE = re.compile(r"^[A-Za-z][A-Za-z ,]*: [0-9]+$")

# Each list: its title, the word that reads it, and what Enter offers.
# An action: its label, the words to run, and the questions to ask
# first. {n} is the chosen line's number; {1}, {2} are the answers.
LISTS = (
    (
        "Outputs",
        ["outputs"],
        (
            ("make it the default", ["output", "{n}"], ()),
            ("set its level", ["level", "{n}", "{1}"], ("Percent, 0 to 100: ",)),
            ("mute it", ["mute", "{n}"], ()),
            ("unmute it", ["unmute", "{n}"], ()),
        ),
    ),
    (
        "Inputs",
        ["inputs"],
        (
            ("make it the default", ["input", "{n}"], ()),
            ("set its level", ["inlevel", "{n}", "{1}"], ("Percent, 0 to 100: ",)),
            ("mute it", ["inmute", "{n}"], ()),
            ("unmute it", ["inunmute", "{n}"], ()),
        ),
    ),
    (
        "Programs",
        ["programs"],
        (("move it to another output", ["move", "{n}", "{1}"], ("outputs", "Output number: ")),),
    ),
    (
        "Links",
        ["links"],
        (("patch a new link", ["link", "{1}", "to", "{2}"], ("jacks", "Source number: ", "Destination number: ")),),
    ),
    (
        "Bluetooth",
        ["devices"],
        (
            ("connect it", ["connect", "{n}"], ()),
            ("disconnect it", ["disconnect", "{n}"], ()),
            ("trust it", ["trust", "{n}"], ()),
            ("its facts", ["device", "{n}"], ()),
        ),
    ),
)
HELP = (
    "patchy screen: the keys",
    "",
    "Down, Up, or j, k: the next line,",
    "the line before.",
    "Right, Left, or Tab: the next list,",
    "the list before.",
    "Enter: what can be done with the",
    "chosen line. It asks before a change.",
    "r: read the list again.",
    "s: scan for Bluetooth devices.",
    ": type any patchy word.",
    "? these lines.",
    "q: leave.",
)


def patchy(words, capture):
    """Run a plain patchy word. Captured: (status, lines)."""
    command = [sys.executable, "-I", MAIN, *words]
    if not capture:
        return subprocess.run(command, check=False).returncode, []
    done = subprocess.run(command, capture_output=True, text=True, errors="replace", stdin=subprocess.DEVNULL, check=False)
    return done.returncode, [clean(line) for line in (done.stdout + done.stderr).splitlines()]


def split(lines):
    """A list's lines as (lines before the items, items, lines after).

    An item is a numbered line and the lines under it, as (number, lines).
    A line such as "Programs recording: 1" after the items starts what
    comes after: it is shown, and cannot be chosen, since its numbers
    would mean something else.
    """
    before = []
    items = []
    after = []
    for line in lines:
        first = line.split(" ", 1)[0]
        if after or (items and COUNT_LINE.match(line)):
            after.append(line)
        elif first.isdigit() and " " in line:
            items.append((first, [line]))
        elif items:
            items[-1][1].append(line)
        else:
            before.append(line)
    return before, items, after


def cannot_start():
    """Why the screen cannot start here, in words, or None."""
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        return "there is no terminal"
    if os.environ.get("TERM", "dumb") in ("", "dumb", "unknown"):
        return "this terminal cannot place text"
    try:
        import curses  # noqa: F401
    except ImportError:
        return "this Python has no curses"
    return None


class View:
    def __init__(self, curses, window):
        self.curses = curses
        self.window = window
        self.which = 0
        self.line = 0
        self.top = 0
        self.before = []
        self.items = []
        self.after = []
        self.status = "Ready. ? for the keys."
        self.read()

    def read(self):
        title, words, _ = LISTS[self.which]
        code, lines = patchy(words, True)
        self.before, self.items, self.after = split(lines)
        self.line = min(self.line, max(len(self.items) - 1, 0))
        self.top = 0

    def put(self, row, text):
        height, width = self.window.getmaxyx()
        if 0 <= row < height:
            try:
                self.window.addstr(row, 0, text[: width - 1])
            except self.curses.error:
                pass

    def draw(self):
        window = self.window
        height, width = window.getmaxyx()
        window.erase()
        title = LISTS[self.which][0]
        self.put(0, "patchy: %s, list %d of %d" % (title, self.which + 1, len(LISTS)))
        row = 1
        for line in self.before:
            self.put(row, line)
            row += 1
        room = height - 2
        # Keep the chosen item in view.
        if self.line < self.top:
            self.top = self.line
        while True:
            used = row
            cursor = None
            for index in range(self.top, len(self.items)):
                size = len(self.items[index][1])
                if used + size > room:
                    break
                if index == self.line:
                    cursor = used
                used += size
            if cursor is not None or self.top >= self.line:
                break
            self.top += 1
        used = row
        for index in range(self.top, len(self.items)):
            lines = self.items[index][1]
            if used + len(lines) > room:
                break
            mark = "> " if index == self.line else "  "
            for line in lines:
                self.put(used, mark + line)
                used += 1
        else:
            # Every item fit: what comes after them, as far as there is room.
            for line in self.after:
                if used >= room:
                    break
                self.put(used, "  " + line)
                used += 1
        self.put(height - 2, "Enter acts, Tab next, ? keys, q quit")
        self.put(height - 1, self.status)
        # The cursor on the chosen line: a Braille display follows it.
        try:
            window.move(cursor if cursor is not None else 0, 0)
        except self.curses.error:
            pass
        window.refresh()

    def outside(self, action):
        """Leave the screen, do something at the plain terminal, come back."""
        self.curses.def_prog_mode()
        self.curses.endwin()
        try:
            result = action()
            read_line("Enter goes back to the screen: ")
        finally:
            self.curses.reset_prog_mode()
            self.window.clearok(True)
        self.read()
        return result

    def act(self):
        title, _, actions = LISTS[self.which]
        if not self.items:
            self.status = "Nothing to act on in this list."
            return
        number, lines = self.items[self.line]

        def ask():
            say(*lines)
            for count, (label, _, _) in enumerate(actions, 1):
                say("%d %s" % (count, label))
            answer = (read_line("A number, or Enter to go back: ") or "").strip()
            if not answer:
                return "Left as it was."
            if not answer.isdigit() or not 1 <= int(answer) <= len(actions):
                return "No such choice: %s." % answer
            label, words, questions = actions[int(answer) - 1]
            answers = []
            for question in questions:
                if not question.endswith(": "):
                    patchy([question], False)
                    continue
                reply = (read_line(question) or "").strip()
                if not reply:
                    return "Left as it was."
                answers.append(reply)
            filled = [word.replace("{n}", number) for word in words]
            for count, reply in enumerate(answers, 1):
                filled = [word.replace("{%d}" % count, reply) for word in filled]
            code, _ = patchy(filled, False)
            return "Done: %s." % label if code == OK else "Not done: %s." % label

        self.status = self.outside(ask)

    def word(self):
        def ask():
            line = (read_line("patchy> ") or "").split()
            if not line:
                return "Left as it was."
            if line[0] in ("screen", "menu"):
                return "That word is not run from here."
            code, _ = patchy(line, False)
            return "Done: %s." % line[0] if code == OK else "Not done: %s." % line[0]

        self.status = self.outside(ask)

    def scan(self):
        def ask():
            code, _ = patchy(["scan"], False)
            if code != OK:
                return "Not done: scan."
            answer = (read_line("A number pairs it, Enter goes back: ") or "").strip()
            if not answer:
                return "Scan done. Nothing paired."
            code, _ = patchy(["pair", answer], False)
            return "Done: pair." if code == OK else "Not done: pair."

        self.status = self.outside(ask)

    def show_help(self):
        self.outside(lambda: say(*HELP))
        self.status = "Ready. ? for the keys."

    def turn(self, step):
        self.which = (self.which + step) % len(LISTS)
        self.line = 0
        self.read()
        self.status = "%s: %d." % (LISTS[self.which][0], len(self.items))

    def move(self, step):
        if not self.items:
            self.status = "This list is empty."
            return
        self.line = max(0, min(len(self.items) - 1, self.line + step))
        self.status = "Line %d of %d." % (self.line + 1, len(self.items))

    def loop(self):
        curses = self.curses
        while True:
            self.draw()
            try:
                key = self.window.getch()
            except KeyboardInterrupt:
                return
            # 4 is the end-of-input key, 27 is Escape.
            if key in (ord("q"), ord("Q"), 4, 27, -1):
                return
            if key in (curses.KEY_DOWN, ord("j")):
                self.move(1)
            elif key in (curses.KEY_UP, ord("k")):
                self.move(-1)
            elif key in (curses.KEY_RIGHT, 9, ord("l")):
                self.turn(1)
            elif key in (curses.KEY_LEFT, curses.KEY_BTAB, ord("h")):
                self.turn(-1)
            elif key in (curses.KEY_ENTER, 10, 13):
                self.act()
            elif key == ord("r"):
                self.read()
                self.status = "Read again: %d." % len(self.items)
            elif key == ord("s"):
                self.scan()
            elif key == ord(":"):
                self.word()
            elif key == ord("?"):
                self.show_help()
            elif key == curses.KEY_RESIZE:
                self.status = "The screen changed size."
            else:
                self.status = "No such key. ? for the keys."


def main():
    """Run the screen. Returns None when it could not start, with why said."""
    why = cannot_start()
    if why is None:
        import curses

        try:
            window = curses.initscr()
        except curses.error:
            why = "this terminal is not known here"
        else:
            try:
                height, width = window.getmaxyx()
                if height < SMALLEST[0] or width < SMALLEST[1]:
                    why = "the terminal is smaller than 40 by 10"
                else:
                    curses.noecho()
                    curses.cbreak()
                    window.keypad(True)
                    View(curses, window).loop()
            finally:
                curses.endwin()
    if why is not None:
        say("The full screen view cannot start:", "%s." % why, "The line menu opens in its place.")
        return None
    say("73, patchy out.")
    return OK
