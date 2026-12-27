# patchy guide

## Name

patchy: a patch bay for sound and Bluetooth, in plain text.

## Synopsis

```text
patchy
patchy WORD [WHICH ...] [--yes]
patchy help [WORD]
```

## Description

patchy shows where sound can come from and where it can go, and lets
you change it: the default output and input, levels, which program
plays where, a card's profile, and patches from one thing to another.
It also finds, pairs and connects Bluetooth devices of every kind:
headsets, keyboards, Braille displays, radios.

It runs on any Linux machine. It talks to the sound server through
`pactl`, to the patch graph through `pw-link`, and to Bluetooth through
`bluetoothctl`. Where one of them is missing, patchy says so in words
and the rest still works.

Typed alone at a terminal, `patchy` opens a numbered menu. Every menu
choice is also a plain word you can type as a command, and every
command prints one fact a line, with the meaning first. Lines are kept
to 40 characters, for a 40-cell Braille display.

patchy reads freely. Before it changes anything, it asks.

## Asking first

- An ordinary change asks: `Type y to go on, n to leave it:`.
  The option `--yes`, or `-y`, answers y ahead of time.
- With no terminal and no `--yes`, a change is refused.
- A change to a radio's device asks for the whole word `yes`, typed
  at a terminal, each time. No option skips it. With no terminal it is
  refused. See Radio devices.
- `forget` asks for the whole word `yes` as well.

## WHICH

Where a word takes WHICH, give a number from the matching list, or
part of a name. Lists are in order of name, so a number means the same
thing until a device comes or goes. If part of a name fits more than
one, patchy says how many and changes nothing.

## Words that read

`status`
: Everything, in short: the sound server, the default output and
  input, counts, Bluetooth, radio marks, the settings file.

`outputs`
: Where sound can go. Also: `destinations`.

`inputs [all]`
: Microphones and line inputs. With `all`, the monitors of outputs
  too. Also: `sources`.

`programs`
: What is playing and on which output, and what is recording.

`levels`
: Every output's and input's level, the level first.

`cards`
: Sound cards and the profile each is using.

`profiles CARD`
: One card's profiles. What is so of a profile comes before its name.

`jacks`
: The patch bay's sources and destinations.

`links`
: What is patched to what.

`bluetooth`
: The controller's state. Also: `bt`.

`devices`
: Paired Bluetooth devices, in order of name, of every kind.

`nearby`
: Devices that answered a scan and are not paired.

`device WHICH`
: One device's facts and its address.

`radios`
: The texts that mark a radio, and every device they mark.

## Words that change sound

`output WHICH`
: Make it the default output.

`input WHICH`
: Make it the default input.

`level WHICH PERCENT`
: Set an output's level, 0 to 100.

`inlevel WHICH PERCENT`
: Set an input's level, 0 to 100.

`mute WHICH`, `unmute WHICH`
: Silence an output, or restore it.

`inmute WHICH`, `inunmute WHICH`
: Silence an input, or restore it.

`move PROGRAM OUTPUT`
: Move a playing program to another output.

`profile CARD PROFILE`
: Use another profile of a card.

`link FROM to TO`
: Patch a source to a destination. The old patches stay: a source can
  feed several places. A link lasts until either end goes away.

`unlink FROM from TO`
: Take a patch out.

## Words that change Bluetooth

`scan [SECONDS]`
: Look for devices, 5 to 60 seconds, 15 if not given. Then it lists
  what answered, numbered.

`pair WHICH`
: Pair, trust and connect, in that order. WHICH is a number from the
  scan's list, part of a name, or an address.

`trust WHICH`
: Let a paired device connect by itself.

`connect WHICH`, `disconnect WHICH`
: Connect a paired device, or drop its connection. Also: `drop`.

`forget WHICH`
: End a pairing. Asks for the word `yes`.

`visible [SECONDS]`
: Let this machine be found and paired from the other device, 30 to
  600 seconds, 180 if not given. Afterwards it puts back what it
  changed and lists what paired.

A device that shows a code to confirm cannot be paired by `pair`.
patchy says so, and says how to pair it by hand.

## Streams

`patchy listen play [MINUTES]`, `quiet`, `status`, `start [MINUTES]`,
`stop`, `check`
: Play a sound stream that arrives over the network. `check` receives
  for 10 seconds, measures, and plays nothing.

`patchy send NAME [MINUTES]`, `send ADDRESS PORT [MINUTES]`,
`send stop NAME`, `send list`
: Send one source's sound to a device. A phone or a computer opens
  `rtp://@:PORT` in VLC.

MINUTES is 1 to 480, 60 if not given. The stream is plain RTP: 16-bit
sound, 44100 Hz, one channel, about 6 MB a minute. `patchy listen help`
and `patchy send help` print each word.

## Inside a container

patchy runs inside a container, and sound can go from inside to
outside in two ways. Neither has been tried with real sound yet.

A stream, from inside to anywhere:

- `patchy send` inside the container, to a Linux machine that runs
  `patchy listen`, or to a phone that opens `rtp://@:PORT` in VLC.
