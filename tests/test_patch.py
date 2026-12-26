"""The patch bay words: jacks, links, link and unlink."""
import unittest

from harness import Case
from make_fixtures import HEADSET, MIC


class Patch(Case):
    def test_jacks(self):
        code, text = self.patchy("jacks")
        self.assertEqual(
            text.splitlines(),
            [
                "Sources: 5",
                "1 Board Audio Mic",
                "2 modem",
                "3 Monitor of Board Audio Speaker",
                "4 Music Player",
                "5 Rig USB Audio CODEC, a radio's",
                "Destinations: 4",
                "1 Blue Headset",
                "2 Board Audio Speaker",
                "3 modem",
                "4 Rig USB Audio CODEC, a radio's",
            ],
        )

    def test_links_one_cable_a_pair_of_lines(self):
        code, text = self.patchy("links")
        self.assertEqual(
            text.splitlines(),
            [
                "Links: 2",
                "1 modem",
                "Goes to: Rig USB Audio CODEC. A radio's.",
                "2 Music Player",
                "Goes to: Board Audio Speaker.",
            ],
        )

    def test_link_pairs_left_with_left(self):
        code, text = self.patchy("link", "Mic", "to", "Blue", "--yes")
        self.assertEqual(code, 0, text)
        self.assertIn("Linked: Board Audio Mic to Blue Headset", text)
        self.assertIn("For now: it ends if either goes away.", text)
        self.assertEqual(
            self.changes(),
            [
                "pw-link %s:capture_FL %s:playback_FL" % (MIC, HEADSET),
                "pw-link %s:capture_FR %s:playback_FR" % (MIC, HEADSET),
            ],
        )

    def test_link_by_numbers(self):
        code, text = self.patchy("link", "4", "to", "1", "--yes")
        self.assertEqual(code, 0, text)
        self.assertIn("Linked: Music Player to Blue Headset", text)

    def test_link_twice_changes_nothing_more(self):
        code, text = self.patchy("link", "Music", "to", "Speaker", "--yes")
        self.assertEqual(code, 0)
        self.assertIn("Already linked: Music Player to Board Audio Speaker", text)
        self.assertEqual(self.changes(), [])

    def test_link_asks_first(self):
        code, text = self.patchy("link", "Mic", "to", "Blue")
        self.assertEqual(code, 1)
        self.assertEqual(self.changes(), [])

    def test_unlink(self):
        code, text = self.patchy("unlink", "Music", "from", "Speaker", "--yes")
        self.assertEqual(code, 0, text)
        self.assertIn("Unlinked: Music Player from Board Audio Speaker", text)
        code, text = self.patchy("links")
        self.assertIn("Links: 1", text)
        code, text = self.patchy("unlink", "Music", "from", "Speaker", "--yes")
        self.assertEqual(code, 0)
        self.assertIn("No such link", text)

    def test_a_link_into_a_radio_warns_and_asks_for_yes(self):
        code, text = self.typed(["link", "Music", "to", "Rig"], ["yes"])
        self.assertEqual(code, 0, text)
        self.assertIn("A patch into a radio can transmit.", text)
        self.assertIn("Linked: Music Player to Rig USB Audio CODEC", text)


class NoPipeWire(Case):
    stand_ins = ("pactl", "bluetoothctl")

    def test_without_pw_link_it_says_so(self):
        for word in ("links", "jacks"):
            code, text = self.patchy(word)
            self.assertEqual(code, 0)
            self.assertEqual(text.splitlines(), ["Links: not read.", "Why: there is no pw-link command here."])
        code, text = self.patchy("link", "1", "to", "2", "--yes")
        self.assertEqual(code, 1)
        self.assertIn("Fail: nothing changed.", text)


if __name__ == "__main__":
    unittest.main()
