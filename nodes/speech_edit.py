"""Choose what to regenerate and put it back into the take.

Pure numpy, so it can be unit tested without torch or a model. The transcript is
only a timing reference; the words come from the script.
"""

import difflib
import re

import numpy as np

from .script_diff import _merge_split_words, word_key

SPAN_PATTERN = re.compile(r"^\s*(\d+(?:\.\d+)?)\s*-\s*(\d+(?:\.\d+)?)\s*$")
SENTENCE_END = re.compile(r"[.!?…][\"'»”)\]]*$")


def parse_target(target):
    """``"1.26-1.58"`` is a span in seconds; anything else is a script word."""
    match = SPAN_PATTERN.match(target or "")
    if match:
        start, end = float(match[1]), float(match[2])
        if end <= start:
            raise ValueError("The target span must end after it starts.")
        return None, (start, end)
    if not word_key(target or ""):
        raise ValueError("Give a target: a word from the script, or a span like 1.26-1.58.")
    return word_key(target), None


def script_sentences(script_text):
    """Script tokens and, for each, the index of the sentence it belongs to."""
    tokens, sentence_of, sentence = [], [], 0
    for token in script_text.split():
        if word_key(token):
            tokens.append(token)
            sentence_of.append(sentence)
        if SENTENCE_END.search(token):
            sentence += 1
    return tokens, sentence_of


def locate(word_times, script_text, target, occurrence=1):
    """Find the target in the take and the script sentence around it.

    Returns a dict with ``text`` (the sentence as written in the script),
    ``first``/``last`` (indices of its words in ``words``), ``words`` and
    ``word`` (start, end of the part to re-say, in seconds of the take).
    """
    words = _merge_split_words(word_times)
    tokens, sentence_of = script_sentences(script_text)
    if not words:
        raise ValueError("The transcription has no timed words.")
    if not tokens:
        raise ValueError("The script text is empty.")

    matcher = difflib.SequenceMatcher(
        a=[word_key(w["word"]) for w in words], b=[word_key(t) for t in tokens], autojunk=False)
    heard = {}  # script token index -> transcript word indices
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            heard.update({j: [i1 + j - j1] for j in range(j1, j2)})
        elif tag == "replace":
            heard.update({j: list(range(i1, i2)) for j in range(j1, j2)})

    key, span = parse_target(target)
    if key:
        found = [j for j, token in enumerate(tokens) if word_key(token) == key]
        if not found:
            raise ValueError(f"'{target}' is not a word of the script.")
        if not 1 <= occurrence <= len(found):
            raise ValueError(f"'{target}' appears {len(found)} time(s) in the script.")
        index = found[occurrence - 1]
        if index not in heard:
            raise ValueError(f"'{target}' was not found in the audio. Give its time span instead.")
        span = (words[heard[index][0]]["start"], words[heard[index][-1]]["end"])
    else:
        overlapping = [j for j, ids in heard.items()
                       if any(words[i]["start"] < span[1] and words[i]["end"] > span[0] for i in ids)]
        if not overlapping:
            raise ValueError("No script word is spoken in that time span.")
        index = min(overlapping)

    members = [j for j in range(len(tokens)) if sentence_of[j] == sentence_of[index]]
    ids = sorted({i for j in members for i in heard.get(j, [])})
    return {"text": " ".join(tokens[j] for j in members), "first": ids[0], "last": ids[-1],
            "words": words, "word": span}


def sentence_bounds(duration, found):
    """Cut the sentence in the middle of the pauses around it."""
    words, first, last = found["words"], found["first"], found["last"]
    start = 0.0 if first == 0 else (words[first - 1]["end"] + words[first]["start"]) / 2
    end = duration if last + 1 >= len(words) else (words[last]["end"] + words[last + 1]["start"]) / 2
    return start, min(end, duration)


def _rms(x):
    return float(np.sqrt(np.mean(np.square(x)))) if x.size else 0.0


def splice_edit(original, generated, rate, offset, region, word, fade_ms=10.0):
    """Put the regenerated region into the take and match its level.

    ``original`` is (channels, samples). ``generated`` is the mono model output
    for the sentence, already at ``rate``, starting ``offset`` seconds into the
    take. ``region`` is what the model rewrote and ``word`` the part that was
    wrong, both in seconds of the take. Returns (audio, gain). Samples outside
    the region and its crossfades are returned unchanged.
    """
    total = original.shape[-1]
    fade = int(rate * fade_ms / 1000)
    model = np.zeros(total, dtype=np.float32)
    begin = int(offset * rate)
    length = min(len(generated), total - begin)
    model[begin:begin + length] = generated[:length]

    a = int(region[0] * rate)
    b = min(int(region[1] * rate), begin + length, total)
    positions = np.arange(total)
    mix = np.interp(positions, [a - fade, a + fade, b - fade, b + fade], [0.0, 1.0, 1.0, 0.0]).astype(np.float32)
    mix[begin + length:] = 0.0
    out = original * (1.0 - mix) + model * mix

    # The model tends to say the new word louder than the take around it.
    wa = max(int((word[0] - 0.06) * rate), 0)
    wb = min(int((word[1] + 0.04) * rate), total)
    before, after = _rms(original[:, wa:wb]), _rms(out[:, wa:wb])
    gain = before / after if before > 1e-4 and after > 1e-4 else 1.0
    ramp = int(0.025 * rate)
    envelope = np.interp(positions, [wa - ramp, wa, wb, wb + ramp], [1.0, gain, gain, 1.0])
    return (out * envelope).astype(np.float32), gain
