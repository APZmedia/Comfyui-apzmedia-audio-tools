"""Convert speech to a target voice without changing the words."""

from .play_diffusion_utils import audio_to_wav_bytes, pcm_to_audio_dict


class PlayDiffusionRVC:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "client": ("PLAY_DIFFUSION_CLIENT",),
                "source_audio": ("AUDIO",),
                "target_voice": ("AUDIO",),
            }
        }

    RETURN_TYPES = ("AUDIO",)
    RETURN_NAMES = ("audio",)
    FUNCTION = "voice_conversion"
    CATEGORY = "APZmedia/Audio/PlayDiffusion"

    def voice_conversion(self, client, source_audio, target_voice):
        sample_rate, pcm, _ = client.run("rvc", {
            "source_b64": client.encode(audio_to_wav_bytes(source_audio)),
            "target_b64": client.encode(audio_to_wav_bytes(target_voice)),
        })
        return (pcm_to_audio_dict(sample_rate, pcm),)
