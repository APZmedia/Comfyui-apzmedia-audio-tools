#!/usr/bin/env bash
# Create the server venv. Linux or WSL2 only (fairseq2 has no Windows build).
# Needs: uv, git, libsndfile1, an NVIDIA GPU visible to nvidia-smi.
# Downloads several GB of packages. Model weights (~10 GB) come on first load.
set -euo pipefail
venv="${PLAYDIFFUSION_VENV:-$HOME/playdiffusion-venv}"
here="$(cd "$(dirname "$0")" && pwd)"
uv venv --python 3.11 "$venv"
# Upstream depends on syllables without a commit; override it with our pinned one.
grep '^syllables ' "$here/requirements.txt" > "$venv/overrides.txt"
uv pip install --python "$venv/bin/python" --override "$venv/overrides.txt" -r "$here/requirements.txt"
echo "Done. Start the server with: bash $here/run_server.sh"
