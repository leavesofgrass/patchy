# patchy

A patch bay for sound and Bluetooth, in plain text. An old-school text
interface for connecting and routing audio devices, and for finding,
pairing and connecting Bluetooth devices of every kind. For
conferencing, amateur radio and music, on any Linux machine.

```text
patchy            the numbered menu
patchy outputs    where sound can go
patchy scan       look for Bluetooth devices
patchy help       every word
```

- One fact a line, the meaning first, 40 characters a line: made to be
  read by ear and on a Braille display.
- It reads freely and asks before every change.
- A radio's sound card is marked, and a change to it asks for the word
  yes, typed at a terminal, each time.
- Plain sh and the Python standard library. Nothing to install but
  what the machine's sound and Bluetooth already use.

Version 0.1.0-alpha.1. Linux only.

## Use it

Copy the folder anywhere and run `./patchy`, or link `patchy` into a
folder on your path. It needs Python 3.11 or later, and whichever of
`pactl`, `pw-link` and `bluetoothctl` the machine has. The stream words
also need `ffmpeg` and systemd's user services.

## Read more

- [The guide](docs/guide.md): every word and its options.
- [The plan](docs/plan.md): what was asked for, what is built, what is
  open.
- [Research notes](docs/research/): the patch bay idea, text
  interfaces, uses, Bluetooth.
- [Examples](examples/): a settings file, a targets file, and a small
  Bluetooth connect script.

## Test it

```text
sh tests/run-on-windows.sh
```

Two containers, no network, nothing real called.
