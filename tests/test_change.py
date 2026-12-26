"""The changing words: each asks first, then changes one thing."""
import unittest

from harness import Case
from make_fixtures import HDMI, HEADSET, MIC, RIG, SPEAKER


def sink(case, name):
    return [s for s in case.data("sound.json")["sinks"] if s["name"] == name][0]


class Changing(Case):
    def test_no_terminal_and_no_yes_is_refused(self):
        code, text = self.patchy("output", "2")
        self.assertEqual(code, 1)
        self.assertIn("Fail: no terminal to confirm at.", text)
        self.assertEqual(self.changes(), [])

    def test_output_with_yes(self):
        code, text = self.patchy("output", "2", "--yes")
        self.assertEqual(code, 0, text)
        self.assertIn("Default output is now: HDMI 1", text)
        self.assertEqual(self.data("sound.json")["info"]["default_sink_name"], HDMI)
        self.assertEqual(self.changes(), ["pactl set-default-sink " + HDMI])

    def test_output_by_part_of_a_name(self):
        code, text = self.patchy("output", "headset", "-y")
        self.assertEqual(code, 0, text)
        self.assertEqual(self.data("sound.json")["info"]["default_sink_name"], HEADSET)

    def test_output_already_the_default(self):
        code, text = self.patchy("output", "Speaker")
        self.assertEqual(code, 0)
        self.assertIn("Already the default output: Speaker", text)
        self.assertEqual(self.changes(), [])

    def test_a_name_that_matches_two_is_refused(self):
        code, text = self.patchy("output", "audio", "--yes")
        self.assertEqual(code, 1)
        self.assertIn("outputs match audio", text)
        self.assertEqual(self.changes(), [])

    def test_asked_at_a_terminal_y_goes_on(self):
        code, text = self.typed(["output", "2"], ["y"])
        self.assertEqual(code, 0, text)
        self.assertIn("Make HDMI 1 the default output?", text)
        self.assertIn("Default output is now: HDMI 1", text)

    def test_asked_at_a_terminal_n_leaves_it(self):
        code, text = self.typed(["output", "2"], ["n"])
        self.assertEqual(code, 1)
        self.assertIn("Left as it was.", text)
        self.assertEqual(self.changes(), [])

    def test_asked_at_a_terminal_end_of_input_leaves_it(self):
        code, text = self.typed(["output", "2"], [])
        self.assertEqual(code, 1)
        self.assertEqual(self.changes(), [])

    def test_input(self):
        code, text = self.patchy("input", "1")
        self.assertIn("Already the default input", text)

    def test_level(self):
        code, text = self.patchy("level", "Speaker", "65", "--yes")
        self.assertEqual(code, 0, text)
        self.assertIn("Level is now 65 percent: Speaker", text)
        self.assertEqual(self.changes(), ["pactl set-sink-volume %s 65%%" % SPEAKER])
        code, text = self.patchy("levels")
        self.assertIn("3 Speaker: 65 percent", text)

    def test_level_refuses_what_is_not_0_to_100(self):
        for bad in ("101", "loud", "-5", "150%"):
            with self.subTest(bad=bad):
                code, text = self.patchy("level", "3", bad, "--yes")
                self.assertEqual(code, 2, text)
        self.assertEqual(self.changes(), [])

    def test_inlevel(self):
        code, text = self.patchy("inlevel", "1", "50", "--yes")
        self.assertEqual(code, 0, text)
        self.assertEqual(self.changes(), ["pactl set-source-volume %s 50%%" % MIC])

    def test_mute_and_unmute(self):
        code, text = self.patchy("mute", "Speaker", "--yes")
        self.assertEqual(code, 0, text)
        self.assertTrue(sink(self, SPEAKER)["mute"])
        code, text = self.patchy("mute", "Speaker", "--yes")
        self.assertIn("Already muted: Speaker", text)
        code, text = self.patchy("unmute", "Blue", "--yes")
        self.assertEqual(code, 0, text)
        self.assertFalse(sink(self, HEADSET)["mute"])

    def test_move_a_program(self):
        code, text = self.patchy("move", "Music", "Blue", "--yes")
        self.assertEqual(code, 0, text)
        self.assertIn("Moved: Music Player, A Song now plays on Blue Headset", text)
        self.assertEqual(self.changes(), ["pactl move-sink-input 96 " + HEADSET])

    def test_move_to_where_it_already_is(self):
        code, text = self.patchy("move", "Music", "Speaker", "--yes")
        self.assertEqual(code, 0)
        self.assertIn("Already there", text)
        self.assertEqual(self.changes(), [])

    def test_profile(self):
        code, text = self.patchy("profile", "Board", "Pro Audio", "--yes")
        self.assertEqual(code, 0, text)
        self.assertIn("Profile is now: Pro Audio", text)
        self.assertEqual(self.changes(), ["pactl set-card-profile alsa_card.board pro-audio"])

    def test_profile_by_number(self):
        code, text = self.patchy("profile", "1", "2", "--yes")
        self.assertEqual(code, 0, text)
        self.assertIn("Profile is now: Off", text)

    def test_a_refusal_by_the_sound_server_is_said(self):
        self.mood("refuse")
        code, text = self.patchy("output", "2", "--yes")
        self.assertEqual(code, 1)
        self.assertIn("Fail: the sound server refused.", text)
        self.assertIn("It said: Failure: Access denied", text)

    def test_usage_faults_exit_2(self):
        for words in (["output"], ["level", "1"], ["mute"], ["move", "1"], ["profile", "1"], ["link", "1", "2"], ["scan", "2"], ["pair"], ["forget"]):
            with self.subTest(words=words):
                code, text = self.patchy(*words)
                self.assertEqual(code, 2, text)
                self.assertIn("Fail:", text)
        self.assertEqual(self.changes(), [])


