"""The reading words: they list, in lines that fit 40 cells, and change nothing."""
import unittest

from harness import Case

READING = (
    ["status"],
    ["outputs"],
    ["inputs"],
    ["inputs", "all"],
    ["programs"],
    ["levels"],
    ["cards"],
    ["profiles", "2"],
    ["jacks"],
    ["links"],
    ["bluetooth"],
    ["devices"],
    ["nearby"],
    ["device", "1"],
    ["radios"],
    ["help"],
    ["help", "level"],
    ["version"],
)


class Reading(Case):
    def test_every_reading_word_passes_fits_and_changes_nothing(self):
        for words in READING:
            with self.subTest(words=words):
                code, text = self.patchy(*words)
                self.assertEqual(code, 0, text)
                if words != ["inputs", "all"]:
                    self.lines_fit(text)
                self.assertNotIn("Traceback", text)
        self.assertEqual(self.changes(), [])

    def test_outputs_in_the_order_of_the_alphabet(self):
        code, text = self.patchy("outputs")
        self.assertEqual(
            text.splitlines(),
            [
                "Outputs: 5",
                "1 Blue Headset",
                "Level 55 percent. Muted.",
                "2 HDMI 1",
                "Level 100 percent.",
                "3 Speaker",
                "The default. Level 40 percent.",
                "4 modem_tx silent",
                "Level 100 percent.",
                "5 Rig USB Audio CODEC",
                "A radio's. Level 100 percent.",
            ],
        )

    def test_inputs_leave_monitors_out_and_say_so(self):
        code, text = self.patchy("inputs")
        self.assertIn("Inputs: 2", text)
        self.assertIn("1 Board Audio Mic", text)
        self.assertIn("The default. Level 80 percent.", text)
        self.assertIn("Monitors of outputs, not listed: 5", text)
        code, text = self.patchy("inputs", "all")
        self.assertIn("Inputs: 7", text)

    def test_programs_say_where_each_plays(self):
        code, text = self.patchy("programs")
        lines = text.splitlines()
        self.assertEqual(lines[0], "Programs playing: 2")
        self.assertEqual(lines[1:4], ["1 modem, tx", "Plays on: Rig USB Audio CODEC", "That output is a radio's."])
        self.assertIn("2 Music Player, A Song", lines)
        self.assertIn("Plays on: Board Audio Speaker", lines)
        self.assertIn("Programs recording: 1", lines)

    def test_levels_one_line_each(self):
        code, text = self.patchy("levels")
        self.assertIn("1 at 55 percent, muted: Blue Headset", text)
        self.assertIn("3 at 40 percent: Speaker", text)
        self.assertIn("Input levels:", text)

    def test_cards_and_profiles(self):
        code, text = self.patchy("cards")
        self.assertEqual(
            text.splitlines(),
            ["Cards: 2", "1 Board Audio", "Profile: Play HiFi Music", "2 USB Audio CODEC", "A radio's.", "Profile: Analog Stereo Duplex"],
        )
        code, text = self.patchy("profiles", "Board")
        self.assertIn("Profiles of Board Audio: 4", text)
        self.assertIn("3 in use: Play HiFi Music", text)
        self.assertIn("1 not available: HiFi with Headphones", text)

    def test_status_names_the_defaults(self):
        code, text = self.patchy("status")
        self.assertIn("Sound: PipeWire 1.2.3", text)
        self.assertIn("Output: Speaker, 40 percent", text)
        self.assertIn("Input: Board Audio Mic, 80 percent", text)
        self.assertIn("Bluetooth: on. Paired 3, connected 1.", text)
        self.assertIn("Settings: none yet.", text)

    def test_bluetooth_devices_by_name_with_no_kind_first(self):
        code, text = self.patchy("devices")
        self.assertEqual(
            text.splitlines(),
            [
                "Bluetooth devices, paired: 3",
                "1 Blue Headset",
                "Connected. Trusted. Headset.",
                "2 Braille Forty",
                "Not connected. Not trusted. Keyboard.",
                "3 Type Board",
                "Not connected. Trusted. Keyboard.",
            ],
        )

    def test_a_wrong_word_and_a_wrong_number(self):
        code, text = self.patchy("frobnicate")
        self.assertEqual(code, 2)
        self.assertIn("Fail: frobnicate is not a patchy word.", text)
        code, text = self.patchy("profiles", "9")
        self.assertEqual(code, 1)
        self.assertIn("Fail: no card has the number 9.", text)

    def test_no_words_and_no_terminal_gives_help(self):
        code, text = self.patchy()
        self.assertEqual(code, 2)
        self.assertIn("Usage: patchy WORD, or patchy alone.", text)


