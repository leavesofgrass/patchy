# Bluetooth research for patchy

Written December 26, 2026. Reading only. Nothing was run on any device.

## Summary

1. One-shot `bluetoothctl` never registers a pairing agent.
2. Exit codes are useful only without `--timeout`.
3. From 5.87, `connect` to an unknown device can hang.
4. The disconnect success text changed after 5.66.
5. A scan or agent dies when its D-Bus client exits.
6. So `busctl` cannot scan or be an agent.
7. With stdlib only, pairing needs a `bluetoothctl` session on a pty.
8. Judge success by reading state, not by messages.
9. Give every call a time limit in Python.
10. `doctor` can be fully read-only and needs no root.

## What the wiki already covers

Note: "Bluetooth from the Command Line" in the owner's wiki (Dec. 25).

- Versions, one-shot commands, the two traps (agent, timeout), D-Bus objects.
- Agent capabilities, `bt-agent`, trust, reconnect defaults, `main.conf`.
- WirePlumber seat rule over SSH, profiles, codecs, delay, clipped speech.
- BRLTTY and the Mantis Q40, pairing steps, Debian HID package gap.
- KISS radios, `rfcomm`, terminal managers. It advises D-Bus over text.

Below is only what is new or corrects detail.

## Sources used below

Short names for the URLs.

- MAIN66: https://raw.githubusercontent.com/bluez/bluez/5.66/client/main.c
- MAIN88: https://raw.githubusercontent.com/bluez/bluez/5.88/client/main.c
- SHELL66: https://raw.githubusercontent.com/bluez/bluez/5.66/src/shared/shell.c
- SHELL88: https://raw.githubusercontent.com/bluez/bluez/5.88/src/shared/shell.c
- AGENT66: https://raw.githubusercontent.com/bluez/bluez/5.66/client/agent.c

"Source" means from the source or manual. "Inferred" means my reading
of source, not tested.

## 1. Driving bluetoothctl

### One-shot use

- `bluetoothctl show`, `devices`, `info`, `pair`, `trust`, `connect`,
  `disconnect`, `remove` work as arguments. Source: MAIN66.
- Without `--timeout`, a command quits when its reply arrives,
  with success or failure. Source: SHELL66.
- With `--timeout N`, the quit call is ignored. The program runs N seconds
  and ends the main loop. Source: SHELL66, SHELL88.
- So use `--timeout` only for `scan on`.
  Elsewhere use a Python `subprocess` timeout.

### Exit code traps

- `devices` with no controller exits success and lists nothing.
  Source: MAIN66, `cmd_devices`. Run `show` first.
- If `bluetoothd` is not running, the client waits for it.
  A one-shot call may then never return. Inferred from MAIN66.
- From 5.87, `connect` to an unknown address prints "not available",
  then wants to ask "Scan and connect (yes,no):".
  One-shot mode drops the prompt and does not quit. It hangs.
  Inferred from MAIN88, SHELL88, and the 5.87 files:
  https://raw.githubusercontent.com/bluez/bluez/5.87/client/main.c
- On 5.66 the same case prints "not available" and fails. Source: MAIN66.

### Strings to match

`ADDR` stands for AA:BB:CC:DD:EE:FF. Source: MAIN66 and MAIN88.

Pair:

- `Attempting to pair with ADDR`
- `Pairing successful`
- `Failed to pair: org.bluez.Error.NAME`
- `Failed to pair` (the request could not be sent)
- 5.88 only, already paired: `Device ADDR is already paired, connecting
  instead, remove it first to pair it again`. It then connects.

Trust:

- `Changing ADDR trust succeeded`
- `Failed to set ADDR trust: org.bluez.Error.NAME`

Connect:

- `Attempting to connect to ADDR`
- `Connection successful`
- `Failed to connect: org.bluez.Error.NAME DETAIL`

Disconnect:

