#!/usr/bin/env bash
# Start the server. PLAYDIFFUSION_MODELS selects where the weights are cached.
set -euo pipefail
venv="${PLAYDIFFUSION_VENV:-$HOME/playdiffusion-venv}"
here="$(cd "$(dirname "$0")" && pwd)"
exec "$venv/bin/python" "$here/server.py" \
  --models-dir "${PLAYDIFFUSION_MODELS:-$HOME/playdiffusion-models}" "$@"
