#!/usr/bin/env python3
"""PlayDiffusion HTTP server, run in its own Linux venv (WSL2 on Windows).

Audio arrives as base64 WAV and leaves as base64 int16 mono PCM, so the server
never needs to see the ComfyUI machine's file system.
"""

import argparse
import base64
import os
import tempfile
import threading
from contextlib import contextmanager
from typing import Optional

import uvicorn
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI(title="PlayDiffusion ComfyUI Bridge")

_model = None
_lock = threading.Lock()  # one GPU, one request at a time


class Sampling(BaseModel):
    output_text: str
    num_steps: int = 30
    init_temp: float = 1.0
    init_diversity: float = 1.0
    guidance: float = 0.5
    rescale: float = 0.7
    topk: int = 25
    audio_token_syllable_ratio: Optional[float] = None


class InpaintRequest(Sampling):
    audio_b64: str
    input_text: str
    word_times: list


class TTSRequest(Sampling):
    voice_b64: str


class RVCRequest(BaseModel):
    source_b64: str
    target_b64: str


def _get_model():
    global _model
    if _model is None:
        # Imported late so HF_HUB_CACHE is set before huggingface_hub loads.
        from playdiffusion import PlayDiffusion
        _model = PlayDiffusion(device="cuda")
    return _model


@contextmanager
def _wav_files(*encoded):
    with tempfile.TemporaryDirectory() as folder:
        paths = []
        for index, data in enumerate(encoded):
            paths.append(os.path.join(folder, f"{index}.wav"))
            with open(paths[-1], "wb") as wav:
                wav.write(base64.b64decode(data))
        yield paths


def _reply(sample_rate, pcm, chunks=None):
    return {
        "sample_rate": sample_rate,
        "pcm_b64": base64.b64encode(pcm.astype("int16").tobytes()).decode("ascii"),
        "chunks": chunks,
    }


def _clean_word_times(word_times):
    """Spell timed words the way upstream spells the input text they align to.

    Upstream transliterates and strips the text but not the timed words, so any
    accent or punctuation would silently drop that word's timestamps.
    """
    from unidecode import unidecode

    cleaned = []
    for entry in word_times:
        word = "".join(c for c in unidecode(entry["word"]) if c.isalnum() or c in "'-")
        if word:
            cleaned.append({**entry, "word": word})
    return cleaned


@contextmanager
def _traced(model, restore, chunks):
    """Record the edited regions and swap force-word placeholders back.

    ``restore`` maps a placeholder to the real word so the model is never asked
    to read the placeholder as context.
    """
    ratio = model.calculate_audio_token_syllable_ratio
    frames = model.calculate_diff_frames

    def patched_ratio(word_times):
        return ratio([{**w, "word": restore.get(w["word"], w["word"])} for w in word_times])

    def patched_frames(merged, text_align, *args):
        reference = text_align.references[0]
        reference[:] = [restore.get(word, word) for word in reference]
        diffs = frames(merged, text_align, *args)
        chunks.extend({"start_frame": d.start_frame, "end_frame": d.end_frame,
                       "n_frames": d.n_frames} for d in diffs)
        return diffs

    model.calculate_audio_token_syllable_ratio = patched_ratio
    model.calculate_diff_frames = patched_frames
    try:
        yield
    finally:
        del model.calculate_audio_token_syllable_ratio
        del model.calculate_diff_frames


def _guarded(call):
    with _lock:
        try:
            return call()
        except Exception as error:
            raise HTTPException(status_code=500, detail=f"{type(error).__name__}: {error}")


@app.get("/health")
def health():
    return {"status": "ok", "model_loaded": _model is not None}


@app.post("/load")
def load():
    _guarded(_get_model)
    return {"status": "ok"}


@app.post("/inpaint")
def inpaint(request: InpaintRequest):
    def call():
        from playdiffusion import InpaintInput

        model = _get_model()
        word_times = _clean_word_times(request.word_times)
        restore = {w["word"]: w["real"] for w in word_times if "real" in w}
        chunks = []
        fields = request.model_dump(exclude={"audio_b64", "word_times"})
        with _wav_files(request.audio_b64) as (audio,), _traced(model, restore, chunks):
            result = model.inpaint(InpaintInput(audio=audio, input_word_times=word_times, **fields))
        return _reply(*result, chunks)

    return _guarded(call)


@app.post("/tts")
def tts(request: TTSRequest):
    def call():
        from playdiffusion import TTSInput

        fields = request.model_dump(exclude={"voice_b64"})
        with _wav_files(request.voice_b64) as (voice,):
            return _reply(*_get_model().tts(TTSInput(voice=voice, **fields)))

    return _guarded(call)


@app.post("/rvc")
def rvc(request: RVCRequest):
    def call():
        from playdiffusion import RVCInput

        with _wav_files(request.source_b64, request.target_b64) as (source, target):
            return _reply(*_get_model().rvc(RVCInput(source_speech=source, target_voice=target)))

    return _guarded(call)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--models-dir", help="Hugging Face cache for the weights")
    args = parser.parse_args()
    if args.models_dir:
        os.environ["HF_HUB_CACHE"] = args.models_dir
    uvicorn.run(app, host=args.host, port=args.port)