- `Attempting to disconnect from ADDR`
- 5.66: `Successful disconnected`
- 5.82 to 5.88: `Disconnection successful`
  (https://raw.githubusercontent.com/bluez/bluez/5.82/client/main.c)
- `Failed to disconnect: org.bluez.Error.NAME`

Remove:

- `Device has been removed`
- `Failed to remove device: org.bluez.Error.NAME`

General:

- `Device ADDR not available`
- `No default controller available`
- `Discovery started`
- `Failed to start discovery: org.bluez.Error.NAME`

### Connect error details

`DETAIL` is a code word. Source:
https://raw.githubusercontent.com/bluez/bluez/5.88/src/error.h

- `br-connection-page-timeout`: no answer. Meaning inferred: off or far.
- `br-connection-key-missing`, `le-connection-key-missing`:
  stale pairing, inferred. In 5.82 and 5.88, not in 5.66.
- `br-connection-profile-unavailable`: often no sound server.
  The wiki covers this.

### Listing and info

- Each device line is `Device ADDR ALIAS`. Source: MAIN66.
- Lines are split by spaces. The alias may contain spaces.
  Split at most twice.
- `[NEW]`, `[CHG]`, `[DEL]` tags carry color escape codes. Source: MAIN66.
  Strip escapes before matching.
- `info` prints tab-indented `Paired:`, `Bonded:`, `Trusted:`,
  `Blocked:`, `Connected:` with yes or no, then UUIDs, RSSI,
  and `Battery Percentage:`. Source: MAIN66.
- Battery is printed as hex then decimal, like `0x50 (80)`. Source:
  https://raw.githubusercontent.com/bluez/bluez/5.88/client/print.c
- Filters `devices Paired|Bonded|Trusted|Connected` arrived in 5.65.
  5.64 still has `paired-devices`. Source: the `client/main.c` of tags
  5.64 and 5.65 on the same GitHub path.

### Aging of found devices

- `TemporaryTimeout` defaults to 30 seconds. 0 keeps them forever.
  Source: https://raw.githubusercontent.com/bluez/bluez/5.88/src/main.conf
- So pick-from-a-list is a race after the scan ends.
- Best: keep one session open for scan, list, pick, and pair.

### The agent without a terminal

- The client registers its agent only when not in one-shot mode.
  This also makes `--agent` useless there. Source: MAIN66, SHELL88.
- One-shot mode also ignores all yes/no, PIN and passkey prompts.
  Source: SHELL88, `bt_shell_prompt_input`.
- 5.88 has `auto:CAPABILITY`, which answers yes by itself.
  It warns that it is not secure and is for tests. Do not use it.
  Source:
  https://raw.githubusercontent.com/bluez/bluez/5.88/client/agent.c

For a stdlib tool: run `bluetoothctl` with no arguments on a `pty`.
Send commands and read replies. Not tested.

- The session may auto-register an agent. To change capability,
  send `agent off`, then `agent KeyboardDisplay`, then `default-agent`.
  "Agent is already registered" means you skipped `agent off`.
  Source: AGENT66.

Prompts to watch for, from AGENT66:

- `Confirm passkey 000000 (yes/no):`
- `Accept pairing (yes/no):`
- `Authorize service UUID (yes/no):`
- `Enter PIN code:`
- `Enter passkey (number in 0-999999):`
- `[agent] Passkey:` and `[agent] PIN code:`
  These are codes to type on the other device.
- `Request canceled`

Never answer yes unless the owner typed it.

### 5.66 against 5.8x

- Disconnect text differs (above).
- 5.88 `pair` connects a paired device instead of failing.
- 5.87 and later: the `connect` hang (above).
- 5.82 and later add bearer and single-profile commands (wiki).
- Match by the `org.bluez.Error` name or the state, not whole sentences.

### busctl or dbus-send instead

Good for:

- Reading all state as JSON with `GetManagedObjects`.
- Setting `Trusted`, `Powered`, `Discoverable`.
- `Connect`, `Disconnect`, `RemoveDevice`. These return real errors.

Not possible:

- Scanning. BlueZ ends a client's discovery when it leaves the bus.
  `busctl` leaves at once. Source:
  https://raw.githubusercontent.com/bluez/bluez/5.88/src/adapter.c
  (`discovery_disconnect`).
- Being an agent. It cannot serve an object. The agent is also tied
  to its client. Source:
  https://raw.githubusercontent.com/bluez/bluez/5.88/src/agent.c

`Pair` uses the caller's agent, else the default agent,
else it fails. Source:
https://raw.githubusercontent.com/bluez/bluez/5.82/doc/org.bluez.Device.rst

Python's standard library has no D-Bus client (not verified by a doc
quote; general knowledge).

