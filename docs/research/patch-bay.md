# Patch bay: the idea and how to say it in plain words

Research note for patchy. Read on December 26, 2026.
Nothing was run. No sound or Bluetooth device was touched.

## Summary

1. A patch bay has a "normal": the route that works with no cord plugged in.
2. In patchy, "normal" can mean the default output and default input.
3. A "move" changes where a program plays. A "link" adds one more cable.
4. These differ, and patchy should use different words for them.
5. `pactl` moves streams. `pw-link` adds and removes single port links.
6. A `pw-link` link outlives the command, but not the devices it joins.
7. Debian 12 (PipeWire 0.3.65) lacks `pw-link -w`, `-t` and `pw-top -b`.
8. Lasting routes need a loopback, a config file, or a program that re-links.
9. Smallest verbs: sources, outputs, links, link, unlink, normal.
10. Show devices by name, not ports; hide left and right unless asked.

## How claims are marked

- "From source" means read in a manual or source file; the URL follows.
- "From the wiki" means read in the vault's earlier note, not rechecked.
- "Not verified" means not confirmed by anything read for this note.
- "Proposal" means a design suggestion, not a fact.
- Web pages were read through a tool that summarizes them.
  Check exact strings on a real machine before code depends on them.

## What the wiki already covers (five lines)

1. `pactl -f json` and `pw-dump` to read; `pactl` to change; never `wpctl status`.
2. Basic `pw-link` forms, `pw-loopback`, null sink, loopback and combine modules.
3. Drop-in files, WirePlumber 0.4 versus 0.5 rules, fallback when a target is gone.
4. Mixers (sam, wiremix, pulsemixer and others); no screen reader reports found.
5. Line style, a protected list for the radio's sound card, save and undo.

This note adds only the patch bay model, formats, and wording.

## 1. Hardware patch bays

- "Normal" is the default routing that works with no patch cords.
  From source: https://www.soundonsound.com/techniques/patchbays-modern-studio
- Full normalled: plugging into the output socket cuts the normal feed.
  Same source.
- Half-normalled: tapping the output keeps the normal feed (a copy).
  Plugging into the input socket replaces the normal feed.
  Same source.
- Open, or thru: no internal join. Nothing flows until you patch a cord.
  Same source.

### How this maps to patchy (proposal)

- Normal: new sound goes to the default output; recording uses the default input.
- "Listen also" is like a half-normal tap: keep the route, add a second one.
- "Move" is like breaking the normal: the old route goes, the new one starts.
- Open: a port with no default, such as a virtual output nobody listens to.
- "Back to normal" removes what was patched and returns streams to the default.
- The analogy is loose. In software, one output can feed many inputs.
  Not verified from a PipeWire page.

## 2. How JACK and PipeWire show ports and links

### pw-link

Command forms. From source: https://docs.pipewire.org/page_man_pw-link_1.html

```
pw-link -o [out-pattern]
pw-link -i [in-pattern]
pw-link -l
pw-link -lI
pw-link -lm
pw-link OUTPUT INPUT
pw-link -d OUTPUT INPUT
pw-link -d LINK-ID
```

- `-o` outputs, `-i` inputs, `-l` links, `-I` ids, `-v` more detail.
- `-m` keeps running and prints changes.
- `-L` linger, `-P` passive, `-p` extra properties as JSON.
- Same source.

Output format in 0.3.65.
From source: https://raw.githubusercontent.com/PipeWire/pipewire/0.3.65/src/tools/pw-link.c

- A port is `node.name:port.name`, one per line.
- Patterns are regular expressions matched against that whole name.
- With `-I`, the id is printed first, four wide.
- Under a port, a link line starts with `|->` (goes to) or `|<-` (comes from).
- With `-l` alone, ports with no link are not listed.
- In `-m` mode, lines start with `=` (present), `+` (added), `-` (removed).
- A monitored link reads `output -> input`.
- Linger is the default unless `-m` is used.
  So a link stays after `pw-link` exits.
- Failures print `failed to link ports:` or `failed to unlink ports:`
  plus the system's reason, and return a failure code.
- Linking what is already linked is reported as a failure.

The arrows are for people. patchy should never pass them to the display.

Shape, with made-up names (layout not verified by running):

```
music-player:output_FL
  |-> desk-speaker:playback_FL
```

