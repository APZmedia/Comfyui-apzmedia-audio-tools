#!/usr/bin/env python3
"""LEMAS-Edit HTTP server, run with the Python of its own environment.

Standard library HTTP only, so nothing has to be installed beyond LEMAS-Edit
itself. Audio travels both ways as base64 float32 mono PCM, so the server never
needs ComfyUI's file system. Listens on localhost.
"""

import argparse
import base64
import json
import pathlib
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

_model = None
_lock = threading.Lock()  # one GPU, one request at a time


def load_model(models):
    global _model
    if _model is None:
        from lemas_tts.api import TTS

        _model = TTS(
            model="multilingual_grl",
            ckpt_file=str(models / "ckpts/multilingual_grl/multilingual_grl.safetensors"),
            vocab_file=str(models / "data/multilingual_grl/vocab.txt"),
            vocoder_local_path=str(models / "ckpts/vocos-mel-24khz"),
            use_prosody_encoder=False, ode_method="euler", use_ema=True, frontend="phone", device="cuda")
    return _model


def edit(models, request):
    import numpy
    import torch
    import torchaudio
    from lemas_tts.infer.edit_multilingual import gen_wav_multilingual

    tts = load_model(models)
    samples = numpy.frombuffer(base64.b64decode(request["pcm_b64"]), dtype=numpy.float32).copy()
    segment = torchaudio.functional.resample(
        torch.from_numpy(samples), int(request["sample_rate"]), tts.target_sample_rate)
    span = (float(request["span"][0]), float(request["span"][1]))

    began = time.time()
    out, _ = gen_wav_multilingual(
        tts, segment, tts.target_sample_rate, request["text"], [span], speed=1.0, nfe_step=32,
        cfg_strength=5.0, sway_sampling_coef=3.0, ref_ratio=1.0, seed=int(request["seed"]))
    pcm = out.detach().float().cpu().numpy()
    return {
        "sample_rate": tts.target_sample_rate,
        "pcm_b64": base64.b64encode(pcm.astype("float32").tobytes()).decode("ascii"),
        # The upstream routine widens the span by 0.1 s on each side.
        "region": [max(span[0] - 0.1, 0.0), span[1] + 0.1],
        "seconds": round(time.time() - began, 2),
    }


def make_handler(models):
    class Handler(BaseHTTPRequestHandler):
        def _reply(self, status, body):
            data = json.dumps(body).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            if self.path == "/health":
                self._reply(200, {"status": "ok", "model_loaded": _model is not None})
            else:
                self._reply(404, {"error": "unknown endpoint"})

        def do_POST(self):
            # A browser page cannot send this content type across origins without a preflight.
            if self.path != "/edit" or self.headers.get("Content-Type") != "application/json":
                self._reply(404, {"error": "unknown endpoint"})
                return
            try:
                request = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                with _lock:
                    self._reply(200, edit(models, request))
            except Exception as error:  # the node shows this message
                import traceback
                traceback.print_exc()
                self._reply(500, {"error": f"{type(error).__name__}: {error}"})

    return Handler


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lemas-repo", required=True, type=pathlib.Path, help="Clone of LEMAS-Edit")
    parser.add_argument("--models", required=True, type=pathlib.Path, help="LEMAS pretrained_models folder")
    parser.add_argument("--port", type=int, default=8766)
    args = parser.parse_args()
    sys.path.insert(0, str(args.lemas_repo))
    print(f"LEMAS-Edit server on http://127.0.0.1:{args.port} (the model loads on the first edit)", flush=True)
    ThreadingHTTPServer(("127.0.0.1", args.port), make_handler(args.models)).serve_forever()


if __name__ == "__main__":
    main()
