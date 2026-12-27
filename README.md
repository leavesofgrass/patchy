# patchy

A patch bay for sound and Bluetooth, in plain text, on Linux. Pick where
sound goes, patch one thing into another, find and pair Bluetooth
devices, and send sound from one machine to another, in short plain
lines. Built for a screen reader and a 40-cell Braille display. For
conferencing, amateur radio and music.

**Experimental.** This is one operator's station software, shared as it
is. It reads freely and asks before every change. A radio's sound card
is marked, and choosing it or changing its level needs the word yes,
typed at a terminal, each time.

## You need

- A Linux computer with Python 3.11 or later.
- Whichever of `pactl`, `pw-link` and `bluetoothctl` the machine has.
  patchy uses what is there and says what is missing.
- `ffmpeg` and `timeout`, only for sending and listening.

Nothing else is installed. It is plain sh and the Python standard
library.

## Start

Clone it anywhere and run it from its folder:

```sh
./patchy status
./patchy
```

The first prints everything in short, one fact a line. The second opens
the numbered menu. To have it on your path, link `patchy` into a folder
that is on it.

## What it is for

### A headset for a call

```sh
patchy scan
patchy pair headset
patchy output headset
patchy input headset
patchy profiles headset
```

`scan` looks for new Bluetooth devices and `pair` pairs, trusts and
connects one. A name can be part of a name, or a number from a list.
`profiles` shows the card's profiles, for when the microphone needs the
headset profile and `profile` picks one.

### A program on the wrong speaker

```sh
patchy programs
patchy move 2 speakers
```

### A radio's sound card, kept safe

```sh
patchy radios
patchy protect "USB Audio CODEC"
```

`radios` lists what is marked as a radio's. A marked device is never
picked by accident: any change to it asks for the word yes, and is
refused where nobody can type it.

### Patching one thing into another

```sh
patchy jacks
patchy links
patchy link microphone to recorder
patchy unlink microphone from recorder
```

The patch bay itself: every source and destination, what is patched to
what, and a patch made or taken out by name.

### Sound from one machine to another, or to a phone

On the machine that plays:

```sh
patchy listen play 60
```

On the machine that sends:

```sh
patchy send 192.0.2.10 5004 60
patchy send list
patchy send stop 192.0.2.10 5004
```

Both end by themselves when the minutes are up. A phone can play the
stream too: open `rtp://@:5004` in VLC. A short name for a place to send
to goes in a targets file; see the [examples](examples/).

### Inside a container

patchy runs inside a container, and sound gets out in two ways:

- **A stream.** `patchy send` inside, `patchy listen` outside. Where
  there is no systemd, patchy runs the sender directly.
- **The machine's sound socket.** Mount it into the container and name
  it with the `sound-server` setting. patchy inside then works on the
  machine's own outputs.

See [the guide](docs/guide.md) for both.

### Bluetooth that is not sound

```sh
patchy devices
patchy device keyboard
patchy connect keyboard
patchy forget keyboard
```

Keyboards, displays and the rest are listed beside headsets, in
alphabetical order.

## Three ways to use it

- **Words.** `patchy WORD`, one fact a line. `patchy help` lists every
  word, and `patchy help WORD` explains one.
- **The menu.** `patchy` alone: numbered choices, typed and entered.
- **The screen.** `patchy screen`: an optional full-screen view, one
  list at a time. It falls back to the menu where it cannot run.

## Good to know

- Tested so far: 136 tests against stand-ins for the sound and
  Bluetooth commands, in containers with no network. The reading words
  were also read on one real machine.
- Not yet tested: any change on a real machine, real pairing, a real
  stream, a real container with sound, a screen reader, a Braille
  display.
- Every line stays within 40 characters, the meaning first, words over
  symbols.
- Version 0.1.0-alpha.1. Linux only.

## Read more

- [The guide](docs/guide.md): every word, every setting.
- [The plan](docs/plan.md): what is built and what is open.
- [Research notes](docs/research/): the patch bay idea, text
  interfaces, uses, Bluetooth.
- [Examples](examples/): a settings file, a targets file and a small
  Bluetooth connect script.

## Test it

```sh
sh tests/run-on-windows.sh
```

Two containers, no network, nothing real called. It needs Docker and
the images `python:3.11-slim-bookworm` and `debian:12-slim`.

## License

GNU General Public License, version 2 or later. See [LICENSE](LICENSE).
