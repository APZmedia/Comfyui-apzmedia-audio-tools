"""Build PlayDiffusion inpaint inputs from a timed transcript and the script."""

import json

from .script_diff import diff_script


class PlayDiffusionScriptCorrector:
    """Mark every word where the take differs from the script."""

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "word_times_json": ("STRING", {
                    "multiline": True,
                    "default": "[]",
                    "tooltip": "Word timestamps from Audio Transcribe (timing reference only)",
                }),
                "script_text": ("STRING", {
                    "multiline": True,
                    "tooltip": "The text the voiceover should say. Write numbers and "
                               "acronyms the way they are spoken.",
                }),
            },
            "optional": {
                "force_words": ("STRING", {
                    "default": "",
                    "tooltip": "Words to re-say even if transcribed correctly, comma "
                               "separated. Use word=respelling to steer pronunciation.",
                }),
            },
        }

    RETURN_TYPES = ("STRING", "STRING", "STRING", "STRING", "INT")
    RETURN_NAMES = ("input_text", "output_text", "word_times_json", "report", "change_count")
    FUNCTION = "correct"
    CATEGORY = "APZmedia/Audio/PlayDiffusion"

    def correct(self, word_times_json, script_text, force_words=""):
        input_text, output_text, timed, changes = diff_script(
            json.loads(word_times_json or "[]"), script_text, force_words
        )
        report = "\n".join(
            f"{c['type']} @ {c['start']}s: '{c['heard']}' -> '{c['say']}'" for c in changes
        ) or "No differences between the take and the script."
        print(f"[APZmedia ScriptCorrector]\n{report}")
        return (input_text, output_text, json.dumps(timed, ensure_ascii=False),
                report, len(changes))
