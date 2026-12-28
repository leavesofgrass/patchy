"""A reader that leaves early, as head does, gets no complaint from patchy."""
import os
import subprocess

from harness import REPO, Case


class ReaderLeaves(Case):
    def cut_short(self, *args):
        """Run patchy into a pipe nobody reads. Returns (status, complaints)."""
        read_end, write_end = os.pipe()
        os.close(read_end)
        try:
            done = subprocess.run(
                ["sh", str(REPO / "patchy"), *args],
                stdin=subprocess.DEVNULL,
                stdout=write_end,
                stderr=subprocess.PIPE,
                env=self.env,
                text=True,
                timeout=60,
            )
        finally:
            os.close(write_end)
        return done.returncode, done.stderr

    def test_a_closed_pipe_brings_no_complaint(self):
        for words in (["radios"], ["outputs"], ["help"], ["status"]):
            with self.subTest(words=words):
                status, complaints = self.cut_short(*words)
                self.assertEqual(complaints, "", complaints)
                self.assertIn(status, (0, 1))

    def test_a_reading_word_still_prints_and_passes(self):
        status, text = self.patchy("radios")
        self.assertEqual(status, 0, text)
        self.assertNotEqual(text.strip(), "")