Recommendation:

- Read state with `busctl --json=short`. It is typed and stable.
- Do scan and pairing in one `bluetoothctl` pty session.
- Fall back to `info` text if `busctl` is missing.
- If `python3-dbus` is ever allowed, D-Bus alone is cleaner (wiki).

## 2. Why devices are fickle

Each item: what to check, then what to say.

### Powered off or rfkill

- No root needed: read `/sys/class/rfkill/rfkill*/`. Source:
  https://raw.githubusercontent.com/torvalds/linux/master/Documentation/ABI/stable/sysfs-class-rfkill
- `type` is `bluetooth`. `soft` 1 is a software block.
  `hard` 1 is a switch or firmware block.
- No bluetooth entry: no controller is seen. Inferred.
- `bluetoothctl show` gives `Powered: yes` or `no`.

### Not discoverable

- A device is found only in its pairing mode (general knowledge).
- Our side: `Discoverable` times out, 180 seconds by default. Source:
  https://raw.githubusercontent.com/bluez/bluez/5.82/doc/org.bluez.Adapter.rst
- `Pairable` affects incoming pairing only. Same source.

### "Wait to be found" window

In one pty session:

1. `agent` of the chosen capability, `default-agent`.
2. `pairable on`, `discoverable on`.
3. Speak each prompt. Wait for a typed answer.
4. On success, `trust` it.
5. On any exit, `discoverable off`.

The agent must stay alive for the whole window.

### Stale pairing on one side

- Signs: paired here, but connect fails with key-missing or
  authentication errors. Inferred.
- Cure: remove here, clear on the device, pair again.
- `remove` deletes the bond and cached data. Source: Adapter doc above.
- patchy must ask before `remove`.

### Paired against Bonded

- Paired: keys exchanged. Bonded: keys stored. Source: Device doc.
- Paired but not bonded may not survive a restart. Inferred.
- HID over classic is refused unless bonded
  (`ClassicBondedOnly=true` by default). Source:
  https://raw.githubusercontent.com/bluez/bluez/5.88/profiles/input/input.conf

### LE, classic, random addresses

- `info` shows `(public)` or `(random)` after the address. Source: MAIN66.
- An LE device using privacy may change address until paired.
  Source: Device doc.
- So remember a device only after pairing.
- One product may show two entries, classic and LE. Not verified.
- Dual-mode `Connect` picks one bearer: bonded first, else last seen.
  Source: Device doc (5.82).

### Connected somewhere else

- There is no property for this. Not verified that any check can see it.
- Say it only as a possibility after a page timeout.
- Multipoint headsets hold two hosts; many devices hold one.
  General knowledge, not verified per model.

### Auto-reconnect

- The default retry list is HSP, HFP and A2DP only, after a link loss.
  Source: `main.conf` above.
- A keyboard or display normally reconnects from its own side.
  Trust lets it in. Inferred.
- `Blocked: yes` rejects all incoming connections. Source: Device doc.

### Connected but no sound

- `Connect` succeeds if at least one profile connected. Source: Device doc.
- So check `pactl list cards short` for `bluez_card.`,
  then `pactl list sinks short` for `bluez_output.`.
- The card can appear seconds after connect. Not verified.
  Poll up to 10 seconds (my choice).
- Profile off or wrong: `pactl list cards` shows the active one.

### A2DP to HFP switching

