"""HTTP client for the isolated PlayDiffusion server.

The server runs on Linux (WSL2 on Windows) because fairseq2 has no Windows
build, so audio travels in the request body instead of as file paths. The
node never starts or installs anything: see playdiffusion_server/.
"""

import base64
import json
import urllib.error
import urllib.request

import numpy as np

DEFAULT_URL = "http://127.0.0.1:8765"
# The first call downloads ~10 GB of weights and loads them.
LOAD_TIMEOUT = 3600
INFERENCE_TIMEOUT = 900


class PlayDiffusionClient:
    def __init__(self, base_url=DEFAULT_URL):
        self.base_url = base_url.rstrip("/")

    def _request(self, endpoint, data=None, timeout=10):
        request = urllib.request.Request(
            f"{self.base_url}/{endpoint}",
            data=None if data is None else json.dumps(data).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as error:
            detail = error.read().decode("utf-8", "replace")
            raise RuntimeError(f"PlayDiffusion server error {error.code}: {detail}") from error
        except urllib.error.URLError as error:
            raise RuntimeError(
                f"PlayDiffusion server not reachable at {self.base_url}.\n"
                "Start it first (on Windows, inside WSL):\n"
                "  bash playdiffusion_server/run_server.sh"
            ) from error

    def load(self):
        """Check the server is up and load the model (slow the first time)."""
        self._request("health")
        self._request("load", data={}, timeout=LOAD_TIMEOUT)

    @staticmethod
    def encode(wav_bytes):
        return base64.b64encode(wav_bytes).decode("ascii")

    def run(self, endpoint, payload):
        """Call an inference endpoint and return (sample_rate, int16 pcm, chunks)."""
        response = self._request(endpoint, data=payload, timeout=INFERENCE_TIMEOUT)
        pcm = np.frombuffer(base64.b64decode(response["pcm_b64"]), dtype=np.int16).copy()
        return response["sample_rate"], pcm, response.get("chunks")
