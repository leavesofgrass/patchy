# patchy: what three uses need from a routing tool

Researched Saturday, December 26, 2026. Nothing here was run on any machine.

## Summary

1. Build recipes on `pactl` modules. They outlive patchy and undo by number.
2. Save the old state before every change. Every recipe below needs that.
3. Any new route into a radio can transmit, through VOX or an already keyed PTT.
4. A per-program stream volume is remembered, so radio level is not one number.
5. Calls: switch the headset profile, read the profile list from the card, never guess it.
6. Echo cancel is one module load, with four device names.
7. Radio: protect "USB Audio CODEC" and C-Media cards until the owner names them.
8. Music: latency and rate overrides are graph-wide and also hit a running modem.
9. MIDI ports are in the graph, and nothing links them automatically.
10. Most commands are documented. Few combinations are tested. Each is marked.

## What the wiki already covers

1. Which radio programs open ALSA directly, and which use the sound server.
2. Loopbacks, virtual sinks, lasting drop-in files, stable device names.
3. Five guards that keep speech off a radio, and command-line levels.
4. USB radios and interfaces, PipeWire versions by system, mixers by ear.
5. Remote audio by RTP, Opus, ROC and others, with delays and limits.

The two notes, under `D:/star/wiki/concepts`:

- Radio Sound on Linux — Devices, Routing and Remote Audio
- Sound Routing from the Command Line — PipeWire, WirePlumber, PulseAudio and ALSA

Those are not repeated here.

## Marks

- "Documented" means a page says it. The address follows.
- "Not verified" means inferred, secondhand, or untried.

Placeholders in capitals (CARD, MIC, SPEAKER, RADIO_OUT, RADIO_IN, ID)
are node names, card names or stream numbers read from the machine.

## Shared mechanics for all recipes

- `pactl load-module` prints a number. `pactl unload-module NUMBER` undoes it.
  Documented: https://docs.pipewire.org/page_pulse_module_null_sink.html
  and the wiki's routing note.
- Before loading, check `pactl list short modules`, so nothing loads twice.
  Not verified.
- Give every patchy device a `patchy_` name. patchy can then find its own
  work after a restart of patchy. Not verified.
- Modules vanish when the sound server restarts.
  Documented in the wiki's routing note.
- `pw-loopback` needs patchy to keep its process id and stop only that one.
- To move a program, use `pactl move-sink-input ID SINK` (playback) or
  `pactl move-source-output ID SOURCE` (recording).
  Documented: https://man.archlinux.org/man/pactl.1.en
- A hand-made `pw-link` adds a path. It does not remove the old one.
  Not verified.
- `pw-link -P` makes a passive link, which does not keep devices awake.
  Documented: https://docs.pipewire.org/page_man_pw-link_1.html

## Conferencing

### Facts to build on

- WirePlumber switches a headset to HSP/HFP when a program starts recording.
  The setting is `bluetooth.autoswitch-to-headset-profile`, on by default.
  Documented:
  https://pipewire.pages.freedesktop.org/wireplumber/daemon/configuration/settings.html
- `wpctl settings` lists and changes such settings (WirePlumber 0.5).
  Documented, same page. The exact words to set one are not verified.
- mSBC (wideband headset speech) is on by default, subject to device quirks.
  Setting `bluez5.enable-msbc`. Documented:
  https://pipewire.pages.freedesktop.org/wireplumber/daemon/configuration/bluetooth.html
- HSP roles are not enabled by default. HFP is. Documented, same page.
- Profile names are usually `a2dp-sink`, `headset-head-unit`, and
  `headset-head-unit-cvsd`. Not verified. The source builds them from a base
  name plus codec:
  https://github.com/PipeWire/pipewire/blob/master/spa/plugins/bluez5/bluez5-device.c
- So patchy should offer only what `pactl -f json list cards` reports.
- Default devices: `pactl set-default-sink SPEAKER` and
  `pactl set-default-source MIC`. `@NONE@` clears a chosen default source.
  Documented: https://man.archlinux.org/man/pactl.1.en
- One program at start: `PIPEWIRE_NODE=NAME program` pins a native PipeWire
  stream. Documented: https://man.archlinux.org/man/pipewire.1.en
- For PulseAudio programs, `PULSE_SINK` and `PULSE_SOURCE` do this.
  Not verified.
