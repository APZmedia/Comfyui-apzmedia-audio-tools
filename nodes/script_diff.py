"""Script-as-truth diff between a timed transcript and the voiceover script.

The transcript is only a timing reference. Every word that differs from the
script (after ignoring case and punctuation) is marked for re-generation;
every other word is passed through byte-identical so PlayDiffusion leaves it
alone. Pure Python on purpose: no torch, so it can be unit tested anywhere.
"""

import difflib
import re

_APOSTROPHES = str.maketrans({"’": "'", "‘": "'", "`": "'"})
PLACEHOLDER = "zzredo"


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


def parse_force_words(force_words):
    """Parse "Acme, Zeta=Dzeta" into {key: respelling or None}."""
    forced = {}
    for item in re.split(r"[,\n]", force_words or ""):
        word, _, respelling = item.partition("=")
        if word_key(word):
            forced[word_key(word)] = respelling.strip() or None
    return forced


def diff_script(word_times, script_text, force_words=""):
    """Return (input_text, output_text, timed_words, changes).

    ``force_words`` re-generates words that the transcription heard as correct
    but that sound wrong, optionally with a phonetic respelling. Such a word
    gets a placeholder on the input side (so the model sees a difference) and
    keeps its real spelling in the ``real`` field of the timed word.
    """
    words = _merge_split_words(word_times)
    script = [t for t in script_text.split() if word_key(t)]
    if not words:
        raise ValueError("The transcription has no timed words.")
    if not script:
        raise ValueError("The script text is empty.")

    forced = parse_force_words(force_words)
    matcher = difflib.SequenceMatcher(
        a=[word_key(w["word"]) for w in words],
        b=[word_key(t) for t in script],
        autojunk=False,
    )

    source, target, timed, changes = [], [], [], []
    placeholders = 0
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            for word, token in zip(words[i1:i2], script[j1:j2]):
                key = word_key(token)
                if key in forced:
                    fake = f"{PLACEHOLDER}{placeholders}"
                    placeholders += 1
                    spoken = forced[key] or word["word"]
                    source.append(fake)
                    target.append(spoken)
                    timed.append({**word, "word": fake, "real": word["word"]})
                    changes.append({"type": "forced", "heard": word["word"], "say": spoken,
                                    "start": word["start"], "end": word["end"]})
                else:
                    source.append(word["word"])
                    target.append(word["word"])
                    timed.append(word)
            continue

        said = [forced.get(word_key(t)) or t for t in script[j1:j2]]
        source.extend(w["word"] for w in words[i1:i2])
        timed.extend(words[i1:i2])
        target.extend(said)
        changes.append({
            "type": tag,
            "heard": " ".join(w["word"] for w in words[i1:i2]),
            "say": " ".join(said),
            "start": words[i1]["start"] if i1 < len(words) else words[-1]["end"],
            "end": words[i2 - 1]["end"] if i2 > i1 else None,
        })

    return " ".join(source), " ".join(target), timed, changes