- A container has no systemd. patchy sees that and runs the sender or
  the player directly. It still ends by itself when its time is up,
  and `send stop`, `send list`, `listen quiet` and `listen status`
  work the same.
- To listen inside a container, publish the port as UDP and set
  `listen-address 0.0.0.0`.
- The container needs `ffmpeg` and `timeout`, and a sound server of
  its own or the machine's socket, below.

The machine's sound socket, mounted into the container:

- Mount the machine's sound socket into the container, and name it in
  the settings: `sound-server unix:/path/in/container/native`.
  The `PULSE_SERVER` environment variable does the same and wins.
- patchy inside then reads and changes the machine's own outputs,
  inputs and programs. A program inside the container shows up under
  `programs` outside, and `move` routes it.
- The container needs `pactl`.

`patchy status` says which sound server is used, and says so when it
is inside a container.

## Other words

`protect TEXT`
: Add a radio text to the settings file.

`menu`
: The numbered menu. It needs a terminal.

`screen`
: The full screen view. See The full screen view.

`help [WORD]`
: Every word, or one word's help.

`version`
: The version.

## The menu

```text
patchy main menu
Output: Speaker, 40 percent

Sound
1 outputs: where sound can go
2 inputs: microphones and line in
...
m menu, h help, q quit
patchy>
```

Type a number or any word, then Enter. `m` prints the menu again, `h`
the help, `q` quits. Enter alone goes back. A list in the menu takes a
number to act on that line.

## The full screen view

`patchy screen` shows one list at a time on the whole terminal:
outputs, inputs, programs, links, Bluetooth devices. It is optional
and never opens by itself. It only runs the same plain words, so it
can do nothing they cannot.

- The top line says which list this is. The bottom line says what
  just happened.
- The chosen line starts with `>` and holds the terminal's cursor.
  There are no boxes and no colors.
- Down and Up, or `j` and `k`: the next line, the line before.
- Right and Left, or Tab: the next list, the list before.
- Enter: leaves the screen and lists, in plain numbered lines, what
  can be done with the chosen line. A change asks its usual question
  there, the word `yes` for a radio's device included.
- `r` reads the list again. `s` scans for Bluetooth devices.
  `:` takes any patchy word. `?` lists the keys. `q` leaves.

It uses Python's own curses, so nothing is installed. Where it cannot
start (no terminal, a terminal that cannot place text, or one smaller
than 40 by 10), it says why and the line menu opens in its place.

## Radio devices

Sound sent to a radio's sound card can go on the air. So a radio's
device is shown and marked `A radio's.` in every list, and:

- choosing it, changing its level, muting it, moving a program to it,
  changing its card's profile, or patching into it asks for the word
  `yes`, typed at a terminal, each time;
- patchy never picks it as a default or a fallback.

A device is a radio's when one of its names holds a radio text.
`radio` and `usb audio codec` are built in. Add your own with
`patchy protect TEXT`, or a `radio TEXT` line in the settings file.
`patchy radios` shows what is marked. Check it before the first change
on a new machine.

## Settings

patchy needs no settings file. It looks for one in this order:

1. the file named by `PATCHY_CONF`;
2. `~/.config/patchy/patchy.conf`;
3. `patchy.conf` beside the patchy command.

One setting a line: a word, a space, its value. `#` starts a note.

| Word | Value |
| --- | --- |
| `radio` | A text that marks a radio's device. |
| `name` | `LONG NAME = SHORT NAME`, for a long device name. |
| `sound-server` | Another sound server for everything patchy does. |
| `listen-port` | The port to listen on. 5004 if not set. |
| `listen-output` | The output to play a stream on. |
| `listen-address` | This machine's address for the stream. |
| `listen-sender` | The SSH name of the machine that sends. |
| `send-source` | The source to send. |
| `send-server` | Another sound server to take the source from. |
| `remote-command` | How patchy is called on the other machine. |

`examples/patchy.conf.example` shows each one. The devices `patchy send`
knows by name are in a file named `targets` in the same places; see
`examples/targets.example`.

## Exit status

- 0: done, or it was already so.
- 1: failed, refused, or left as it was.
- 2: the command was not understood.

A line that starts `Fail:` goes to standard error. Everything else goes
to standard output, so the lists can be piped to `grep` and the like.

## Examples

```text
patchy outputs
patchy output Speaker --yes
patchy level 2 60
patchy move Music Headset
patchy link Mic to Headset
patchy scan 20
patchy pair 1
patchy devices | grep -c Connected
```

`examples/bluetooth-connect.sh` is a small script that scans, lists and
pairs with `bluetoothctl` alone, to copy and change.

## Files

- `patchy`: the command. It may be linked into a folder on the path.
- `lib/`: the Python side. Standard library only, Python 3.11 or later.
- `bin/`: the stream scripts, in plain sh. They run without Python,
  except for the check of a radio's device.

## Tests

```text
sh tests/run-on-windows.sh
```

Runs every test in two containers with no network. Nothing real is
called: `pactl`, `bluetoothctl`, `pw-link`, `ffmpeg`, `systemctl` and
`ssh` are stand-ins. `tests/repo/check_tracked.py` fails if a file
names a real machine, person or address.
