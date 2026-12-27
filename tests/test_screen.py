"""The optional full-screen view, at a made-up terminal.

The screen draws only what changed, so these tests wait for the plain
questions it asks outside the screen, and judge by what was changed.
"""
import unittest

from harness import Case

PICK = "A number, or Enter to go back: "
BACK = "Enter goes back to the screen: "
KEYS = "Enter acts, Tab next, ? keys, q quit"
DOWN = "j"
ENTER = chr(10)


class Screen(Case):
    def setUp(self):
        super().setUp()
        self.env["TERM"] = "xterm"

    def test_it_draws_the_first_list_and_q_leaves(self):
        code, text = self.session(["screen"], [(KEYS, "q")])
        self.assertEqual(code, 0, text)
        self.assertIn("patchy: Outputs, list 1 of 5", text)
        self.assertIn("Outputs: 5", text)
        self.assertIn("> 1 Blue Headset", text)
        self.assertIn("3 Speaker", text)
        self.assertNotIn("> 3 Speaker", text)
        self.assertIn("Ready. ? for the keys.", text)
        self.assertTrue(text.rstrip().endswith("73, patchy out."))
        self.assertEqual(text.count("73, patchy out."), 1, text)
        self.assertEqual(self.changes(), [])

    def test_enter_offers_what_can_be_done_and_asks_before_a_change(self):
        steps = [
            (KEYS, DOWN + DOWN + ENTER),
            (PICK, "3" + ENTER),
            ("Type y to go on, n to leave it: ", "y" + ENTER),
            (BACK, ENTER),
            ("Done: mute it.", "q"),
        ]
        code, text = self.session(["screen"], steps)
        self.assertEqual(code, 0, text)
        self.assertIn("3 Speaker", text)
        self.assertIn("1 make it the default", text)
        self.assertIn("Muted: Speaker", text)
        changes = self.changes()
        self.assertEqual(len(changes), 1, changes)
        self.assertIn("set-sink-mute", changes[0])

    def test_n_leaves_it_as_it_was(self):
        steps = [
            (KEYS, ENTER),
            (PICK, "1" + ENTER),
            ("Type y to go on, n to leave it: ", "n" + ENTER),
            (BACK, ENTER),
            ("Not done: make it the default.", "q"),
        ]
        code, text = self.session(["screen"], steps)
        self.assertEqual(self.changes(), [])

    def test_a_radio_still_needs_the_word_yes(self):
        steps = [
            (KEYS, DOWN * 4 + ENTER),
            (PICK, "1" + ENTER),
            ("Type the word yes to go on: ", "y" + ENTER),
            (BACK, ENTER),
            ("Not done: make it the default.", "q"),
        ]
        code, text = self.session(["screen"], steps)
        self.assertIn("A radio's device: Rig USB Audio CODEC", text)
        self.assertEqual(self.changes(), [])

    def test_tab_goes_to_the_next_list(self):
        steps = [(KEYS, chr(9) + ENTER), (PICK, ENTER), (BACK, ENTER), ("Left as it was.", "q")]
        code, text = self.session(["screen"], steps)
        self.assertEqual(code, 0, text)
        self.assertIn("patchy: Inputs, list 2 of 5", text)
        self.assertIn("> 1 Board Audio Mic", text)
        # What follows the items is shown, and is no part of the last item.
        self.assertIn("Monitors of outputs, not listed: 5", text)
        self.assertNotIn("> Monitors of outputs", text)
        self.assertEqual(self.changes(), [])

    def test_a_recording_program_cannot_be_chosen(self):
        steps = [(KEYS, chr(9) + chr(9) + DOWN * 5 + ENTER), (PICK, ENTER), (BACK, ENTER), ("Left as it was.", "q")]
        code, text = self.session(["screen"], steps)
        self.assertEqual(code, 0, text)
        plain = text[text.index("A number, or Enter") - 200 : text.index("A number, or Enter")]
        self.assertIn("2 Music Player", plain)
        self.assertEqual(self.changes(), [])

    def test_any_word_can_be_typed(self):
        steps = [(KEYS, ":"), ("patchy> ", "levels" + ENTER), (BACK, ENTER), ("Done: levels.", "q")]
        code, text = self.session(["screen"], steps)
        self.assertIn("3 at 40 percent: Speaker", text)

    def test_keys_typed_ahead_are_not_lost(self):
        # The help key, Enter and q arrive in one burst. The q must still
        # reach the screen after the question outside it.
        code, text = self.session(["screen"], [(KEYS, "?" + ENTER + "q")])
        self.assertEqual(code, 0, text)
        self.assertIn("patchy screen: the keys", text)
        self.assertEqual(text.count("73, patchy out."), 1, text)

    def test_the_keys_are_listed(self):
        steps = [(KEYS, "?"), (BACK, ENTER), ("Ready.", "q")]
        code, text = self.session(["screen"], steps)
        self.assertIn("patchy screen: the keys", text)
        self.assertIn("q: leave.", text)

    def test_the_end_of_input_leaves(self):
        code, text = self.session(["screen"], [(KEYS, chr(4))])
        self.assertEqual(code, 0, text)

    def test_a_small_terminal_falls_back_to_the_line_menu_in_words(self):
        code, text = self.session(["screen"], [("patchy> ", "q" + ENTER)], size=(8, 30))
        self.assertEqual(code, 0, text)
        self.assertIn("The full screen view cannot start:", text)
        self.assertIn("the terminal is smaller than 40 by 10.", text)
        self.assertIn("The line menu opens in its place.", text)
        self.assertIn("patchy main menu", text)

    def test_a_terminal_that_cannot_place_text_falls_back(self):
        self.env["TERM"] = "dumb"
        code, text = self.typed(["screen"], ["q"])
        self.assertEqual(code, 0, text)
        self.assertIn("this terminal cannot place text.", text)
        self.assertIn("patchy main menu", text)

    def test_with_no_terminal_it_says_so_and_changes_nothing(self):
        code, text = self.patchy("screen")
        self.assertEqual(code, 1)
        self.assertIn("there is no terminal.", text)
        self.assertEqual(self.changes(), [])

    def test_patchy_alone_is_still_the_line_menu(self):
        code, text = self.typed([], ["q"])
        self.assertIn("patchy main menu", text)
        self.assertNotIn("list 1 of 5", text)


if __name__ == "__main__":
    unittest.main()