- Mute, in three places. Documented: https://man.archlinux.org/man/pactl.1.en
  - The mic: `pactl set-source-mute MIC 1`, read with `get-source-mute`.
  - One program's recording: `pactl set-source-output-mute ID 1`.
  - One program's playback: `pactl set-sink-input-mute ID 1`.
- A program's own mute button may not show in any of these. Not verified.

### Recipe: Call headset mode

```
pactl set-card-profile CARD headset-head-unit
```

- Undo: `pactl set-card-profile CARD OLD_PROFILE`.
- Risks: music on that headset drops to speech quality. Autoswitch may
  change it back. The sink and source names change, so read them again.
- Documented command: https://man.archlinux.org/man/pactl.1.en

### Recipe: Cancel speaker echo

```
pactl load-module module-echo-cancel source_name=patchy_ec_mic sink_name=patchy_ec_spk source_master=MIC sink_master=SPEAKER
pactl set-default-source patchy_ec_mic
pactl set-default-sink patchy_ec_spk
```

- Arguments documented:
  https://docs.pipewire.org/page_pulse_module_echo_cancel.html
- This exact line is not verified.
- The native module uses WebRTC by default and has `monitor.mode`, which
  listens to the default sink instead of adding one. Documented:
  https://docs.pipewire.org/page_module_echo_cancel.html
- Undo: restore both old defaults, then unload the module.
- Risks: only sound played to `patchy_ec_spk` is cancelled. Adds delay and
  voice processing. Never offer it for a radio or an instrument.

### Recipe: Share program into call

```
pactl load-module module-null-sink sink_name=patchy_mix
pactl load-module module-loopback source=MIC sink=patchy_mix
pactl load-module module-loopback source=patchy_mix.monitor sink=SPEAKER
pactl load-module module-remap-source master=patchy_mix.monitor source_name=patchy_call_mic
pactl move-sink-input ID patchy_mix
```

- Then pick `patchy_call_mic` as the program's microphone.
- Line 3 lets the user hear what is shared.
- Arguments documented:
  https://docs.pipewire.org/page_pulse_module_loopback.html and
  https://docs.pipewire.org/page_pulse_module_remap_source.html
- The whole chain, and a monitor as remap master, are not verified.
- Undo: move the program back, then unload in reverse order.
- Risks: if the call's own playback is moved into the mix, the far end
  hears itself. A new sink may start at 40 percent (wiki note), so set it.

### Recipe: Hear my own mic

```
pactl load-module module-loopback source=MIC sink=HEADPHONES latency_msec=20
```

- Undo: unload the module.
- Risks: feedback howl on speakers. Bluetooth delay makes it hard to talk.
  Offer headphones only.
- Argument documented:
  https://docs.pipewire.org/page_pulse_module_loopback.html
- The 20 ms value is not verified.

### Recipe: Mute my mic

```
pactl set-source-mute MIC toggle
pactl get-source-mute MIC
```

- Undo: toggle again.
- Risk: it mutes the mic for every program. Say the resulting state in words.
- Documented: https://man.archlinux.org/man/pactl.1.en

## Amateur radio

### Facts to build on

- The PCM2901 is a 16-bit stereo USB codec. Capture 8 to 48 kHz, playback
  32, 44.1 or 48 kHz. Documented: https://www.ti.com/product/PCM2901
