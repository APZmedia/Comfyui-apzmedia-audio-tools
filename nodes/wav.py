"""WAV encoding with the standard library.

torchaudio.save needs torchcodec and FFmpeg shared libraries, which fail to
load on some ComfyUI Portable installs.
"""

import io
import wave

import numpy as np


def wav_bytes(samples, sample_rate):
    """Encode a float array (channels, samples) as 16-bit PCM WAV."""
    pcm = (np.clip(samples, -1.0, 1.0) * 32767.0).astype("<i2")
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wav:
        wav.setnchannels(pcm.shape[0])
        wav.setsampwidth(2)
        wav.setframerate(int(sample_rate))
        wav.writeframes(pcm.T.tobytes())
    return buffer.getvalue()


def audio_to_wav_bytes(audio):
    """Encode the first item of a ComfyUI AUDIO batch as WAV bytes."""
    waveform = audio["waveform"]
    if waveform.dim() == 3:
        waveform = waveform[0]  # (batch, channels, samples) -> (channels, samples)
    return wav_bytes(waveform.cpu().float().numpy(), audio["sample_rate"])
