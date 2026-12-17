"""Generate speech from text in a reference speaker's voice."""

from .play_diffusion_inpaint import _sampling_inputs, sampling_payload
from .play_diffusion_utils import audio_to_wav_bytes, pcm_to_audio_dict


class PlayDiffusionTTS:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "client": ("PLAY_DIFFUSION_CLIENT",),
                "reference_audio": ("AUDIO",),
                "output_text": ("STRING", {"multiline": True}),
            },
            "optional": _sampling_inputs(),
        }

    RETURN_TYPES = ("AUDIO",)
    RETURN_NAMES = ("audio",)
    FUNCTION = "tts"
    CATEGORY = "APZmedia/Audio/PlayDiffusion"

    def tts(self, client, reference_audio, output_text, **sampling):
        sample_rate, pcm, _ = client.run("tts", {
            "voice_b64": client.encode(audio_to_wav_bytes(reference_audio)),
            "output_text": output_text,
            **sampling_payload(sampling),
        })
        return (pcm_to_audio_dict(sample_rate, pcm),)
