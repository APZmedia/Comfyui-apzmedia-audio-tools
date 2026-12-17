"""Unit tests for the torch-free parts of the correction path.

Run: python -m unittest discover -s tests
"""

import importlib
import pathlib
import sys
import types
import unittest

import numpy as np

NODES = pathlib.Path(__file__).resolve().parents[1] / "nodes"


def _load_package(name):
    """Load a node module that imports its neighbours, without ComfyUI or torch."""
    package = types.ModuleType("apz_nodes")
    package.__path__ = [str(NODES)]
    sys.modules.setdefault("apz_nodes", package)
    return importlib.import_module(f"apz_nodes.{name}")


script_diff = _load_package("script_diff")
speech_edit = _load_package("speech_edit")


def timed(*words):
    return [{"word": w, "start": i * 0.5, "end": i * 0.5 + 0.4} for i, w in enumerate(words)]


class ScriptDiffTest(unittest.TestCase):
    def test_case_and_punctuation_are_ignored(self):
        self.assertEqual(script_diff.word_key("Ciao,"), script_diff.word_key("ciao!"))

    def test_accents_matter(self):
        self.assertNotEqual(script_diff.word_key("e"), script_diff.word_key("è"))

    def test_split_apostrophes_are_merged(self):
        words = script_diff._merge_split_words(timed("l'", "audio"))
        self.assertEqual([(w["word"], w["start"], w["end"]) for w in words], [("l'audio", 0.0, 0.9)])


class SpeechEditTest(unittest.TestCase):
    SCRIPT = "Ciao a tutti. Una cosa piuttosto semplice! Fine."
    WORDS = timed("Ciao", "a", "tutti", "Una", "cosa", "ciuttosto", "semplice", "Fine")

    def test_word_target_picks_its_script_sentence(self):
        found = speech_edit.locate(self.WORDS, self.SCRIPT, "piuttosto")
        self.assertEqual(found["text"], "Una cosa piuttosto semplice!")
        self.assertEqual((found["first"], found["last"]), (3, 6))
        self.assertEqual(found["word"], (2.5, 2.9))

    def test_span_target(self):
        found = speech_edit.locate(self.WORDS, self.SCRIPT, "2.6-2.8")
        self.assertEqual((found["text"], found["word"]), ("Una cosa piuttosto semplice!", (2.6, 2.8)))

    def test_sentence_is_cut_mid_pause(self):
        found = speech_edit.locate(self.WORDS, self.SCRIPT, "piuttosto")
        start, end = speech_edit.sentence_bounds(4.0, found)
        self.assertAlmostEqual(start, 1.45)
        self.assertAlmostEqual(end, 3.45)

    def test_bad_targets_are_explained(self):
        for target, occurrence in (("assente", 1), ("piuttosto", 2), ("", 1), ("3-2", 1)):
            with self.assertRaises(ValueError):
                speech_edit.locate(self.WORDS, self.SCRIPT, target, occurrence)

    def test_splice_keeps_the_rest_and_matches_the_word_level(self):
        rate = 1000
        take = np.full((2, 4000), 0.1, dtype=np.float32)
        out, gain = speech_edit.splice_edit(
            take, np.full(2000, 0.4, dtype=np.float32), rate, 1.0, (1.5, 2.2), (1.7, 2.0))
        self.assertAlmostEqual(gain, 0.25, places=2)
        np.testing.assert_array_equal(out[:, :1480], take[:, :1480])
        np.testing.assert_array_equal(out[:, 2220:], take[:, 2220:])
        np.testing.assert_allclose(out[:, 1700:2000], 0.1, rtol=0.02)


if __name__ == "__main__":
    unittest.main()
