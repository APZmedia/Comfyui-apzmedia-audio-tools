import os

# ── Register model sub-directories with ComfyUI ───────────────────────────
try:
    import folder_paths
    for _sub in ("whisper",):
        _path = os.path.join(folder_paths.models_dir, _sub)
        os.makedirs(_path, exist_ok=True)
        folder_paths.add_model_folder_path(_sub, _path)
except Exception:
    pass  # folder_paths not available in all ComfyUI builds — safe to ignore
# ──────────────────────────────────────────────────────────────────────────

from .nodes.audio_upload import AudioUpload
from .nodes.speech_length_calculator import SpeechLengthCalculator
from .nodes.audio_waveform_image import AudioWaveformImage
from .nodes.audio_equalizer import AudioEqualizer

from .nodes.lemas_speech_edit import LemasSpeechEdit

from .nodes.audio_transcribe import AudioTranscribe

NODE_CLASS_MAPPINGS = {
    "APZ_AudioUpload": AudioUpload,
    "APZ_SpeechLengthCalculator": SpeechLengthCalculator,
    "APZ_AudioWaveformImage": AudioWaveformImage,
    "APZ_AudioEqualizer": AudioEqualizer,
    "APZ_LemasSpeechEdit": LemasSpeechEdit,
    "APZ_AudioTranscribe": AudioTranscribe,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "APZ_AudioUpload": "Audio Upload",
    "APZ_SpeechLengthCalculator": "Speech Length Calculator",
    "APZ_AudioWaveformImage": "Audio Waveform Image",
    "APZ_AudioEqualizer": "🎚️ Audio Equalizer",
    "APZ_LemasSpeechEdit": "Speech Edit (LEMAS)",
    "APZ_AudioTranscribe": "Audio Transcribe (Whisper)",
}

# Enable JavaScript extensions
WEB_DIRECTORY = "./web"

__all__ = ["NODE_CLASS_MAPPINGS", "NODE_DISPLAY_NAME_MAPPINGS", "WEB_DIRECTORY"]