class RadioRule(Case):
    """A radio's device asks for the word yes at a terminal, each time."""

    WORDS = (
        ["output", "5"],
        ["level", "5", "50"],
        ["mute", "5"],
        ["move", "Music", "5"],
        ["move", "modem", "Speaker"],
        ["input", "2"],
        ["inlevel", "2", "50"],
        ["inmute", "2"],
        ["profile", "2", "Off"],
        ["link", "Music", "to", "Rig"],
        ["unlink", "modem", "from", "Rig"],
        ["allow", "output", RIG],
    )

    def test_refused_with_no_terminal_even_with_yes(self):
        for words in self.WORDS:
            with self.subTest(words=words):
                code, text = self.patchy(*words, "--yes")
                self.assertEqual(code, 1, text)
                self.assertIn("Fail: refused, there is no terminal.", text)
        self.assertEqual(self.changes(), [])

    def test_y_is_not_enough(self):
        for words in self.WORDS:
            for answer in ("y", "yeah", ""):
                with self.subTest(words=words, answer=answer):
                    code, text = self.typed(words, [answer])
                    self.assertEqual(code, 1, text)
                    self.assertIn("Type the word yes to go on:", text)
        self.assertEqual(self.changes(), [])

    def test_the_word_yes_goes_on(self):
        code, text = self.typed(["output", "5"], ["yes"])
        self.assertEqual(code, 0, text)
        self.assertIn("A radio's device: Rig USB Audio CODEC", text)
        self.assertIn("Default output is now: Rig USB Audio CODEC", text)
        self.assertEqual(self.changes(), ["pactl set-default-sink " + RIG])

    def test_it_asks_each_time(self):
        self.typed(["level", "5", "50"], ["yes"])
        code, text = self.typed(["level", "5", "60"], [])
        self.assertEqual(code, 1)
        self.assertEqual(len(self.changes()), 1)

    def test_a_text_in_the_settings_marks_more(self):
        code, text = self.patchy("output", "4", "--yes")
        self.assertEqual(code, 0, text)
        self.settings("# the station's", "radio modem")
        code, text = self.patchy("outputs")
        self.assertIn("4 modem_tx silent\nA radio's. The default. Level 100 percent.", text)
        code, text = self.patchy("level", "4", "50", "--yes")
        self.assertEqual(code, 1)
        self.assertIn("Fail: refused, there is no terminal.", text)

    def test_radios_lists_texts_and_devices(self):
        self.settings("radio modem")
        code, text = self.patchy("radios")
        self.assertIn("Radio texts: 3", text)
        self.assertIn("3 modem, from the settings", text)
        self.assertIn("Devices marked as a radio's: 4", text)
        self.lines_fit("\n".join(line for line in text.splitlines() if not line.startswith("Settings file:")))

    def test_protect_adds_a_text(self):
        code, text = self.patchy("protect", "modem", "--yes")
        self.assertEqual(code, 0, text)
        self.assertIn("Marked: modem", text)
        self.assertEqual(self.conf.read_text(encoding="utf-8"), "radio modem\n")
        code, text = self.patchy("protect", "modem", "--yes")
        self.assertIn("Already marked: modem", text)
        self.assertEqual(self.conf.read_text(encoding="utf-8"), "radio modem\n")

    def test_a_fault_in_the_settings_is_said_and_the_rest_holds(self):
        self.settings("radio modem", "nonsense here")
        code, text = self.patchy("radios")
        self.assertIn("Settings fault: line 2 is not a setting.", text)
        self.assertIn("3 modem, from the settings", text)


if __name__ == "__main__":
    unittest.main()
