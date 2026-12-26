"""The stream words, listen and send, against the stand-ins."""
import unittest

from harness import Case
from make_fixtures import RIG, SPEAKER


class Listen(Case):
    def test_help_and_no_word(self):
        for words in (["listen"], ["listen", "help"]):
            code, text = self.patchy(*words)
            self.assertEqual(code, 0, text)
            self.assertIn("Usage: patchy listen play [MINUTES]", text)
        self.assertEqual(self.changes(), [])

    def test_status_when_quiet(self):
        code, text = self.patchy("listen", "status")
        self.assertEqual(code, 0, text)
        self.assertIn("Not playing on", text)
        self.assertIn("Output: none. Port: 5004.", text)

    def test_play_with_no_output_receives_and_says_so(self):
        code, text = self.patchy("listen", "play", "5")
        self.assertEqual(code, 0, text)
        self.assertIn("Nothing is heard: no output is set.", text)
        runs = self.calls("systemd-run")
        self.assertEqual(len(runs), 1)
        self.assertIn("--unit=patchy-listen", runs[0])
        self.assertIn("RuntimeMaxSec=300", runs[0])
        self.assertIn("-f null -", runs[0])
        sdp = (self.state / "run" / "patchy-listen.sdp").read_text(encoding="utf-8")
        self.assertIn("c=IN IP4 192.0.2.5", sdp)
        self.assertIn("m=audio 5004 RTP/AVP 11", sdp)

    def test_play_on_a_set_output(self):
        self.settings("listen-output " + SPEAKER, "listen-port 6000", "listen-address 192.0.2.77")
        code, text = self.patchy("listen", "play")
        self.assertEqual(code, 0, text)
        self.assertIn("Playing for 60 minutes on", text)
        run = self.calls("systemd-run")[0]
        self.assertIn("-f pulse -device %s " % SPEAKER, run)
        sdp = (self.state / "run" / "patchy-listen.sdp").read_text(encoding="utf-8")
        self.assertIn("c=IN IP4 192.0.2.77", sdp)
        self.assertIn("m=audio 6000 ", sdp)
        self.assertEqual(self.calls("tailscale"), [])
        code, text = self.patchy("listen", "status")
        self.assertIn("Playing on", text)
        code, text = self.patchy("listen", "quiet")
        self.assertIn("Quiet:", text)
        code, text = self.patchy("listen", "quiet")
        self.assertIn("Nothing was playing", text)

    def test_an_output_that_is_not_there_is_refused(self):
        self.settings("listen-output no_such_output")
        code, text = self.patchy("listen", "play")
        self.assertEqual(code, 1)
        self.assertIn("Fail: no output is named no_such_output.", text)
        self.assertEqual(self.calls("systemd-run"), [])

    def test_a_radios_output_is_refused_with_no_terminal(self):
        self.settings("listen-output " + RIG)
        code, text = self.patchy("listen", "play")
        self.assertEqual(code, 1)
        self.assertIn("Fail: refused, there is no terminal.", text)
        self.assertEqual(self.calls("systemd-run"), [])

    def test_a_radios_output_plays_after_the_word_yes(self):
        self.settings("listen-output " + RIG)
        code, text = self.typed(["listen", "play"], ["yes"])
        self.assertEqual(code, 0, text)
        self.assertEqual(len(self.calls("systemd-run")), 1)

    def test_bad_minutes_and_bad_port(self):
        for minutes in ("0", "481", "ten", "007"):
            code, text = self.patchy("listen", "play", minutes)
            self.assertEqual(code, 2, text)
        self.settings("listen-port 80")
        code, text = self.patchy("listen", "play")
        self.assertEqual(code, 2)
        self.assertIn("Fail: the port is a number, 1024 to 65535.", text)
        self.assertEqual(self.calls("systemd-run"), [])

    def test_a_player_that_dies_is_said(self):
        self.mood("unit-dies")
        code, text = self.patchy("listen", "play")
        self.assertEqual(code, 1)
        self.assertIn("Fail: the player did not stay up.", text)

    def test_no_address_is_said(self):
        self.mood("no-tailnet")
        code, text = self.patchy("listen", "play")
        self.assertEqual(code, 1)
        self.assertIn("Fail: no address to listen on.", text)

    def test_start_needs_a_sender_and_asks_it(self):
        code, text = self.patchy("listen", "start")
        self.assertEqual(code, 1)
        self.assertIn("Fail: no sender is set.", text)
        self.settings("listen-sender bench", "remote-command /opt/patchy/patchy")
        code, text = self.patchy("listen", "start", "30")
        self.assertEqual(code, 0, text)
        self.assertIn("bench is sending to", text)
        self.assertEqual(
            self.calls("ssh"),
            ["ssh -n -o BatchMode=yes -o ConnectTimeout=10 bench /opt/patchy/patchy send 192.0.2.5 5004 30"],
        )
        code, text = self.patchy("listen", "stop")
        self.assertEqual(self.calls("ssh")[-1], "ssh -n -o BatchMode=yes -o ConnectTimeout=10 bench /opt/patchy/patchy send stop 192.0.2.5 5004")

    def test_start_goes_quiet_again_when_the_sender_fails(self):
        self.settings("listen-sender bench")
        self.mood("ssh-fails")
        code, text = self.patchy("listen", "start")
        self.assertEqual(code, 1)
        self.assertIn("Fail: bench did not start sending.", text)
        self.assertFalse((self.state / "unit-patchy-listen").exists())

    def test_check_measures_and_plays_nothing(self):
        self.settings("listen-sender bench")
        code, text = self.patchy("listen", "check")
        self.assertEqual(code, 0, text)
        self.assertIn("Received: 441000 samples.", text)
        self.assertIn("Pass: the stream arrives and holds sound.", text)
        self.assertEqual(self.calls("systemd-run"), [])

    def test_check_fails_by_exit_status_too(self):
        self.settings("listen-sender bench")
        self.mood("no-pulse")
        code, text = self.patchy("listen", "check")
        self.assertEqual(code, 1)
        self.mood("nothing-arrives")
        code, text = self.patchy("listen", "check")
        self.assertEqual(code, 1)
        self.assertIn("Fail: nothing arrived on port 5004", text)