- WirePlumber 0.5 setting:
  `bluetooth.autoswitch-to-headset-profile`, default true. Source:
  https://raw.githubusercontent.com/PipeWire/wireplumber/0.5.8/src/config/wireplumber.conf
- WirePlumber 0.4 setting: `["media-role.use-headset-profile"]`,
  default true, in `policy.lua.d/10-default-policy.lua`. Source:
  https://raw.githubusercontent.com/PipeWire/wireplumber/0.4.13/src/config/policy.lua.d/10-default-policy.lua
  This is new against the wiki.
- 0.5 also has a per-device `bluetooth.disable-autoswitch`. Which
  release added it is not verified. Source:
  https://pipewire.pages.freedesktop.org/wireplumber/daemon/configuration/bluetooth.html

### Battery

- `org.bluez.Battery1`, property `Percentage`, optional `Source`.
  Source:
  https://raw.githubusercontent.com/bluez/bluez/5.82/doc/org.bluez.Battery.rst
- Many devices report none. Say nothing, or "battery unknown".

### Keyboards and passkeys

- `DisplayPasskey`: type six digits on the keyboard. It reports how many
  are entered. `DisplayPinCode` is the older form. Source:
  https://raw.githubusercontent.com/bluez/bluez/5.82/doc/org.bluez.Agent.rst
- Press Enter after the code (general knowledge).
- Needs a capability with a display, not NoInputNoOutput.
- Print the digits spaced, so speech reads them one by one.

### Braille displays

- Wiki: the Mantis Q40 uses Bluetooth HID, not rfcomm.
  BRLTTY needs HID support built in.
- So do not offer `rfcomm` for it.
- Whether it is classic or LE HID is not verified.
- Needs: paired, bonded, trusted, connected, then BRLTTY pointed at it.
- patchy should not restart BRLTTY without asking. The owner may be
  reading through it.
- Never remove or disconnect a connected display without a typed yes,
  with the warning printed first.

## 3. Doctor

`patchy bluetooth doctor NAME`. All read-only. Stop at the first
blocking failure. Give every command a 10 second limit.

Start each result line with Pass, Fail, or Warning.

### 1. Service

- Command: `systemctl is-active bluetooth`
- Good: `active`. Bad: anything else.
- Say: "Bluetooth service is off."
- Say: "Start it: systemctl start bluetooth"

### 2. Radio block

- Command: read `/sys/class/rfkill/rfkill*/type`, `soft`, `hard`
- Good: a bluetooth entry, both 0.
- Bad, soft 1. Say: "Unblock: rfkill unblock bluetooth"
- Bad, hard 1. Say: "Blocked by a switch or firmware."
- Bad, no entry. Say: "No Bluetooth radio found."

### 3. Adapter

- Command: `bluetoothctl show`
- Good: `Powered: yes`.
- Bad. Say: "Adapter is off. Try: power on"
- "No default controller": "No Bluetooth radio found."

### 4. Name lookup

- Command: `bluetoothctl devices`
- Good: exactly one alias matches.
- None. Say: "Not known. Scan in pairing mode."
- Several. Say: "More than one match. Pick one."

### 5. Bond

- Command: `bluetoothctl info AA:BB:CC:DD:EE:FF`
- Good: `Paired: yes`, `Bonded: yes`.
- Bad. Say: "Not paired. Use pairing mode."
- Bonded no. Say: "Pairing not saved. Pair again."

### 6. Trust and block

- Command: same `info` output.
- Good: `Trusted: yes`, `Blocked: no`.
- Say: "Not trusted. It may not return."
- Say: "Device is blocked here."

### 7. Link

- Command: same `info` output.
- Good: `Connected: yes`.
- Bad. Say: "Off, out of reach, or in use."
- Say: "If it fails, forget on both sides."

### 8. Kind of device

- From `Icon:` and `UUIDs` in `info`.
- Audio: do 9 to 11. Input or Braille: do 12. Serial: do 13.

### 9. Sound part

