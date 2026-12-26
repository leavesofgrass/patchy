"""The Bluetooth words, against the stand-in bluetoothctl."""
import unittest

from harness import Case


def device(case, address):
    hits = [d for d in case.data("blue.json")["devices"] if d["Address"] == address]
    return hits[0] if hits else None


RADIO = "00:00:5E:00:53:04"
STUBBORN = "00:00:5E:00:53:05"
BRAILLE = "00:00:5E:00:53:02"
BOARD = "00:00:5E:00:53:03"
HEADSET = "AA:BB:CC:DD:EE:FF"


class Bluetooth(Case):
    def test_controller_state(self):
        code, text = self.patchy("bluetooth")
        self.assertEqual(
            text.splitlines(),
            [
                "Bluetooth: on.",
                "This machine's Bluetooth name: testbox",
                "Can be found by others: no",
                "Accepts pairing: no",
                "Scanning now: no",
                "Paired devices: 3. Connected: 1.",
            ],
        )

    def test_scan_lists_what_answered_as_numbered_lines(self):
        code, text = self.patchy("scan", "5")
        self.assertEqual(code, 0, text)
        self.assertEqual(
            text.splitlines(),
            [
                "Scanning for 5 seconds. Wait.",
                "Answered, not paired: 3",
                "1 Field Radio",
                "Not connected. Not paired. A radio's.",
                "2 No name, 00:00:5E:00:53:06",
                "Not connected. Not paired.",
                "3 Stubborn Speaker",
                "Not connected. Not paired. Sound device.",
                "To pair one: patchy pair NUMBER",
            ],
        )
        self.lines_fit(text)
        self.assertIn("bluetoothctl --timeout 5 scan on", self.calls())

    def test_pair_by_number_pairs_trusts_and_connects(self):
        self.patchy("scan", "5")
        code, text = self.patchy("pair", "1", "--yes")
        self.assertEqual(code, 0, text)
        self.assertIn("Paired: Field Radio", text)
        self.assertIn("Trusted: it may connect by itself.", text)
        self.assertIn("Connected: Field Radio", text)
        now = device(self, RADIO)
        self.assertTrue(now["Paired"] and now["Trusted"] and now["Connected"])
        self.lines_fit(text)

    def test_pair_by_address_looks_for_it_first(self):
        code, text = self.patchy("pair", RADIO, "--yes")
        self.assertEqual(code, 0, text)
        self.assertIn("Looking for it for 10 seconds. Wait.", text)
        self.assertIn("Paired: Field Radio", text)

    def test_a_pairing_that_fails_is_said(self):
        self.patchy("scan", "5")
        code, text = self.patchy("pair", "Stubborn", "--yes")
        self.assertEqual(code, 1)
        self.assertIn("Fail: not paired: Stubborn Speaker", text)
        self.assertIn("It said: Failed to pair", text)
        self.assertFalse(device(self, STUBBORN).get("Paired"))

    def test_pair_asks_first(self):
        self.patchy("scan", "5")
        code, text = self.patchy("pair", "1")
        self.assertEqual(code, 1)
        self.assertFalse(device(self, RADIO).get("Paired"))

    def test_connect_disconnect_trust(self):
        code, text = self.patchy("connect", "Type", "--yes")
        self.assertEqual(code, 0, text)
        self.assertIn("Connected: Type Board", text)
        self.assertTrue(device(self, BOARD)["Connected"])
        code, text = self.patchy("connect", "Type", "--yes")
        self.assertIn("Already connected: Type Board", text)
        code, text = self.patchy("disconnect", "Blue", "--yes")
        self.assertEqual(code, 0, text)
        self.assertFalse(device(self, HEADSET)["Connected"])
        code, text = self.patchy("trust", "2", "--yes")
        self.assertEqual(code, 0, text)
        self.assertTrue(device(self, BRAILLE)["Trusted"])

    def test_a_connect_that_fails_is_said(self):
        data = self.data("blue.json")
        data["devices"][0]["asleep"] = True
        self.put("blue.json", data)
        code, text = self.patchy("connect", "Type", "--yes")
        self.assertEqual(code, 1)
        self.assertIn("Fail: Type Board did not change.", text)
        self.assertIn("It said: Failed to connect", text)

    def test_forget_needs_the_word_yes_at_a_terminal(self):
        code, text = self.patchy("forget", "Type", "--yes")
        self.assertEqual(code, 1)
        self.assertIn("Fail: refused, there is no terminal.", text)
        code, text = self.typed(["forget", "Type"], ["y"])
        self.assertEqual(code, 1)
        self.assertIsNotNone(device(self, BOARD))
        code, text = self.typed(["forget", "Type"], ["yes"])
        self.assertEqual(code, 0, text)
        self.assertIn("Forgotten: Type Board", text)
        self.assertIsNone(device(self, BOARD))

    def test_visible_opens_a_window_and_puts_the_state_back(self):
        data = self.data("blue.json")
        data["devices"][3]["arrives"] = True
        data["devices"][3].pop("hidden")
        self.put("blue.json", data)
        code, text = self.patchy("visible", "30", "--yes")
        self.assertEqual(code, 0, text)
        self.assertIn("Newly paired: 1", text)
        self.assertIn("1 Field Radio", text)
        control = self.data("blue.json")["controller"]
        self.assertFalse(control["Discoverable"])
        self.assertFalse(control["Pairable"])
        self.assertIn("bluetoothctl discoverable on", self.calls())
        self.assertIn("bluetoothctl pairable off", self.calls())
        self.lines_fit(text)

    def test_visible_leaves_on_what_was_on(self):
        data = self.data("blue.json")
        data["controller"]["Discoverable"] = True
        self.put("blue.json", data)
        code, text = self.patchy("visible", "30", "--yes")
        self.assertIn("Newly paired: none.", text)
        self.assertTrue(self.data("blue.json")["controller"]["Discoverable"])
        self.assertNotIn("bluetoothctl discoverable off", self.calls())

    def test_switched_off_is_said(self):
        data = self.data("blue.json")
        data["controller"]["Powered"] = False
        self.put("blue.json", data)
        code, text = self.patchy("scan")
        self.assertEqual(code, 1)
        self.assertIn("Fail: Bluetooth is switched off.", text)
        code, text = self.patchy("bluetooth")
        self.assertIn("Bluetooth: switched off.", text)

    def test_no_controller_is_said(self):
        self.put("blue.json", {"none": True})
        for word in ("bluetooth", "devices", "nearby"):
            code, text = self.patchy(word)
            self.assertEqual(code, 0)
            self.assertIn("Bluetooth: none.", text)
        code, text = self.patchy("connect", "1", "--yes")
        self.assertEqual(code, 1)


if __name__ == "__main__":
    unittest.main()