- An IC-7300 has been reported as USB ID 08bb:2901, which is that chip.
  Not verified (a user's listing):
  https://gist.github.com/peteonrails/f15c82f38c206decb3bf5dda86f0cf17
- Its node names carry "USB_Audio_CODEC", and the ending follows the
  profile. Not verified. The name does not say which radio it is.
  So patchy should let the owner label each one.
- Stream volume and mute are remembered per program
  (`stream.restore-props`). Documented:
  https://pipewire.pages.freedesktop.org/wireplumber/daemon/configuration/settings.html
- So the transmit level is the program's stream volume and the sink volume
  and the radio's own menu. patchy should show the first two together.
- Why fixed levels matter: ALC was set against them. Sources differ on the
  number. One interface maker starts playback near 80 percent and avoids
  100. Documented: https://digirig.net/setting-audio-levels-for-digital-modes/
  patchy should save and restore levels, and not choose them.
- Keying, as far as patchy should name it: VOX, CAT, serial RTS or DTR,
  CM108 GPIO. Direwolf has serial, GPIO, CM108 and Hamlib methods.
  Documented: https://github.com/wb2osz/direwolf/blob/master/src/ptt.c
- AIOC keys on DTR=1 with RTS=0, or by `PTT CM108`. Documented:
  https://github.com/skuep/AIOC
- patchy should never open a serial or hidraw port. It can only say
  "keying: not controlled by patchy". VOX is the case where routing alone
  transmits.

### Program device names

- Direwolf takes ALSA names, `stdin`, or `UDP:7355`. Documented:
  https://github.com/wb2osz/direwolf/blob/master/conf/generic.conf
- A Direwolf that opens `hw:` or `plughw:` does not appear as a stream, and
  its card may vanish from the graph while it runs. Not verified.
  patchy should say "in use outside PipeWire" rather than "missing".
- fldigi with PulseAudio and WSJT-X through Qt appear as streams patchy can
  list and move. Not verified for their names in the graph.
- AllStarLink nodes: see the wiki note. patchy should list and never change.

### Bluetooth on radios

- TH-D75: SPP for TNC, KISS and CAT data, and HSP for headset audio.
  Not verified (third-party page):
  https://swiftraccoon.github.io/kenwood/src/kenwood_thd75/types/bluetooth.rs.html
- A radio that expects a headset would need the PC to act as one. That
  likely means enabling an HSP role, which is off by default. Not verified.
- Serial link: `rfcomm bind 0 ADDRESS CHANNEL`, then `rfcomm release 0`.
  The tool ships in `bluez-deprecated-tools` on Arch. Documented:
  https://man.archlinux.org/man/rfcomm.1.en
- patchy should label the two apart: "serial link (data)" and
  "headset link (audio)".

### Words for the menu

These are suggestions, not verified against any operator survey.

- Receive audio: from the radio.
- Transmit audio: to the radio.
- Monitor: receive audio copied to a speaker.
- Sidetone: your own sound while sending. For a mic, say "hear my own mic".
- PTT: shown, never operated.
- Level: a percent, with "saved" and "changed since saved".

### Recipe: Hear receive audio

```
pactl load-module module-loopback source=RADIO_IN sink=SPEAKER latency_msec=50 source_dont_move=true sink_dont_move=true
```

- Undo: unload the module.
- Risks: if SPEAKER is wrong or is a radio, audio goes to a transmitter.
  Check the name and read back where it went.
- Arguments documented:
  https://docs.pipewire.org/page_pulse_module_loopback.html

### Recipe: Modem cable to radio

```
pactl load-module module-null-sink sink_name=patchy_tx
pactl load-module module-null-sink sink_name=patchy_rx
pactl load-module module-loopback source=patchy_tx.monitor sink=RADIO_OUT sink_dont_move=true
pactl load-module module-loopback source=RADIO_IN sink=patchy_rx
```

- The modem plays to `patchy_tx` and records `patchy_rx.monitor`.
- Undo: unload all four, newest first.
- Risks: anything moved into `patchy_tx` reaches the radio. Mark it
  protected too. Set its level on purpose. Lines 3 and 4 need the typed yes.
- Not verified as a chain.
- For a modem that can use the card directly, offer no cable at all.

### Recipe: Save or restore radio levels

```
pactl get-sink-volume RADIO_OUT
pactl set-sink-volume RADIO_OUT SAVED%
```

- Also record each stream's volume into that sink.
- Undo: restore the values read just before the restore.
- Risk: restoring during a transmission changes drive at once.
- Documented: https://man.archlinux.org/man/pactl.1.en

### Recipe: Move system sounds off radio

```
pactl get-default-sink
pactl set-default-sink SPEAKER
```

- Then list streams on RADIO_OUT, and offer to move each one not known to be
  a modem.
- Undo: restore the old default, unless it was the radio. Say so if it was.
- Risks: a modem set to "default" moves with it. Moving a modem's stream
  stops its transmit audio. A lasting fix is the wiki note's priority rule.
- Documented: https://man.archlinux.org/man/pactl.1.en

### Recipe: Send receive audio away

- Use the ffmpeg or RTP commands in the wiki's radio note.
- Listen only. No return path to transmit.
- Undo: stop the sender patchy started.
- Risk: audio leaves the machine. Show the destination and ask.

## Music production

### Facts to build on

- `clock.force-quantum` and `clock.force-rate` are temporary, graph-wide,
  and 0 releases them. A forced rate takes effect at once. Documented:
  https://man.archlinux.org/man/pipewire.1.en
- Default quantum is 1024, minimum 32, default rate 48000. The allowed rate
  list is empty by default. Documented:
  https://docs.pipewire.org/page_man_pipewire_conf_5.html
- `PIPEWIRE_LATENCY` is a per-program suggestion. `PIPEWIRE_QUANTUM` forces.
  `PIPEWIRE_RATE` suggests a rate. Documented:
  https://man.archlinux.org/man/pipewire.1.en
  The `256/48000` value form is not verified.
- A node may force quantum or rate, and the last one to start wins.
  Documented: https://docs.pipewire.org/page_man_pipewire-props_7.html
- `pw-jack [-r NAME] [-v] COMMAND` runs a JACK program on PipeWire.
  Documented: https://docs.pipewire.org/page_man_pw-jack_1.html
- MIDI ports are in the graph and are not linked automatically. Documented:
  https://docs.pipewire.org/page_midi.html
- They often appear under `Midi-Bridge:`. Not verified.
- Route by device (`pactl move-sink-input`) for ordinary programs. Route by
  port (`pw-link`) for JACK programs, multichannel cards and MIDI.
- The Pro Audio profile changes node and port names. Not verified.
  Saved routes must be keyed to the profile.

### Recipe: Low latency on

```
pw-metadata -n settings 0 clock.force-quantum 256
```

- Undo: `pw-metadata -n settings 0 clock.force-quantum 0`.
  If it was already forced, put the old value back.
- Risks: dropouts on every stream, including a running data mode. More CPU.
- Setting documented: https://man.archlinux.org/man/pipewire.1.en

For one program only:

```
PIPEWIRE_LATENCY=256/48000 program
```

### Recipe: Pro audio profile

```
pactl set-card-profile CARD pro-audio
```

- Undo: `pactl set-card-profile CARD OLD_PROFILE`.
- Risks: programs lose their device. The default may jump to another card.
  A radio card in this profile gets a higher default priority (wiki note).
- Offer only if the card lists the profile.

### Recipe: Start program with JACK

```
pw-jack COMMAND
```

- Undo: close the program.
- Risk: patchy would be starting a program that may open a window or make
  sound at once. Say so first.
- Documented: https://docs.pipewire.org/page_man_pw-jack_1.html

### Recipe: Connect two ports

```
pw-link OUTPUT:PORT INPUT:PORT
```

- Undo: `pw-link -d OUTPUT:PORT INPUT:PORT`.
- Works for audio and MIDI. MIDI use of this command is not verified.
- Risks: feedback loops, full-level sound into speakers, or a port that
  belongs to a radio. A session manager may not remember the link.
- Documented: https://docs.pipewire.org/page_man_pw-link_1.html

### Recipe: Fix sample rate

```
pw-metadata -n settings 0 clock.force-rate 44100
```

- Undo: set it to 0, or to the old value.
- Risks: immediate switch under running streams, so expect a gap. Other
  streams get resampled. It may disturb a running modem.
- Documented: https://man.archlinux.org/man/pipewire.1.en

## Design points that fall out of this

- One state file: what patchy changed, the old value, the module number.
- "Undo last" is then one menu entry for every recipe.
- Show graph-wide overrides in the status line while they are on,
  for example "Latency forced, 256".
- A protected device applies to virtual sinks that lead to it, not only to
  the card.
- Recipes that touch a protected device should name it before the typed yes.

## Sources

Read or searched Saturday, December 26, 2026. Addresses are beside each claim.

- PipeWire manual and module pages, docs.pipewire.org
- WirePlumber settings and Bluetooth pages, pipewire.pages.freedesktop.org
- Arch manual pages: pactl, pipewire, rfcomm
- PipeWire and Direwolf source, AIOC README, on GitHub
- TI PCM2901 product page; Digirig levels article
- Third-party pages found by search, marked "not verified" above
- The two wiki notes named at the top

Could not be read: the Arch wiki's PipeWire page (bot check) and the
archived WSJT-X guide (fetch tool refused it).

## Open questions for the owner

1. Does hearing receive audio need the typed yes, or only routes toward a radio?
2. Should patchy refuse a graph-wide latency or rate change while a modem runs?
3. Should recipes last across sound server restarts, or end with them?
4. Which radios and interfaces are on the machines patchy will run on?
5. Is Bluetooth audio with a radio wanted, or only the serial data link?
6. May patchy start programs (JACK, per-program device), or only route them?
7. Should patchy be able to turn headset autoswitch off?