The same file at 1.4.2 has the same prefixes, and adds `-w` (wait).
From source: https://raw.githubusercontent.com/PipeWire/pipewire/1.4.2/src/tools/pw-link.c

### pw-dump JSON

From source: https://raw.githubusercontent.com/PipeWire/pipewire/0.3.65/src/tools/pw-dump.c
and https://raw.githubusercontent.com/PipeWire/pipewire/1.4.2/src/tools/pw-dump.c

Every object has:

- `id`, `type`, `version`, `permissions`
- `info`, for kinds that have one

Node `info`:

- `n-input-ports`, `n-output-ports`, `max-input-ports`, `max-output-ports`
- `state`, `error`, `props`, `params`, `change-mask`

Port `info`:

- `direction`, `props`, `params`, `change-mask`

Link `info`:

- `output-node-id`, `output-port-id`
- `input-node-id`, `input-port-id`
- `state`, `error`, `format`, `props`, `change-mask`

`pw-dump` takes one optional filter: an id, serial, type text or name.
From source: the 0.3.65 file above.

Inside `props` (names from the properties manual):

- `node.name`, `node.description`, `media.class`, `target.object`
  From source: https://docs.pipewire.org/page_man_pipewire-props_7.html
- `port.name` is used by `pw-link` (0.3.65 source above).
- `object.serial` is a better target than a plain id (properties manual).

Not verified:

- That the output is one top-level JSON array.
- Exact `type` strings, such as `PipeWire:Interface:Node`.
- Exact `direction` values, and a port's `node.id` property.
- Exact `media.class` values, such as `Audio/Sink` or `Stream/Output/Audio`.

Proposal: capture one real `pw-dump` from each target system as test data.
Strip device serials and addresses before saving it.

### pw-cli

- `list-objects`, `info ID`, `destroy ID`, `load-module NAME`
- `create-link node-id port-id node-id port-id [properties]`
- From source: https://docs.pipewire.org/page_man_pw-cli_1.html

Proposal: patchy does not need `pw-cli`.

### pw-top

- Shows nodes with timing and errors, not a list of links.
- Followers are listed under their driver.
- From source: https://docs.pipewire.org/page_man_pw-top_1.html

### Graphical tools, and what to borrow

qpwgraph:

- Source ports are on a node's right edge; sink ports on the left.
- Port kinds are shown by color by default.
  From source: https://raw.githubusercontent.com/rncbc/qpwgraph/main/docs/qpwgraph-user_manual.md
- Color and position carry the meaning, so patchy must use words.

wiremix:

- Tabs: playback, recording, output, input, configuration.
- `c` or Enter opens a list to route something elsewhere. `d` sets default.
- Names come from nicknames or descriptions.
  From source: https://raw.githubusercontent.com/tsowell/wiremix/main/README.md
- Borrow: pick a thing, then pick where it goes.

Helvum: a graphical PipeWire patchbay. Its page was blocked; not verified.

Catia: a JACK patchbay.
From source: https://kx.studio/Applications:Catia

Carla: has a patchbay view. Not verified.

### JACK command line

`jack_lsp`:

- One `client:port` per line.
- `-c` lists connections, each indented three spaces under its port.
- `-t` type, `-p` flags, `-A` aliases.
- From source: https://raw.githubusercontent.com/jackaudio/jack-example-tools/main/tools/lsp.c

`jack_connect port1 port2` and `jack_disconnect port1 port2`:

- Either order works.
- Exit 0 worked, 1 failed (also "already connected" or "not connected").
- From source: https://raw.githubusercontent.com/jackaudio/jack-example-tools/main/tools/connect.c

`pw-jack COMMAND` runs a JACK program on PipeWire.
From source: https://docs.pipewire.org/page_man_pw-jack_1.html

Proposal: do not require JACK tools. `pw-link` covers the same work.

### Versions: what Debian 12 lacks

Debian 12 has PipeWire 0.3.65 and WirePlumber 0.4.13. From the wiki.

Added later, per the PipeWire NEWS file.
From source: https://raw.githubusercontent.com/PipeWire/pipewire/1.6.2/NEWS

- 0.3.79: `pw-top` batch mode (`-b`).
- 1.1.81: `pw-link --wait` (`-w`).
- 1.3.81: `pw-cli unload-module`.
- 1.5.81: `pw-link -t` (port latency), `pw-dump` raw and SPA JSON output.