class ShortNames(Case):
    def test_a_name_line_gives_a_short_name_everywhere(self):
        self.settings("name HDMI 1 = Wall screen", "name Play HiFi Music = HiFi", "name nothing here = x")
        code, text = self.patchy("outputs")
        self.assertEqual(code, 0, text)
        self.assertIn("2 Wall screen", text)
        self.assertNotIn("HDMI 1", text)
        code, text = self.patchy("levels")
        self.assertIn("2 at 100 percent: Wall screen", text)
        code, text = self.patchy("cards")
        self.assertIn("Profile: HiFi", text)
        code, text = self.patchy("output", "wall", "--yes")
        self.assertEqual(code, 0, text)
        self.assertIn("Default output is now: Wall screen", text)

    def test_a_short_name_does_not_hide_a_radio(self):
        self.settings("name Rig USB Audio CODEC = Desk box")
        code, text = self.patchy("outputs")
        self.assertIn("5 Desk box\nA radio's.", text)
        code, text = self.patchy("output", "5", "--yes")
        self.assertEqual(code, 1)
        self.assertEqual(self.changes(), [])

    def test_a_name_line_with_no_short_name_changes_nothing(self):
        self.settings("name HDMI 1")
        code, text = self.patchy("outputs")
        self.assertIn("2 HDMI 1", text)


class NoSoundServer(Case):
    def test_alsa_cards_are_listed_read_only(self):
        self.mood("no-server")
        (self.state / "asound" / "cards").write_text(
            " 0 [CODEC          ]: USB-Audio - USB Audio CODEC\n"
            "                      Example USB Audio CODEC at usb-1, full speed\n"
            " 1 [board          ]: HDA-Intel - Board Audio\n"
            "                      Board Audio at 0x1 irq 1\n",
            encoding="utf-8",
        )
        for word in ("outputs", "inputs", "programs", "levels", "cards", "status"):
            with self.subTest(word=word):
                code, text = self.patchy(word)
                self.assertEqual(code, 0, text)
                self.assertIn("Sound server: none.", text)
                self.assertIn("ALSA cards, read only: 2", text)
                self.assertIn("1 Board Audio.", text)
                self.assertIn("2 USB Audio CODEC. A radio's.", text)
                self.lines_fit(text)

    def test_a_change_fails_in_words(self):
        self.mood("no-server")
        code, text = self.patchy("output", "1", "--yes")
        self.assertEqual(code, 1)
        self.assertIn("Fail: nothing changed.", text)
        self.assertEqual(self.changes(), [])

    def test_an_old_pactl_is_named(self):
        self.mood("old-pactl")
        code, text = self.patchy("outputs")
        self.assertIn("this pactl is too old", text)


class NothingInstalled(Case):
    stand_ins = ()

    def test_words_still_answer_with_no_tools_at_all(self):
        for word in ("status", "outputs", "devices", "bluetooth", "links", "jacks"):
            with self.subTest(word=word):
                code, text = self.patchy(word)
                self.assertEqual(code, 0, text)
                self.assertNotIn("Traceback", text)
        code, text = self.patchy("status")
        self.assertIn("there is no pactl command here", text)
        self.assertIn("Bluetooth: none.", text)


if __name__ == "__main__":
    unittest.main()
