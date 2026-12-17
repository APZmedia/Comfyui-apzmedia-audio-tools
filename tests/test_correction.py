"""Unit tests for the torch-free parts of the correction path.

Run: python -m unittest discover -s tests
"""

import importlib.util
import pathlib
import unittest

import numpy as np

NODES = pathlib.Path(__file__).resolve().parents[1] / "nodes"


def _load(name):
    spec = importlib.util.spec_from_file_location(name, NODES / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


script_diff = _load("script_diff")
splice = _load("splice")


def timed(*words):
    return [{"word": w, "start": i * 0.5, "end": i * 0.5 + 0.4} for i, w in enumerate(words)]


class ScriptDiffTest(unittest.TestCase):
    def test_case_and_punctuation_are_not_changes(self):
        source, target, _, changes = script_diff.diff_script(
            timed("Ciao,", "mondo"), "ciao mondo!")
        self.assertEqual(source, target)
        self.assertEqual(changes, [])

    def test_only_the_wrong_word_differs(self):
        source, target, words, changes = script_diff.diff_script(
            timed("La", "nostra", "cassa,", "è", "qui"), "La nostra casa è qui.")
        self.assertEqual(source, "La nostra cassa, è qui")
        self.assertEqual(target, "La nostra casa è qui")
        self.assertEqual(len(words), 5)
        self.assertEqual([(c["heard"], c["say"]) for c in changes], [("cassa,", "casa")])

    def test_accents_are_changes(self):
        *_, changes = script_diff.diff_script(timed("e"), "è")
        self.assertEqual(len(changes), 1)

    def test_split_apostrophes_are_merged(self):
        source, target, words, changes = script_diff.diff_script(
            timed("l'", "audio"), "L’audio")
        self.assertEqual((source, target, changes), ("l'audio", "l'audio", []))
        self.assertEqual((words[0]["start"], words[0]["end"]), (0.0, 0.9))

    def test_forced_word_gets_a_placeholder_and_respelling(self):
        source, target, words, changes = script_diff.diff_script(
            timed("con", "Acme"), "con Acme", "acme=Àcme")
        self.assertEqual(source, "con zzredo0")
        self.assertEqual(target, "con Àcme")
        self.assertEqual(words[1]["real"], "Acme")
        self.assertEqual(changes[0]["type"], "forced")

    def test_word_and_timing_counts_match_after_insert_and_delete(self):
        source, _, words, changes = script_diff.diff_script(
            timed("uno", "ehm", "due"), "uno due tre")
        self.assertEqual(len(source.split()), len(words))
        self.assertEqual([c["type"] for c in changes], ["delete", "insert"])

    def test_empty_inputs_are_rejected(self):
        with self.assertRaises(ValueError):
            script_diff.diff_script([], "ciao")
        with self.assertRaises(ValueError):
            script_diff.diff_script(timed("ciao"), " ... ")


class SpliceTest(unittest.TestCase):
    rate = 1000  # 20 samples per frame

    def test_later_edits_are_shifted_by_earlier_length_changes(self):
        chunks = [{"start_frame": 10, "end_frame": 20, "n_frames": 15},
                  {"start_frame": 40, "end_frame": 45, "n_frames": 2}]
        self.assertEqual(splice.map_chunks(chunks), [(10, 20, 10, 25), (40, 45, 44, 46)])

    def test_split_chunks_cannot_be_mapped(self):
        self.assertIsNone(splice.map_chunks(
            [{"start_frame": 0, "end_frame": None, "n_frames": 800}]))

    def test_audio_outside_the_edit_is_untouched(self):
        original = np.ones((2, 2000), np.float32)
        generated = np.full((1, 2100), 5.0, np.float32)
        out = splice.splice(original, generated, self.rate, [(20, 30, 20, 35)], fade_ms=20)
        self.assertEqual(out.shape, (2, 2100))  # 200 samples became 300
        np.testing.assert_array_equal(out[:, :390], 1.0)
        np.testing.assert_array_equal(out[:, 410:690], 5.0)
        np.testing.assert_array_equal(out[:, 710:], 1.0)

    def test_edits_at_both_ends_keep_the_expected_length(self):
        original = np.ones((1, 1000), np.float32)
        generated = np.full((1, 1000), 2.0, np.float32)
        out = splice.splice(original, generated, self.rate,
                            [(0, 5, 0, 5), (45, 50, 45, 50)])
        self.assertEqual(out.shape, (1, 1000))


if __name__ == "__main__":
    unittest.main()
