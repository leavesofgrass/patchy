# patchy: text interfaces

Research note. Checked Saturday, December 26, 2026.

## Summary

1. Keep the numbered line menu and plain words as the default.
2. Richer face, recommended: Python curses, one column, no boxes.
3. Runner-up: whiptail, called as a program.
4. Curses adds no download and lets patchy place the cursor itself.
5. Textual, urwid and prompt_toolkit: no finished screen reader support found.
6. Emacspeak speaks full-screen terminal programs poorly, by its manual.
7. NVDA has an open bug on cursor tracking over SSH.
8. Print one confirming line after every change.
9. Use exit codes 0, 1, 2 and a tab-separated `--porcelain` form.
10. Nothing here was tried with the owner's readers or display.

Each claim is marked "documented" (with a link) or "not verified".
"Proposal" means a design choice of this note.

## Already covered in the wiki

Note: "Terminal Interfaces for Screen Readers and Braille Displays".

1. Line menus suit speech and a 40-cell line better than full screen.
2. The one main CLI study (2021); none found on full screen or Braille.
3. How NVDA, JAWS, BRLTTY, Speakup, Fenrir and Emacspeak meet a terminal.
4. Projects with accessible modes drop back to numbered prompts.
5. Rules for commands, menus and drawn views; it favored dialog.

What follows is new, or changes that last point.

## Candidates for the richer face

No source found tests any of these with JAWS, or with the Mantis Q40.
None has a published accessibility statement that this search found,
except where an issue thread is linked.

### Python curses (standard library)

- Download: none with a normal Debian Python. Not verified for
  stripped installs such as `python3-minimal`.
- License: Python's own. Not verified here.
- The program controls the cursor. `leaveok(False)` moves it to the
  program's position after each update. Documented:
  https://docs.python.org/3.11/library/curses.html
- An unknown terminal may make `initscr` exit the interpreter.
  Documented at the same link.
- Redraw noise: curses sends only changes. Not verified by ear.
- Focus announcement: none. A reader gets text and a cursor.
- BRLTTY follows the cursor. Documented:
  https://brltty.app/doc/Manual-BRLTTY/English/BRLTTY.txt
- Emacspeak: see "Readers over all of these".

### whiptail (newt)

- New: its list box leaves the cursor at the start of the current item.
  Documented in the source:
  https://sources.debian.org/data/main/n/newt/0.52.23-1/listbox.c
- A Debian accessibility list reply (February 2024) says a Braille
  cursor problem in dialog screens went away with whiptail.
  Documented:
  https://www.mail-archive.com/debian-accessibility@lists.debian.org/msg14262.html
- Debian 12: 0.52.23, about 24 kB. Debian 13: 0.52.25, about 24 kB.
  Needs libnewt, libpopt and libslang. Their sizes were not checked.
  Documented: https://packages.debian.org/bookworm/whiptail
  and https://packages.debian.org/trixie/whiptail
- Useful options: `--topleft`, `--notags`, `--nocancel`,
  `--default-item`. Documented:
  https://manpages.debian.org/trixie/whiptail/whiptail.1.en.html
- It draws boxes. No option to remove them is listed there.
- Each screen is a new program, so each choice repaints. Not verified
  how much a reader repeats.
- License: LGPL 2, from the wiki note. Not rechecked.

### dialog

- The wiki covers its `--visit-items` and `--no-lines` switches.
- The 2024 reply above suggests its default cursor misleads Braille.
  Whether `--visit-items` cures that is not verified.
- Debian 12: about 277 kB, on amd64. Debian 13: about 123 kB plus its
  library package, size not checked. Documented:
  https://packages.debian.org/bookworm/dialog
  and https://packages.debian.org/trixie/dialog
- License: LGPL, from the wiki note. Not rechecked.

### urwid

- No accessibility statement or screen reader issue found. That is a
  search result, not proof that none exists.
- Whether its focused widget holds the real cursor: not verified.
- Debian 12: 2.1.2, about 177 kB. Debian 13: 2.6.16, about 191 kB, plus
  typing-extensions (88 kB) and wcwidth (24 kB). Documented:
  https://packages.debian.org/bookworm/python3-urwid
  and https://packages.debian.org/trixie/python3-urwid
- License: LGPL 2.1 only, for release 5.4.0. Documented:
  https://pypi.org/pypi/urwid/json