Present already in 0.3.65 (source files above):

- `pw-link -o -i -l -m -I -v -L -P -p -d`
- `pw-dump -m -N`, with the same node, port and link keys as 1.4.2

Also: `wpctl list` needs WirePlumber 0.5.15. From the wiki.

## 3. Persistence

### What vanishes

- A link joins two ports. If a node goes away, its ports and links go too.
  Not verified from a manual; it is how the graph model implies.
- `-L` (linger) means the link outlives the program that made it.
  It does not mean the link returns when a device comes back.
  Linger: from source, https://docs.pipewire.org/page_man_pipewire-props_7.html
  The "does not return" part is not verified.
- Whether links survive a server restart: assume not. Not verified.

### How WirePlumber picks a route

From source: https://pipewire.pages.freedesktop.org/wireplumber/policies/linking.html
(This is development documentation; 0.4.13 may differ.)

1. A stream's `target.object`, if set and usable.
2. Else the configured default device for that kind.
3. Else the device with the highest session priority.
4. Else no link, and the program gets an error.

Settings, all on by default.
From source: https://pipewire.pages.freedesktop.org/wireplumber/daemon/configuration/settings.html

- `stream.restore-default-targets`: remembers default devices.
- `stream.restore-target`: remembers where you moved a program.
- `linking.follow-default-target`
- `linking.allow-moving-streams`

Not verified:

- Whether WirePlumber ever removes or changes a link made by `pw-link`.
- Whether a `pw-link` link is remembered. Assume it is not.

### Trap to test early

- `pw-link` adds a cable. It does not unplug the old one.
- So linking a player to a headset may leave the speaker playing too.
  Not verified by running; test this first.
- To move a program, use `pactl move-sink-input` instead.

### Moving and defaults (the "normal")

From source: https://manpages.debian.org/bookworm/pulseaudio-utils/pactl.1.en.html

```
pactl list short sinks
pactl list short sink-inputs
pactl set-default-sink SINK
pactl set-default-source SOURCE
pactl move-sink-input ID SINK
pactl move-source-output ID SOURCE
```

### Lasting routes

Null sink, a virtual output.
From source: https://docs.pipewire.org/page_pulse_module_null_sink.html

```
pactl load-module module-null-sink sink_name=patch_mix
```

Loopback module, source to sink.
From source: https://docs.pipewire.org/page_pulse_module_loopback.html

```
pactl load-module module-loopback source=SOURCE sink=SINK
```

Remove either with the number printed at load time.
From source: the pactl manual above.

```
pactl unload-module NUMBER
```

At every server start, in a `pipewire-pulse.conf.d` file.
From source: https://docs.pipewire.org/page_man_pipewire-pulse_conf_5.html

```
pulse.cmd = [
  { cmd = "load-module" args = "module-null-sink sink_name=patch_mix" }
]
```

`pw-loopback`, a route that lasts while the command runs.
From source: https://docs.pipewire.org/page_man_pw-loopback_1.html

```
pw-loopback -C SOURCE -P SINK
```

qpwgraph patchbay files.
From source: https://raw.githubusercontent.com/rncbc/qpwgraph/main/docs/qpwgraph_patchbay-user_manual.md

- Saves connections and restores them when the file is loaded.
- "Activated" restores its connections; "Exclusive" removes all others.
- "Auto Pin" adds hand-made links to the file.

Start it with a file.
From source: https://raw.githubusercontent.com/rncbc/qpwgraph/main/src/man1/qpwgraph.1

```
qpwgraph -a -m FILE
```

It is a graphical program. patchy should not depend on it.
The file format and headless use are not verified.

### Proposal for patchy

- Stage 1: links and moves are "for now". Say so when making one.
- Stage 2: `save` writes routes by `node.name` and port name, never by id.
- `restore` reapplies them on demand. No background service at first.
- Use a module or `pw-loopback` only when the owner asks for a lasting cable.
- Remember each module number, so patchy removes only its own.
- Keep the wiki's protected list: refuse links into the radio's sound card.

## 4. Plain words for a text patch bay (proposal)

### Smallest set

