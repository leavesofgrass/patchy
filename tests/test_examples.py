"""The example scripts, against the stand-ins."""
import re
import unittest

from harness import REPO, Case

SCRIPT = "examples/bluetooth-connect.sh"
RADIO = "00:00:5E:00:53:04"


class BluetoothConnect(Case):
    def number_of(self, name):
        code, text = self.typed(["5"], [""], script=SCRIPT)
        self.assertEqual(code, 1, text)
        self.assertIn("Left alone.", text)
        found = re.search(r"^(\d+) %s$" % re.escape(name), text, re.MULTILINE)
        self.assertIsNotNone(found, text)
        return found.group(1), text

    def device(self):
        return [d for d in self.data("blue.json")["devices"] if d["Address"] == RADIO][0]

    def test_the_list_is_numbered_by_name_and_shows_no_address(self):
        number, text = self.number_of("Field Radio")
        self.assertIn("Scanning for 5 seconds. Wait.", text)
        self.assertIn("Devices: 6", text)
        names = re.findall(r"^\d+ (.+)$", text, re.MULTILINE)
        self.assertEqual(names, sorted(names, key=str.casefold))
        self.assertNotIn(RADIO, text)
        self.assertIn("No name, 00:00:5E:00:53:06", text)
        # The question's line ends with what is typed, at a real terminal.
        self.lines_fit("\n".join(line for line in text.splitlines() if not line.startswith("Type a number")))

    def test_pick_pair_trust_connect(self):
        number, _ = self.number_of("Field Radio")
        code, text = self.typed(["5"], [number, "y"], script=SCRIPT)
        self.assertEqual(code, 0, text)
        self.assertIn("Paired: Field Radio", text)
        self.assertIn("Trusted: it may connect by itself.", text)
        self.assertIn("Connected: Field Radio", text)
        now = self.device()
        self.assertTrue(now["Paired"] and now["Trusted"] and now["Connected"])

    def test_n_leaves_it_alone(self):
        number, _ = self.number_of("Field Radio")
        code, text = self.typed(["5"], [number, "n"], script=SCRIPT)
        self.assertEqual(code, 1)
        self.assertFalse(self.device().get("Paired"))

    def test_a_pairing_that_fails_is_said(self):
        number, _ = self.number_of("Stubborn Speaker")
        code, text = self.typed(["5"], [number, "y"], script=SCRIPT)
        self.assertEqual(code, 1)
        self.assertIn("Fail: not paired: Stubborn Speaker", text)

    def test_bad_words(self):
        for seconds in ("2", "99", "ten"):
            code, text = self.typed([seconds], [], script=SCRIPT)
            self.assertEqual(code, 2, text)
        code, text = self.typed(["5"], ["77"], script=SCRIPT)
        self.assertEqual(code, 2)
        self.assertIn("Fail: 77 is not a number from the list.", text)

    def test_the_example_settings_have_no_fault(self):
        lines = (REPO / "examples" / "patchy.conf.example").read_text(encoding="utf-8").splitlines()
        self.settings(*lines)
        code, text = self.patchy("radios")
        self.assertEqual(code, 0, text)
        self.assertNotIn("is not a setting", text)
        self.assertIn("field radio, from the settings", text)


if __name__ == "__main__":
    unittest.main()
