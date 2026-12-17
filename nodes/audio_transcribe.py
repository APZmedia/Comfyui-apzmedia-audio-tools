import io
import json
import os

import torch

from .play_diffusion_utils import audio_to_wav_bytes

# Module-level cache — Whisper models are large; keep them alive between runs.
_WHISPER_CACHE: dict = {}


def _whisper_models_dir() -> str:
    """Return the Whisper model directory, creating it if needed.

    Set APZ_WHISPER_DIR to keep the weights on another drive.
    """
    override = os.environ.get("APZ_WHISPER_DIR")
    if override:
        os.makedirs(override, exist_ok=True)
        return override
    try:
        import folder_paths
        path = os.path.join(folder_paths.models_dir, "whisper")
    except ImportError:
        path = os.path.join(os.path.dirname(__file__), "..", "models", "whisper")

    os.makedirs(path, exist_ok=True)
    return os.path.abspath(path)


def _local_settings():
    """Machine paths from the optional, untracked local_settings.json of this node pack."""
    path = os.path.join(os.path.dirname(__file__), "..", "local_settings.json")
    if not os.path.isfile(path):
        return {}
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def _whisper_source(model_size, settings):
    """A local model folder if one is configured, else the name to download."""
    folder = settings.get("whisper_models_dir")
    if folder and os.path.isfile(os.path.join(folder, model_size, "model.bin")):
        return os.path.join(folder, model_size)
    return model_size


class AudioTranscribe:
    """Transcribe audio with word-level timestamps using a local Whisper model.

    No OpenAI API key required.  Model weights are downloaded automatically to
    ComfyUI's models/whisper/ folder on first use.
    """

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "audio": ("AUDIO",),
                "model_size": (["tiny", "base", "small", "medium", "large-v3"],),
            },
            "optional": {
                "language": ("STRING", {
                    "default": "en",
                    "tooltip": (
                        "ISO-639-1 language code (e.g. 'en', 'es'). "
                        "Leave blank for auto-detect."
                    ),
                }),
                "device": (["cuda", "cpu"],),
            },
        }

    RETURN_TYPES = ("STRING", "STRING")
    RETURN_NAMES = ("transcript", "word_times_json")
    FUNCTION = "transcribe"
    CATEGORY = "APZmedia/Audio/PlayDiffusion"

    def transcribe(self, audio, model_size, language="en", device="cuda"):
        try:
            from faster_whisper import WhisperModel
        except ImportError as exc:
            raise ImportError(
                "faster-whisper is not installed.\n"
                "Install it with:  pip install faster-whisper"
            ) from exc

        if device == "cuda" and not torch.cuda.is_available():
            print("[APZmedia] CUDA not available — falling back to CPU for Whisper")
            device = "cpu"

        settings = _local_settings()
        dll_dir = settings.get("cuda_dll_dir")  # where cublas64_12.dll is, if torch ships another CUDA
        if device == "cuda" and dll_dir and dll_dir not in os.environ["PATH"]:
            os.environ["PATH"] += os.pathsep + dll_dir

        cache_key = (model_size, device)
        if cache_key not in _WHISPER_CACHE:
            download_root = _whisper_models_dir()
            compute_type = "float16" if device == "cuda" else "int8"
            print(f"[APZmedia] Loading Whisper '{model_size}' on {device} "
                  f"(models → {download_root}) ...")
            _WHISPER_CACHE[cache_key] = WhisperModel(
                _whisper_source(model_size, settings),
                device=device,
                compute_type=compute_type,
                download_root=download_root,
            )

        whisper = _WHISPER_CACHE[cache_key]

        # faster-whisper also accepts a file-like object, so nothing touches disk.
        recording = io.BytesIO(audio_to_wav_bytes(audio))

        lang = language.strip() or None
        segments, _info = whisper.transcribe(
            recording,
            language=lang,
            word_timestamps=True,
        )

        transcript_parts: list[str] = []
        word_times: list[dict] = []

        for segment in segments:
            text = segment.text.strip()
            if text:
                transcript_parts.append(text)
            if segment.words:
                for w in segment.words:
                    word_times.append({
                        "word": w.word.strip(),
                        "start": round(float(w.start), 3),
                        "end": round(float(w.end), 3),
                    })

        transcript = " ".join(transcript_parts)
        word_times_json = json.dumps(word_times, indent=2)
        return (transcript, word_times_json)