- Command: `pw-cli info 0` and `pactl list cards short`
- Good: PipeWire answers and lists `bluez_card.`
- No server. Say: "No sound server for this user."
- No card. Say: "No sound card for it yet."
- SSH session. Say: "SSH only? Check the seat setting."

### 10. Output

- Command: `pactl list sinks short`
- Good: a `bluez_output.` line.
- Bad. Say: "Connected, but no sound output."

### 11. Profile

- Command: `pactl list cards`
- Good: active profile name starts with `a2dp`.
- Starts with `headset`. Say: "Headset is in microphone mode."
- `off`. Say: "Sound profile is off."
- Profile names are not verified. Test on real hardware.

### 12. Input and Braille

- Command: `grep` of `/proc/bus/input/devices` for the alias
  (keyboards), or `systemctl is-active brltty` (displays).
- Good: listed, or `active`.
- Bad. Say: "Linked, but no keyboard found."
- Bad. Say: "BRLTTY is not running."
- Neither proves the keys work. Say so.

### 13. Serial

- Command: `ls /dev/rfcomm*`
- Good: a bound port, if a program needs one.
- None. Say: "No serial port bound."

Not in doctor: scanning, connecting, `sdptool`, anything that changes
state.

## 4. Radio Bluetooth

### Serial port profile for a TNC

Three ways:

- `rfcomm bind`. It needs root: the kernel wants CAP_NET_ADMIN for
  ordinary flags. Source:
  https://raw.githubusercontent.com/torvalds/linux/master/net/bluetooth/rfcomm/tty.c
- Python socket, `AF_BLUETOOTH` with `BTPROTO_RFCOMM`, address
  `(bdaddr, channel)`. Source:
  https://docs.python.org/3.11/library/socket.html
  No bind step. That it needs no root is inferred.
  That each distro's Python has it is not verified.
- BlueZ `ProfileManager1` hands a program the connection. It needs
  D-Bus, so not stdlib only. Not verified here.

The channel number comes from the service record. `sdptool` is
deprecated. So let the owner set a channel, default 1.

The stdlib socket also needs something to hand bytes to other programs,
such as a pty or a local TCP port. That is a design choice to make.
Only one program can hold the radio link (general knowledge).

Low Energy KISS is in the wiki. Stdlib cannot speak GATT in practice.

What to show, one line each, fact first:

- "Radio: paired, trusted."
- "Serial: port bound" or "not bound".
- "Channel 1."
- "In use by: PROGRAM" if known.
- Never say "TNC works" from a link alone. Say "Not proven on air."

patchy should never write to the port itself. It could key a radio.

### Headset audio from a radio

- Which role each radio takes is not verified. If the radio acts
  as the phone, the computer must be the headset.
- PipeWire roles enabled by default include `hfp_hf` and `hfp_ag`,
  so both directions exist. Source: the WirePlumber page above.
- Show: card name, active profile, whether an input source exists,
  and which way audio goes.
- Warn before routing sound to a radio. It may transmit (VOX).
  Make this a typed yes.

## Sources

- BlueZ source and docs: https://github.com/bluez/bluez
  (tags 5.64, 5.65, 5.66, 5.82 to 5.88)
- Linux kernel: https://github.com/torvalds/linux
- WirePlumber: https://github.com/PipeWire/wireplumber
- WirePlumber Bluetooth page:
  https://pipewire.pages.freedesktop.org/wireplumber/daemon/configuration/bluetooth.html
- Python 3.11 socket: https://docs.python.org/3.11/library/socket.html

Debian and Arch builds may patch these files. That was not checked.

## Open questions for the owner

1. Is `python3-dbus` allowed, or stdlib only? It changes the design.
2. May patchy use `busctl` to read state?
3. Should headsets pair with no question, or always ask?
4. Which radios, and do you want serial, audio, or both?
5. For the Braille display, should patchy ever restart BRLTTY?
6. Should one scan session stay open until you pick?
7. Is SSH use (no desktop login) a main case?
8. May a real device be used to test the pty session and strings?