### prompt_toolkit

- Its menus did not put the cursor on the focused item; a blind
  developer reported this for BRLTTY in 2024. Dialog buttons did.
  The issue was open when read. Documented:
  https://github.com/prompt-toolkit/python-prompt-toolkit/issues/1848
- Debian 12: 3.0.36, about 270 kB. Debian 13: 3.0.51, about 272 kB.
  Needs wcwidth. Recommends Pygments (816 kB). Documented:
  https://packages.debian.org/bookworm/python3-prompt-toolkit
  and https://packages.debian.org/trixie/python3-prompt-toolkit
- License: BSD. Documented: https://pypi.org/pypi/prompt-toolkit/json
- Its plain prompt (not its full screen) might serve the line menu.
  Not verified with any reader. The standard `input` is enough.

### Textual

- The accessibility issue is open. The last comment read, January 2026,
  asks for plans and shows no reply. Documented:
  https://github.com/Textualize/textual/issues/2425
- Behavior with NVDA, JAWS or BRLTTY: no direct report found.
- Debian 12 ships 0.1.13, far behind the current 8.2.8. Documented:
  https://packages.debian.org/bookworm/python3-textual
  and https://pypi.org/pypi/textual/json
- Debian 13 ships 2.1.2. With all Python dependencies, about 1.7 MB of
  downloads (sum of package pages). Documented:
  https://packages.debian.org/trixie/python3-textual
  and https://packages.debian.org/trixie/python3-rich
- License: MIT. Documented: https://pypi.org/pypi/textual/json

### Readers over all of these

- NVDA, Windows Terminal, SSH: an open bug reports speech a character
  or line behind the cursor in a remote editor. A longer caret timeout
  is the suggested workaround. A fix was linked in July 2026; whether
  it shipped is not verified.
  https://github.com/nvaccess/nvda/issues/19503
- JAWS, PuTTY: a 2020 report says a highlighted menu item was not read.
  Documented as one user's report:
  https://nfbnet.org/pipermail/nfbcs_nfbnet.org/2020-September/014621.html
- A 2009 post says cursor shape mattered: JAWS tracked a horizontal
  line cursor, not a block or vertical one. Old; not verified today.
  https://www.mail-archive.com/jaws-users-list@jaws-users.com/msg19272.html
- Emacspeak terminal, character mode: it speaks only the last chunk of
  output, typically the last line. It has a separate pointer (`C-t`
  commands) and a review mode (`C-t q`). Documented:
  https://tvraman.github.io/emacspeak/manual/Running-Terminal-Based-Applications.html
- So under Emacspeak, use the line menu. Proposal.

## Recommendation

**Curses**, built only after the words and line menu are done.

- It is in the standard library, so there is nothing to install.
- patchy decides where the cursor sits and what gets redrawn.
- No boxes need to be drawn at all.
- It can copy the newt pattern: cursor on the item's first character.

**Runner-up: whiptail.** Less code, and the best evidence on cursor
placement. The cost: boxes, a repaint per screen, less control.

Before writing much curses code, try a 30-line whiptail menu and a
curses menu side by side over SSH. Neither is proven by ear.

This differs from the wiki note, which favored dialog.

## Rules for the curses view

All are proposals unless marked.

### Cursor and lines

1. One column. No panes, no boxes, no line characters.
2. Keep the cursor visible: try `curs_set(1)`, ignore `curses.error`.
3. Set `leaveok(False)`.
4. After every update, `move` to the first character of the focused
   item, then refresh. Make that the last thing drawn.
5. Items start with a number and name: `3 Kitchen speaker`.
6. Say state in words on the item's line: `connected`, `playing`.
7. Reverse video may add to the cursor. It never replaces it.
8. No color by default. Honor `NO_COLOR`.

### Status

1. One status line, always the same row, just above the list.
2. Meaning first: `Connected: kitchen speaker`.
3. Key `s` moves the cursor to the status line, for Braille. The next
   arrow key returns to the list. Braille follows the cursor, so a
   status line elsewhere may never reach the display.
4. After a change, keep the new state on the item's own line too.

### Redraw

1. Redraw only after a key, or once when a slow job ends.
2. Change only the lines that changed. Use `erase`, not `clear`.
3. No clock, spinner, meter or timed refresh.
4. Before slow work: `Pairing, up to 30 seconds`.
5. A device that appears on its own does not move the list. Say
   `New device found. r to reload`.

