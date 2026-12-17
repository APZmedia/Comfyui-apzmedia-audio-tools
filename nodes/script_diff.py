"""Compare the words of a timed transcript with the words of the script.

Pure Python on purpose: no torch, so it can be unit tested anywhere.
"""

import re

_APOSTROPHES = str.maketrans({"’": "'", "‘": "'", "`": "'"})


def word_key(token):
    """Comparison key: case, punctuation and apostrophe style are ignored.

    Accents are kept: in Italian or Spanish they change the word.
    """
    token = token.translate(_APOSTROPHES).casefold()
    return re.sub(r"[^\w']|_", "", token).strip("'")


def _merge_split_words(word_times):
    """Join Whisper entries split at an apostrophe ("l'" + "audio")."""
    merged = []
    for entry in word_times:
        word = str(entry.get("word", "")).strip().translate(_APOSTROPHES)
        if not word_key(word):
            continue
        if merged and (word.startswith("'") or merged[-1]["word"].endswith("'")):
            merged[-1]["word"] += word
            merged[-1]["end"] = entry.get("end")
            continue
        merged.append({"word": word, "start": entry.get("start"), "end": entry.get("end")})
    return merged
