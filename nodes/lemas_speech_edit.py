"""Re-say one word or span of a voiceover with LEMAS-Edit.

Meant for the final take, after any voice changer: the rest of the recording
stays as it is. The model runs in its own Python environment behind ``lemas_server/server.py``;
this node transcribes for timing, picks the sentence, and splices the result.
"""

import base64
import json
import urllib.error
import urllib.request

import numpy as np
import torch
import torchaudio

from .audio_transcribe import AudioTranscribe
from .speech_edit import locate, sentence_bounds, splice_edit

DEFAULT_URL = "http://127.0.0.1:8766"


def _call(server_url, endpoint, payload=None, timeout=900):
    request = urllib.request.Request(
        f"{server_url.rstrip('/')}/{endpoint}",
        data=None if payload is None else json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8", "replace")
        raise RuntimeError(f"LEMAS server error {error.code}: {detail}") from error
    except urllib.error.URLError as error:
        raise RuntimeError(
            f"LEMAS server not reachable at {server_url}. Start it first: lemas_server/run_server.bat"
        ) from error


class LemasSpeechEdit:
    """Correct a mispronounced word of the final take, keeping the rest of it."""

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "audio": ("AUDIO",),
                "script_text": ("STRING", {
                    "multiline": True,
                    "tooltip": "What the voiceover should say. Write numbers and acronyms as spoken.",
                }),
                "target": ("STRING", {
                    "default": "",
                    "tooltip": "A word of the script to re-say, or a time span in seconds like 1.26-1.58",
                }),
                "seed": ("INT", {"default": 1, "min": 0, "max": 0x7FFFFFFF}),
            },
            "optional": {
                "occurrence": ("INT", {"default": 1, "min": 1, "max": 999,
                                       "tooltip": "Which one, if the script has the word more than once"}),
                "language": ("STRING", {"default": "it"}),
                "whisper_model": (["large-v3", "medium", "small", "base"],),
                "device": (["cuda", "cpu"], {"tooltip": "For the transcription only"}),
                "server_url": ("STRING", {"default": DEFAULT_URL}),
            },
        }

    RETURN_TYPES = ("AUDIO", "AUDIO", "STRING")
    RETURN_NAMES = ("audio", "sentence", "report")
    FUNCTION = "edit"
    CATEGORY = "APZmedia/Audio/Speech Edit"

    def edit(self, audio, script_text, target, seed, occurrence=1, language="it",
             whisper_model="large-v3", device="cuda", server_url=DEFAULT_URL):
        _call(server_url, "health", timeout=10)  # fail before the slow transcription
        rate = audio["sample_rate"]
        take = audio["waveform"][0].cpu().float().numpy()
        mono = take.mean(axis=0)

        _, words_json = AudioTranscribe().transcribe(audio, whisper_model, language, device)
        found = locate(json.loads(words_json), script_text, target, occurrence)
        start, end = sentence_bounds(len(mono) / rate, found)
        word = found["word"]

        sentence = mono[int(start * rate):int(end * rate)]
        reply = _call(server_url, "edit", {
            "pcm_b64": base64.b64encode(sentence.astype(np.float32).tobytes()).decode("ascii"),
            "sample_rate": rate,
            "text": found["text"],
            "span": [max(word[0] - start - 0.1, 0.0), word[1] - start + 0.1],
            "seed": seed,
        })
        pcm = np.frombuffer(base64.b64decode(reply["pcm_b64"]), dtype=np.float32).copy()
        generated = torchaudio.functional.resample(torch.from_numpy(pcm), reply["sample_rate"], rate).numpy()
        region = (start + reply["region"][0], start + reply["region"][1])

        out, gain = splice_edit(take, generated, rate, start, region, word)
        report = (f"'{target}' at {word[0]:.2f}-{word[1]:.2f} s, rewritten {region[0]:.2f}-{region[1]:.2f} s, "
                  f"level gain {gain:.2f}, seed {seed}, {reply['seconds']:.1f} s in the model\n"
                  f"Sentence ({start:.2f}-{end:.2f} s): {found['text']}")
        print(f"[APZmedia LemasSpeechEdit] {report}")

        def as_audio(samples):
            return {"waveform": torch.from_numpy(np.ascontiguousarray(samples))[None], "sample_rate": rate}

        return (as_audio(out), as_audio(out[:, int(start * rate):int(end * rate)]), report)
