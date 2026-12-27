"""patchy where there is no systemd, as inside a container, and with
another sound server, as a socket mounted into a container gives.

The stand-in ffmpeg stays up until it is stopped, as the real one does.
"""
import unittest

from harness import Case
from make_fixtures import RIG, SPEAKER

SOCKET = "unix:/run/host-sound/native"


class DirectJobs(Case):
    # No systemd-run, no systemctl, no journalctl: a container has none.
    stand_ins = ("pactl", "bluetoothctl", "pw-link", "ffmpeg", "ssh", "tailscale")

    def setUp(self):
        super().setUp()
        self.mood("ffmpeg-stays")
        self.addCleanup(self.quiet)

    def quiet(self):
        self.patchy("listen", "quiet")
        self.patchy("send", "stop", "192.0.2.10", "8090")

    def test_send_runs_directly_and_stops(self):
        code, text = self.patchy("send", "192.0.2.10", "8090", "5")
        self.assertEqual(code, 0, text)
        self.assertIn("Sending to 192.0.2.10 port 8090.", text)
        sent = [line for line in self.calls("ffmpeg ") if "rtp://192.0.2.10:8090" in line]
        self.assertEqual(len(sent), 1, self.calls())
        code, text = self.patchy("send", "list")
        self.assertIn("Sending now:\n192.0.2.10 port 8090", text)
        code, text = self.patchy("send", "stop", "192.0.2.10", "8090")
        self.assertIn("Stopped: sending to 192.0.2.10 port 8090.", text)
        code, text = self.patchy("send", "list")
        self.assertIn("Sending now: nothing.", text)
        code, text = self.patchy("send", "stop", "192.0.2.10", "8090")
        self.assertIn("Nothing was sending", text)

    def test_sending_again_replaces_the_sender(self):
        self.patchy("send", "192.0.2.10", "8090")
        code, text = self.patchy("send", "192.0.2.10", "8090")
        self.assertEqual(code, 0, text)
        code, text = self.patchy("send", "list")
        self.assertEqual(text.count("192.0.2.10 port 8090"), 1, text)

    def test_listen_runs_directly_and_goes_quiet(self):
        self.settings("listen-output " + SPEAKER, "listen-address 0.0.0.0")
        code, text = self.patchy("listen", "play", "5")
        self.assertEqual(code, 0, text)
        self.assertIn("Playing for 5 minutes on", text)
        code, text = self.patchy("listen", "status")
        self.assertIn("Playing on", text)
        self.assertIn("Since: ", text)
        code, text = self.patchy("listen", "quiet")
        self.assertIn("Quiet:", text)
        code, text = self.patchy("listen", "status")
        self.assertIn("Not playing on", text)
        code, text = self.patchy("listen", "quiet")
        self.assertIn("Nothing was playing", text)

    def test_a_sender_that_dies_is_said(self):
        (self.state / "ffmpeg-stays").unlink()
        self.env["PATCHY_SETTLE"] = "1"
        code, text = self.patchy("send", "192.0.2.10", "8090")
        self.assertEqual(code, 1)
        self.assertIn("Fail: the sender did not stay up.", text)

    def test_a_radio_rule_holds_here_too(self):
        self.settings("send-source %s.monitor" % RIG)
        code, text = self.patchy("send", "192.0.2.10", "8090")
        self.assertEqual(code, 1, text)
        self.assertEqual([line for line in self.calls("ffmpeg ") if "rtp://" in line], [])


class OtherSoundServer(Case):
    def test_the_setting_reaches_every_sound_command(self):
        self.settings("sound-server " + SOCKET)
        code, text = self.patchy("outputs")
        self.assertEqual(code, 0, text)
        self.assertIn("server-for-pactl " + SOCKET, self.calls())
        code, text = self.patchy("status")
        self.assertIn("Sound server used:\n" + SOCKET, text)

    def test_without_it_nothing_is_set(self):
        self.patchy("outputs")
        self.assertEqual(self.calls("server-for-pactl"), [])
        code, text = self.patchy("status")
        self.assertNotIn("Sound server used:", text)

    def test_the_environment_wins_over_the_setting(self):
        self.settings("sound-server " + SOCKET)
        self.env["PULSE_SERVER"] = "unix:/run/other/native"
        self.patchy("outputs")
        self.assertIn("server-for-pactl unix:/run/other/native", self.calls())

    def test_the_sender_and_the_player_use_it(self):
        self.settings("sound-server " + SOCKET, "listen-output " + SPEAKER)
        code, text = self.patchy("send", "192.0.2.10", "8090")
        self.assertEqual(code, 0, text)
        self.assertIn("--setenv=PULSE_SERVER=" + SOCKET, self.calls("systemd-run")[0])
        code, text = self.patchy("listen", "play")
        self.assertEqual(code, 0, text)
        self.assertIn("--setenv=PULSE_SERVER=" + SOCKET, self.calls("systemd-run")[1])

    def test_send_server_still_wins_for_the_sender(self):
        self.settings("sound-server " + SOCKET, "send-server unix:/run/speech/native")
        code, text = self.patchy("send", "192.0.2.10", "8090")
        self.assertIn("--setenv=PULSE_SERVER=unix:/run/speech/native", self.calls("systemd-run")[0])


if __name__ == "__main__":
    unittest.main()
