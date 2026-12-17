"""Connect to the PlayDiffusion server and load the model."""

from .play_diffusion_client import DEFAULT_URL, PlayDiffusionClient


class PlayDiffusionLoader:
    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {"server_url": ("STRING", {"default": DEFAULT_URL})}}

    RETURN_TYPES = ("PLAY_DIFFUSION_CLIENT",)
    RETURN_NAMES = ("client",)
    FUNCTION = "load_model"
    CATEGORY = "APZmedia/Audio/PlayDiffusion"

    def load_model(self, server_url):
        client = PlayDiffusionClient(server_url)
        client.load()
        return (client,)