class Send(Case):
    def targets(self, *lines):
        path = self.state / "home" / ".config" / "patchy" / "targets"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(line + "\n" for line in lines), encoding="utf-8")

    def test_list_with_none(self):
        code, text = self.patchy("send", "list")
        self.assertEqual(code, 0, text)
        self.assertIn("Devices to send to: none listed.", text)
        self.assertIn("Sending now: nothing.", text)

    def test_send_by_name_then_list_then_stop(self):
        self.targets("# made up", "phone 192.0.2.10 8090", "desk 192.0.2.11 5004 desk")
        code, text = self.patchy("send", "phone", "15")
        self.assertEqual(code, 0, text)
        self.assertIn("Sending to 192.0.2.10 port 8090.", text)
        self.assertIn("On the device, open rtp://@:8090 in VLC.", text)
        run = self.calls("systemd-run")[0]
        self.assertIn("--unit=patchy-send-8090-192-0-2-10", run)
        self.assertIn("RuntimeMaxSec=900", run)
        self.assertIn("-i @DEFAULT_MONITOR@ ", run)
        self.assertIn("rtp://192.0.2.10:8090?pkt_size=1000", run)
        code, text = self.patchy("send", "list")
        self.assertIn("phone\ndesk", text)
        self.assertIn("Sending now:\n192.0.2.10 port 8090", text)
        code, text = self.patchy("send", "stop", "phone")
        self.assertIn("Stopped: sending to 192.0.2.10 port 8090.", text)
        code, text = self.patchy("send", "stop", "phone")
        self.assertIn("Nothing was sending", text)

    def test_a_listener_is_told_to_play_and_to_go_quiet(self):
        self.targets("desk 192.0.2.11 5004 desk")
        code, text = self.patchy("send", "desk")
        self.assertEqual(code, 0, text)
        self.assertEqual(self.calls("ssh"), ["ssh -n -o BatchMode=yes -o ConnectTimeout=10 desk patchy listen play 60"])
        self.patchy("send", "stop", "desk")
        self.assertEqual(self.calls("ssh")[-1], "ssh -n -o BatchMode=yes -o ConnectTimeout=10 desk patchy listen quiet")

    def test_a_listener_that_fails_stops_the_sender_again(self):
        self.targets("desk 192.0.2.11 5004 desk")
        self.mood("ssh-fails")
        code, text = self.patchy("send", "desk")
        self.assertEqual(code, 1)
        self.assertIn("Sending is stopped again.", text)
        self.assertFalse((self.state / "unit-patchy-send-5004-192-0-2-11").exists())

    def test_a_set_source_and_another_server(self):
        self.settings("send-source %s.monitor" % SPEAKER, "send-server unix:/tmp/other/native")
        code, text = self.patchy("send", "192.0.2.10", "8090")
        self.assertEqual(code, 0, text)
        run = self.calls("systemd-run")[0]
        self.assertIn("--setenv=PULSE_SERVER=unix:/tmp/other/native", run)
        self.assertIn("-i %s.monitor " % SPEAKER, run)

    def test_a_radios_source_is_refused_with_no_terminal(self):
        self.settings("send-source %s.monitor" % RIG)
        code, text = self.patchy("send", "192.0.2.10", "8090")
        self.assertEqual(code, 1)
        self.assertIn("Fail: refused, there is no terminal.", text)
        self.assertEqual(self.calls("systemd-run"), [])

    def test_bad_words_are_refused(self):
        self.targets("phone 192.0.2.10 8090")
        for words in (["nobody"], ["192.0.2.10"], ["192.0.2.10", "80"], ["192.0.2.10", "8090", "999"], ["phone", "0"], ["1..2", "8090"]):
            with self.subTest(words=words):
                code, text = self.patchy("send", *words)
                self.assertIn(code, (1, 2), text)
                self.assertIn("Fail:", text)
        self.assertEqual(self.calls("systemd-run"), [])


if __name__ == "__main__":
    unittest.main()
