"""Replace words in existing speech audio with PlayDiffusion."""

import json

import torch
import torchaudio

from .play_diffusion_utils import audio_to_wav_bytes, pcm_to_audio_dict
from .splice import map_chunks, splice


def _sampling_inputs():
    """Controls shared by inpaint and TTS, with PlayDiffusion's own limits."""
    return {
        "num_steps": ("INT", {"default": 30, "min": 1, "max": 100}),
        "temperature": ("FLOAT", {"default": 1.0, "min": 0.0, "max": 1.0, "step": 0.05}),
        "diversity": ("FLOAT", {"default": 1.0, "min": 0.0, "max": 1.0, "step": 0.05}),
        "guidance": ("FLOAT", {"default": 0.5, "min": 0.0, "max": 1.0, "step": 0.05}),
        "rescale": ("FLOAT", {"default": 0.7, "min": 0.0, "max": 1.0, "step": 0.05}),
        "topk": ("INT", {"default": 25, "min": 1, "max": 100}),
        "audio_token_syllable_ratio": ("FLOAT", {
            "default": 0.0, "min": 0.0, "max": 25.0, "step": 0.1,
            "tooltip": "Speaking pace. 0 = measure it from the take; otherwise 5 to 25.",
        }),
    }


def sampling_payload(kwargs):
    """Map node widget values to the server request fields."""
    ratio = kwargs.pop("audio_token_syllable_ratio", 0.0)
    kwargs["init_temp"] = kwargs.pop("temperature", 1.0)
    kwargs["init_diversity"] = kwargs.pop("diversity", 1.0)
    kwargs["audio_token_syllable_ratio"] = max(ratio, 5.0) if ratio > 0 else None
    return kwargs


class PlayDiffusionInpaint:
    """Replace only the words that differ between input_text and output_text."""

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "client": ("PLAY_DIFFUSION_CLIENT",),
                "audio": ("AUDIO",),
                "input_text": ("STRING", {"multiline": True,
                                          "tooltip": "What the take says now"}),
                "output_text": ("STRING", {"multiline": True,
                                           "tooltip": "What it should say"}),
                "word_times_json": ("STRING", {"multiline": True, "default": "[]"}),
            },
            "optional": {
                **_sampling_inputs(),
                "crossfade_ms": ("FLOAT", {"default": 20.0, "min": 0.0, "max": 200.0}),
            },
        }

    RETURN_TYPES = ("AUDIO", "AUDIO")
    RETURN_NAMES = ("audio", "model_audio")
    FUNCTION = "inpaint"
    CATEGORY = "APZmedia/Audio/PlayDiffusion"

    def inpaint(self, client, audio, input_text, output_text, word_times_json,
                crossfade_ms=20.0, **sampling):
        if input_text.split() == output_text.split():
            return (audio, audio)

        sample_rate, pcm, chunks = client.run("inpaint", {
            "audio_b64": client.encode(audio_to_wav_bytes(audio)),
            "input_text": input_text,
            "output_text": output_text,
            "word_times": json.loads(word_times_json or "[]"),
            **sampling_payload(sampling),
        })
        model_audio = pcm_to_audio_dict(sample_rate, pcm)

        regions = map_chunks(chunks or [])
        if not regions:
            print("[APZmedia] Edit too long to splice; returning the full model output.")
            return (model_audio, model_audio)

        original_rate = audio["sample_rate"]
        generated = torchaudio.functional.resample(
            model_audio["waveform"][0], sample_rate, original_rate
        )
        spliced = splice(audio["waveform"][0].cpu().float().numpy(), generated.numpy(),
                         original_rate, regions, crossfade_ms)
        result = {"waveform": torch.from_numpy(spliced.copy())[None], "sample_rate": original_rate}
        return (result, model_audio)
