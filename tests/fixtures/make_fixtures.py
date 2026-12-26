"""Write the made-up machine the tests run against.

    python3 tests/fixtures/make_fixtures.py FOLDER

It writes sound.json, blue.json and graph.json into FOLDER, in the shape
the real commands give. Every name and address here is made up: the
Bluetooth addresses are the ones kept for documents.
"""
import json
import pathlib
import sys


def volume(percent, channels=("front-left", "front-right")):
    return {c: {"value": 65536 * percent // 100, "value_percent": "%d%%" % percent, "db": "0.00 dB"} for c in channels}


def sink(index, name, description, card, percent=100, mute=False, channels=("front-left", "front-right")):
    return {
        "index": index,
        "state": "SUSPENDED",
        "name": name,
        "description": description,
        "mute": mute,
        "volume": volume(percent, channels),
        "monitor_source": name + ".monitor",
        "properties": {"device.description": card, "device.class": "sound", "alsa.card_name": card, "media.class": "Audio/Sink"},
        "ports": [],
        "active_port": None,
    }


def source(index, name, description, card, percent=100, monitor=False):
    return {
        "index": index,
        "state": "SUSPENDED",
        "name": name,
        "description": description,
        "mute": False,
        "volume": volume(percent),
        "monitor_source": "",
        "properties": {"device.description": card, "device.class": "monitor" if monitor else "sound", "media.class": "Audio/Source"},
        "ports": [],
        "active_port": None,
    }


SPEAKER = "alsa_output.board.speaker"
HDMI = "alsa_output.board.hdmi1"
HEADSET = "bluez_output.AA_BB_CC_DD_EE_FF.1"
RIG = "alsa_output.usb-Example_USB_Audio_CODEC-00.analog-stereo"
RIG_IN = "alsa_input.usb-Example_USB_Audio_CODEC-00.analog-stereo"
MODEM = "modem_tx"
MIC = "alsa_input.board.mic"

sinks = [
    sink(31, MODEM, "modem_tx silent", "modem_tx silent", channels=("mono",)),
    sink(56, RIG, "Rig USB Audio CODEC", "USB Audio CODEC"),
    sink(58, HDMI, "Board Audio HDMI 1", "Board Audio"),
    sink(61, SPEAKER, "Board Audio Speaker", "Board Audio", percent=40),
    sink(70, HEADSET, "Blue Headset", "Blue Headset", percent=55, mute=True),
]
sources = [source(s["index"], s["name"] + ".monitor", "Monitor of " + s["description"], s["properties"]["device.description"], monitor=True) for s in sinks]
sources += [
    source(57, RIG_IN, "Rig USB Audio CODEC", "USB Audio CODEC"),
    source(63, MIC, "Board Audio Mic", "Board Audio", percent=80),
]
sound = {
    "info": {
        "server_name": "PulseAudio (on PipeWire 1.2.3)",
        "default_sink_name": SPEAKER,
        "default_source_name": MIC,
    },
    "sinks": sinks,
    "sources": sources,
    "sink-inputs": [
        {"index": 95, "sink": 56, "mute": False, "volume": volume(100), "properties": {"application.name": "modem", "media.name": "tx"}},
        {"index": 96, "sink": 61, "mute": False, "volume": volume(100), "properties": {"application.name": "Music Player", "media.name": "A Song"}},
    ],
    "source-outputs": [
        {"index": 94, "source": 57, "mute": False, "volume": volume(100), "properties": {"application.name": "modem", "media.name": "rx"}},
    ],
    "cards": [
        {
            "index": 52,
            "name": "alsa_card.usb-Example_USB_Audio_CODEC-00",
            "properties": {"device.description": "USB Audio CODEC", "alsa.card_name": "USB Audio CODEC"},
            "profiles": {
                "off": {"description": "Off", "available": True},
                "output:analog-stereo+input:analog-stereo": {"description": "Analog Stereo Duplex", "available": True},
            },
            "active_profile": "output:analog-stereo+input:analog-stereo",
        },
        {
            "index": 53,
            "name": "alsa_card.board",
            "properties": {"device.description": "Board Audio", "alsa.card_name": "board"},
            "profiles": {
                "off": {"description": "Off", "available": True},
                "HiFi": {"description": "Play HiFi Music", "available": True},
                "HiFi-phones": {"description": "HiFi with Headphones", "available": False},
                "pro-audio": {"description": "Pro Audio", "available": True},
            },
            "active_profile": "HiFi",
        },
    ],
}

blue = {
    "controller": {"Alias": "testbox", "Powered": True, "Discoverable": False, "Pairable": False, "Discovering": False},
    "devices": [
        {"Address": "00:00:5E:00:53:03", "Name": "Type Board", "Alias": "Type Board", "Icon": "input-keyboard", "Paired": True, "Trusted": True, "Connected": False},
        {"Address": "AA:BB:CC:DD:EE:FF", "Name": "Blue Headset", "Alias": "Blue Headset", "Icon": "audio-headset", "Paired": True, "Trusted": True, "Connected": True},
        {"Address": "00:00:5E:00:53:02", "Name": "Braille Forty", "Alias": "Braille Forty", "Icon": "input-keyboard", "Paired": True, "Trusted": False, "Connected": False},
        {"Address": "00:00:5E:00:53:04", "Name": "Field Radio", "Alias": "Field Radio", "Paired": False, "Trusted": False, "Connected": False, "hidden": True},
        {"Address": "00:00:5E:00:53:05", "Name": "Stubborn Speaker", "Alias": "Stubborn Speaker", "Icon": "audio-card", "Paired": False, "Connected": False, "hidden": True, "refuses": True},
        {"Address": "00:00:5E:00:53:06", "Paired": False, "Connected": False, "hidden": True},
    ],
}

graph = {
    "out": [
        MIC + ":capture_FL",
        MIC + ":capture_FR",
        RIG_IN + ":capture_FL",
        RIG_IN + ":capture_FR",
        "Music Player:output_FL",
        "Music Player:output_FR",
        "modem:output_MONO",
        SPEAKER + ":monitor_FL",
        SPEAKER + ":monitor_FR",
    ],
    "in": [
        SPEAKER + ":playback_FL",
        SPEAKER + ":playback_FR",
        HEADSET + ":playback_FL",
        HEADSET + ":playback_FR",
        RIG + ":playback_FL",
        RIG + ":playback_FR",
        "modem:input_MONO",
    ],
    "links": [
        ["Music Player:output_FL", SPEAKER + ":playback_FL"],
        ["Music Player:output_FR", SPEAKER + ":playback_FR"],
        ["modem:output_MONO", RIG + ":playback_FL"],
        ["modem:output_MONO", RIG + ":playback_FR"],
    ],
}

if __name__ == "__main__":
    folder = pathlib.Path(sys.argv[1])
    for name, data in (("sound.json", sound), ("blue.json", blue), ("graph.json", graph)):
        (folder / name).write_text(json.dumps(data), encoding="utf-8")