- `sources`: things that make sound (microphones, programs).
- `outputs`: places sound can go (speakers, headsets, recorders).
- `links`: what is connected now.
- `link A to B`: add a cable.
- `unlink A from B`: take that cable out.
- `move A to B`: A plays only on B.
- `normal`: show the defaults; `normal B` sets the default output.

"Outputs" is shorter than "destinations" and easier on 40 cells.
Accept `destinations` as another spelling.

`move` is needed because `link` alone does not replace a route.

### Rules for each line

- State or result comes first: "Linked", "Fail", "Normal".
- Words only. No arrows, stars or colors.
- One fact per line, one link per line.
- A stereo pair is one line. Name a side only if the sides differ.
- Numbers in the menu are only for this listing; re-read before acting.
- Shorten long names, keeping the part that tells devices apart.

### Sample lines

All names are made up. Each line is 40 characters or fewer.

```
Source 1: USB Mic, normal
Source 2: Music Player, playing
Output 1: Desk Speaker, normal
Output 2: Blue Headset
Link 1: Music Player to Desk Speaker
No links yet. Type link to add one.
Linked: USB Mic to Blue Headset
Unlinked: USB Mic from Blue Headset
Moved: Music Player to Blue Headset
Also plays on: Desk Speaker
Normal output is now Blue Headset
Already linked. Nothing changed.
No such link. Nothing changed.
Fail: Blue Headset not found
Warning: mic to speaker can feed back
Refused: Radio is protected
Lost: Blue Headset went away
This link ends if a device unplugs
```

### Sample menu

```
1 Sources
2 Outputs
3 Links
4 Link a source to an output
5 Unlink
6 Move a program
7 Normal (defaults)
0 Quit
```

## Sources

- https://www.soundonsound.com/techniques/patchbays-modern-studio
- https://docs.pipewire.org/page_man_pw-link_1.html
- https://docs.pipewire.org/page_man_pw-cli_1.html
- https://docs.pipewire.org/page_man_pw-top_1.html
- https://docs.pipewire.org/page_man_pw-loopback_1.html
- https://docs.pipewire.org/page_man_pw-jack_1.html
- https://docs.pipewire.org/page_man_pipewire-props_7.html
- https://docs.pipewire.org/page_man_pipewire-pulse_conf_5.html
- https://docs.pipewire.org/page_pulse_module_null_sink.html
- https://docs.pipewire.org/page_pulse_module_loopback.html
- https://raw.githubusercontent.com/PipeWire/pipewire/0.3.65/src/tools/pw-link.c
- https://raw.githubusercontent.com/PipeWire/pipewire/1.4.2/src/tools/pw-link.c
- https://raw.githubusercontent.com/PipeWire/pipewire/0.3.65/src/tools/pw-dump.c
- https://raw.githubusercontent.com/PipeWire/pipewire/1.4.2/src/tools/pw-dump.c
- https://raw.githubusercontent.com/PipeWire/pipewire/1.6.2/NEWS (first part only)
- https://pipewire.pages.freedesktop.org/wireplumber/policies/linking.html
- https://pipewire.pages.freedesktop.org/wireplumber/daemon/configuration/settings.html
- https://manpages.debian.org/bookworm/pulseaudio-utils/pactl.1.en.html
- https://raw.githubusercontent.com/rncbc/qpwgraph/main/docs/qpwgraph-user_manual.md
- https://raw.githubusercontent.com/rncbc/qpwgraph/main/docs/qpwgraph_patchbay-user_manual.md
- https://raw.githubusercontent.com/rncbc/qpwgraph/main/src/man1/qpwgraph.1
- https://raw.githubusercontent.com/tsowell/wiremix/main/README.md
- https://raw.githubusercontent.com/jackaudio/jack-example-tools/main/tools/lsp.c
- https://raw.githubusercontent.com/jackaudio/jack-example-tools/main/tools/connect.c
- https://kx.studio/Applications:Catia

## Open questions for the owner

1. Should `link` add a second route, or replace the old one by default?
2. Is "normal" a good word for you, or do you prefer "default"?
3. "Outputs" or "destinations" in the menu?
4. Do you ever need left and right separately, or always pairs?
5. Should routes be saved and restored in the first version?
6. Should a protected radio output be refused always, or after a typed yes?
7. Which system should patchy work on first: Debian 12, Debian 13 or Arch?
8. May one test on a real machine check whether `link` doubles the sound?