### Width and keys

1. Lay out for 40 columns always. A wide screen gets blank space.
2. Cut no name silently. Wrap it to a second line.
3. Every action has a single key and a number. Arrows also work.
4. Set a short escape delay (`curses.set_escdelay`).
5. On quit, print the last status as plain text, since the drawn
   screen may vanish.

### Detect and fall back

Check in this order, before `initscr`:

1. Standard input and output are both terminals.
2. `TERM` is set, and is not `dumb` or `unknown`.
3. `setupterm` succeeds, and `tigetstr("cup")` is not empty.
4. Size is at least 40 columns by 10 rows.
5. `import curses` works.

If any check fails, print one line with the reason, then run the line
menu. Example: `Full screen needs 40 columns. Using menu.`

Never try to detect a screen reader. The wiki note covers why.
Offer `patchy menu --plain` and a setting that pins the line menu.

On a resize below the minimum, leave curses and say why.

## What makes a line menu pleasant

### What older interfaces do

- BBS and packet nodes: short word commands, `?` lists them, and a bad
  command gets one line that says how to get help. Documented for a
  current packet node:
  https://wiki.oarc.uk/packet:bpq_commands
- lynx: numbered links, and an option that puts the cursor on the
  chosen link. Documented: https://man.archlinux.org/man/lynx.1.en
- mutt: a `braille_friendly` setting leaves the cursor at the start of
  the current menu line. Seen in a copy of the manual; the official
  page was not fetched. Not verified.
- pine and alpine: one letter per action, shown on fixed lines. A
  cursor option exists by user report; not verified in its manual.
- nmtui, alsamixer, raspi-config: drawn screens. Take their short,
  stable lists. Do not take boxes or bar meters. The wiki records a
  warning that alsamixer defeats a console reader's cursor tracking.

### Rules (proposals)

- A heading line names the place and the present state.
- Group by subject: Sound, then Bluetooth.
- A group heading is a word alone on its line, not underlined.
- One blank line between groups. Never two.
- Numbers run through the whole menu and never change meaning.
- A missing device does not renumber the fixed actions.
- Items start in column one, so Braille finds them in the same cell.
- No column padding. `1 status: what plays where` wastes no cells.
- The prompt is short and always the same: `patchy> `.
- Print the menu once. `m` prints it again.
- Accept the number or the word.
- A bad entry: `No such choice: 12. Type m for menu.`

### Sample main menu 1: numbered and grouped

```text
patchy main menu
Playing on: kitchen speaker, 45 percent

Sound
1 status: what plays where
2 route: send sound to a device
3 volume: louder or quieter
4 mute: silence or restore

Bluetooth
5 list: known devices
6 connect: a known device
7 drop: disconnect a device
8 pair: add a new device

m menu, h help, q quit
patchy>
```

### Sample main menu 2: node style, fewer lines

```text
patchy node. Out: kitchen, 45 percent
Sound: status route volume mute
Bluetooth: list connect drop pair
Other: help quit
patchy>
```

An amateur radio touch can live in the greeting and sign-off, such as
`73, patchy out.` Keep it out of errors and machine output.

## Unix conventions

### Words

- One word does one thing: `status`, `list`, `route`, `connect`.
- The menu and curses view only call these words.
- Composition is the aim. Documented:
  https://cscie26.dce.harvard.edu/hw/ch01s06.html
- Options come before operands, and `--` ends options. Documented:
  https://pubs.opengroup.org/onlinepubs/9699919799/basedefs/V1_chap12.html
- Device names are operands, so `patchy connect -- NAME` must work.

### Output

- Results go to standard output; errors and progress to standard error.
  Documented: https://clig.dev/
- Offer a plain or JSON form for scripts. Documented at the same link.
- Proposal: `--porcelain`, one record per line, tabs between fields,
  no header, no color, never translated, fields only added at the end.
- The stability promise follows git's porcelain form. Documented:
  https://git-scm.com/docs/git-status
- Device names come from other people's hardware. Strip control
  characters, tabs and escape codes before printing. Proposal.

Proposed record:

```text
kind<TAB>id<TAB>state<TAB>name
```

`<TAB>` stands for one tab character. The name goes last.

### Quiet or a confirming line

The old rule says a program with nothing surprising to say says
nothing. Documented:
https://cscie26.dce.harvard.edu/hw/ch01s06.html

