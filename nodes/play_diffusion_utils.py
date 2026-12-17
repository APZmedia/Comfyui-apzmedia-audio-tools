import numpy as np
import torch

from .wav import wav_bytes


def audio_to_wav_bytes(audio_dict):
    """Encode the first item of a ComfyUI AUDIO batch as WAV bytes."""
    waveform = audio_dict["waveform"]
    if waveform.dim() == 3:
        waveform = waveform[0]  # (batch, channels, samples) -> (channels, samples)
    return wav_bytes(waveform.cpu().float().numpy(), audio_dict["sample_rate"])


def pcm_to_audio_dict(sample_rate, pcm_array):
    """Convert mono int16 PlayDiffusion output to a ComfyUI AUDIO dict."""
    audio_float = pcm_array.astype(np.float32) / 32768.0
    return {"waveform": torch.from_numpy(audio_float)[None, None, :], "sample_rate": sample_rate}
