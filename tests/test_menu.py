"""The line menu, at a made-up terminal."""
import unittest

from harness import Case
from make_fixtures import HDMI


def shown(text, typed_lines):
    """The lines patchy printed: the echo of what was typed is taken out."""
    lines = []
    for line in text.splitlines():
        if line in typed_lines or line == "^D":
            continue
        # At a real terminal the typed answer ends a question's line. Here
        # the answers were typed ahead, so what follows runs on.
        for prompt in ("Type y to go on, n to leave it: ", "Type the word yes to go on: "):
            if line.startswith(prompt):
                line = line[len(prompt) :]
        lines.append(line)
    return lines


class Menu(Case):
    def test_first_screen_says_what_it_is_and_what_to_type(self):
        code, text = self.typed([], ["q"])
        self.assertEqual(code, 0, text)
        lines = shown(text, ["q"])
        self.assertEqual(
            lines[:11],
            [
                "patchy 0.1.0-alpha.1",
                "A patch bay for sound and Bluetooth.",
                "It reads freely, and asks before",
                "it changes anything.",
                "Type a number or a word, then Enter.",
                "",
                "First run: no settings file yet.",
                "A radio's sound card is marked by",
                "its name. To check: type radios",
                "To mark one: protect TEXT",
                "",
            ],
        )
        self.assertIn("patchy main menu", lines)
        self.assertIn("Output: Speaker, 40 percent", lines)
        self.assertIn("1 outputs: where sound can go", lines)
        self.assertIn("13 status: everything, in short", lines)
        self.assertIn("m menu, h help, q quit", lines)
        self.assertTrue(text.rstrip().endswith("73, patchy out."))
        for line in lines:
            self.assertLessEqual(len(line), 40, line)
        self.assertEqual(self.changes(), [])

    def test_no_first_run_lines_once_there_are_settings(self):
        self.settings("radio modem")
        code, text = self.typed([], ["q"])
        self.assertNotIn("First run", text)

    def test_numbers_never_change_meaning(self):
        code, text = self.typed([], ["q"])
        numbered = [line for line in shown(text, ["q"]) if line[:1].isdigit() and ": " in line]
        self.assertEqual([line.split(" ")[0] for line in numbered], [str(n) for n in range(1, 14)])

    def test_a_word_typed_at_the_prompt_runs(self):
        code, text = self.typed([], ["levels", "q"])
        self.assertIn("3 Speaker: 40 percent", text)

    def test_a_number_runs_its_word(self):
        code, text = self.typed([], ["13", "q"])
        self.assertIn("Sound: PipeWire 1.2.3", text)

    def test_a_wrong_choice_is_one_line(self):
        code, text = self.typed([], ["99", "q"])
        self.assertIn("No such choice: 99. Type m for menu.", text)

    def test_the_menu_prints_once_and_m_prints_it_again(self):
        code, text = self.typed([], ["levels", "q"])
        self.assertEqual(text.count("patchy main menu"), 1)
        code, text = self.typed([], ["m", "q"])
        self.assertEqual(text.count("patchy main menu"), 2)

    def test_outputs_pick_one_make_it_the_default(self):
        typed = ["1", "2", "1", "y", "", "q"]
        code, text = self.typed([], typed)
        self.assertEqual(code, 0, text)
        self.assertIn("A number changes that output.", text)
        self.assertIn("1 default: make it the default", text)
        self.assertIn("Make HDMI 1 the default output?", text)
        self.assertIn("Default output is now: HDMI 1", text)
        self.assertEqual(self.changes(), ["pactl set-default-sink " + HDMI])

    def test_outputs_set_a_level(self):
        code, text = self.typed([], ["outputs", "3", "2", "70", "y", "", "q"])
        self.assertIn("Level is now 70 percent: Speaker", text)

    def test_a_radio_in_the_menu_still_needs_the_word_yes(self):
        code, text = self.typed([], ["1", "5", "1", "y", "", "q"])
        self.assertIn("A radio's device: Rig USB Audio CODEC", text)
        self.assertIn("Left as it was.", text)
        self.assertEqual(self.changes(), [])

    def test_enter_goes_back(self):
        code, text = self.typed([], ["1", "", "q"])
        self.assertEqual(code, 0)
        self.assertTrue(text.rstrip().endswith("73, patchy out."))
        self.assertEqual(self.changes(), [])

    def test_programs_move(self):
        code, text = self.typed([], ["3", "2", "1", "y", "q"])
        self.assertIn("Moved: Music Player, A Song now plays on Blue Headset", text)

    def test_cards_pick_a_profile(self):
        code, text = self.typed([], ["cards", "1", "1", "y", "q"])
        self.assertIn("Profile is now: HiFi with Headphones", text)

    def test_links_menu_links_by_numbers(self):
        code, text = self.typed([], ["links", "1", "4", "1", "y", "q"])
        self.assertIn("Linked: Music Player to Blue Headset", text)

    def test_bluetooth_devices_connect(self):
        code, text = self.typed([], ["devices", "3", "1", "y", "", "q"])
        self.assertIn("Connected: Type Board", text)

    def test_scan_then_pick_then_pair(self):
        code, text = self.typed([], ["scan", "1", "y", "q"])
        self.assertIn("A number pairs that device.", text)
        self.assertIn("Paired: Field Radio", text)

    def test_streams_status(self):
        code, text = self.typed([], ["streams", "1", "q"])
        self.assertIn("Not playing on", text)

    def test_the_terminal_going_away_ends_it(self):
        code, text = self.typed([], ["1"])
        self.assertEqual(code, 0)

    def test_the_word_menu_needs_a_terminal(self):
        code, text = self.patchy("menu")
        self.assertEqual(code, 2)
        self.assertIn("Fail: the menu needs a terminal.", text)

    def test_every_menu_screen_fits_40_cells(self):
        walks = (["1", ""], ["2", ""], ["3", ""], ["4"], ["5", "1", ""], ["6"], ["7", ""], ["8", ""], ["10", ""], ["11", ""], ["h"])
        for walk in walks:
            with self.subTest(walk=walk):
                typed = walk + ["q"]
                code, text = self.typed([], typed)
                self.assertEqual(code, 0, text)
                for line in shown(text, typed):
                    if line.startswith(("Settings file:", "The list is the file:")):
                        continue
                    self.assertLessEqual(len(line), 40, line)
        self.assertEqual(self.changes(), [])


if __name__ == "__main__":
    unittest.main()