Newer guidance says to tell the user when state changes. Documented:
https://clig.dev/

**Recommend: confirm every change with one line.** Silence sounds the
same as a hang. Examples:

- `Connected: kitchen speaker`
- `Volume 45 percent, was 40`
- `Already connected: kitchen speaker`

Offer `-q` for scripts. Failures speak even with `-q`.
Say the result only after checking it really happened.

### Exit codes

- `0`: done, or already so.
- `1`: tried and failed, or not found.
- `2`: wrong usage.

Zero for success and non-zero for failure is documented:
https://clig.dev/

Do not use the `sysexits` set. FreeBSD's page calls it deprecated.
Documented: https://man.freebsd.org/cgi/man.cgi?sysexits

### Help

Sections, in the usual man page order: NAME, SYNOPSIS, DESCRIPTION,
OPTIONS, EXIT STATUS, ENVIRONMENT, FILES, EXAMPLES, SEE ALSO.
Documented: https://man7.org/linux/man-pages/man7/man-pages.7.html

- `patchy help WORD` prints a short form, under one screen.
- `-h` and `--help` work everywhere. Documented: https://clig.dev/
- Lead examples with the commonest task.

### Files and color

- Settings: `$XDG_CONFIG_HOME/patchy`, else `~/.config/patchy`.
- State, such as the last route: `$XDG_STATE_HOME/patchy`, else
  `~/.local/state/patchy`.
- Sockets or locks: `$XDG_RUNTIME_DIR`. It has no default.
- Documented:
  https://specifications.freedesktop.org/basedir/latest/
- If the runtime directory is unset, say so in words. It may be missing
  in some SSH command sessions. Not verified on the target machine.
- `NO_COLOR` set and not empty means no color. Documented:
  https://no-color.org/
- Also no color when output is not a terminal or `TERM` is `dumb`.
  Documented: https://clig.dev/

## Not verified by anyone, as far as found

- Any of these toolkits with JAWS or with a 40-cell display over SSH.
- urwid with any screen reader.
- Textual's behavior with NVDA, JAWS or BRLTTY.
- Whether newt's cursor placement is heard well by NVDA or JAWS.
- Whether dialog's `--visit-items` fixes the Braille cursor.
- Whether the NVDA caret fix has shipped.
- How Emacspeak speaks these particular menus.

## Sources

- https://brltty.app/doc/Manual-BRLTTY/English/BRLTTY.txt
- https://clig.dev/
- https://cscie26.dce.harvard.edu/hw/ch01s06.html
- https://docs.python.org/3.11/library/curses.html
- https://git-scm.com/docs/git-status
- https://github.com/nvaccess/nvda/issues/19503
- https://github.com/prompt-toolkit/python-prompt-toolkit/issues/1848
- https://github.com/Textualize/textual/issues/2425
- https://man.archlinux.org/man/lynx.1.en
- https://man.freebsd.org/cgi/man.cgi?sysexits
- https://man7.org/linux/man-pages/man7/man-pages.7.html
- https://manpages.debian.org/trixie/whiptail/whiptail.1.en.html
- https://nfbnet.org/pipermail/nfbcs_nfbnet.org/2020-September/014621.html
- https://no-color.org/
- https://packages.debian.org (bookworm and trixie package pages)
- https://pubs.opengroup.org/onlinepubs/9699919799/basedefs/V1_chap12.html
- https://pypi.org (JSON records for textual, urwid, prompt-toolkit)
- https://sources.debian.org/data/main/n/newt/0.52.23-1/listbox.c
- https://specifications.freedesktop.org/basedir/latest/
- https://tvraman.github.io/emacspeak/manual/Running-Terminal-Based-Applications.html
- https://wiki.oarc.uk/packet:bpq_commands
- https://www.mail-archive.com (the two list posts linked above)

## Open questions for the owner

1. Which SSH program from Windows: Windows Terminal or PuTTY?
2. Which reader do you use most for SSH, NVDA or JAWS?
3. Will you try a whiptail menu and a curses menu side by side?
4. In a terminal, contracted or computer Braille on the Mantis?
5. Should the line menu print once, with `m` to repeat?
6. Is Emacspeak use of patchy real enough to need testing?
7. Do you want the `73` sign-off, or plain only?
8. Is one confirming line right, with `-q` for scripts?
