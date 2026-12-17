# APZmedia Audio Tools

## Overview

A set of ComfyUI nodes for audio and audio-adjacent work — things that are annoyingly absent from the default node library and that you'd otherwise solve with a calculator and a spreadsheet.

[![ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/pabloapz)

---

## Installation

### Via ComfyUI Manager (recommended)

Search for **APZmedia Audio Tools** in ComfyUI Manager and click Install. The PlayDiffusion server is a separate, manual setup (see below).

### Manual

```bash
cd ComfyUI/custom_nodes
git clone https://github.com/APZmedia/comfyui-apzmedia-audio-tools.git
cd comfyui-apzmedia-audio-tools
pip install -r requirements.txt
```

Restart ComfyUI. Nodes appear under the **APZmedia/Audio** and **APZmedia/Audio/PlayDiffusion** categories.

---

## Nodes

### Speech Edit (LEMAS) — fix one word of a voiceover

Re-says one mispronounced word or time span and keeps the rest of the take. **Run it on the final take, after any voice changer.** It also works on the voice changer's input, but then the whole take has to be converted again. Output outside the rewritten region (about 0.7 s for one word) is the input, sample for sample.

| Input | Meaning |
|---|---|
| `audio` | The take |
| `script_text` | What it should say. Transcription is only used for timing |
| `target` | A word of the script, or a span in seconds such as `1.26-1.58` |
| `seed` | Try a few; they sound different. The example workflow uses 2 |
| `occurrence` | Which one, if the word appears more than once |
| `language`, `whisper_model`, `device` | For the transcription |
| `server_url` | The LEMAS server |

Outputs: the corrected `audio`, the corrected `sentence` alone, and a `report`.

Transcription writes the correct word even when it was mispronounced, so you choose the word; it cannot be detected. Listen to the result.

An example workflow is in [`workflows/lemas_speech_edit.json`](workflows/lemas_speech_edit.json).

#### LEMAS server setup

The model runs outside ComfyUI, so nothing is installed into ComfyUI's Python.

1. Install [LEMAS-Edit](https://github.com/LEMAS-Project/LEMAS-Edit) in its own virtual environment and download its `multilingual_grl` checkpoint, vocabulary and Vocos vocoder. Tested with commit `03868a2`, Python 3.10, torch 2.1.0 (cu121) on Windows.
2. Set `LEMAS_PYTHON`, `LEMAS_REPO` and `LEMAS_MODELS`, then run `lemas_server\run_server.bat`. The nodes never start or install anything.

Check the LEMAS license terms before commercial use.

Optional `local_settings.json` in this folder (not tracked):

```json
{
  "whisper_models_dir": "D:\\models\\whisper",
  "cuda_dll_dir": "C:\\path\\to\\lemas-venv\\Lib\\site-packages\\torch\\lib"
}
```

`whisper_models_dir` holds one folder per model size (`large-v3/model.bin`). `cuda_dll_dir` is needed if transcription on CUDA reports that `cublas64_12.dll` is missing.

### PlayDiffusion — Speech Inpainting

> **Status: not yet tested end to end.** PlayDiffusion is trained on English only.

Nodes wrapping [PlayHT/PlayDiffusion](https://github.com/playht/PlayDiffusion) (archived upstream), a diffusion model that edits specific words in existing speech.

#### Server setup

The model runs in a separate HTTP server, outside ComfyUI's Python. Its `fairseq2` dependency has no Windows build, so on Windows the server runs inside WSL2. From a WSL shell with `uv`, `git`, `libsndfile1` and GPU access:

```bash
bash playdiffusion_server/setup_linux.sh   # several GB of packages
PLAYDIFFUSION_MODELS=/mnt/d/AI_models/playdiffusion bash playdiffusion_server/run_server.sh
```

The first model load downloads about 10.3 GB of weights. The nodes never install or start anything by themselves.

#### PlayDiffusion Loader

Connects to the server (`server_url`, default `http://127.0.0.1:8765`) and loads the model.

#### PlayDiffusion Script Corrector

Compares a timed transcript with the script and marks the words to re-say. The transcript is only a timing reference; case and punctuation are ignored.

- **word_times_json** — from Audio Transcribe
- **script_text** — what the take should say, with numbers and acronyms written as spoken
- **force_words** — words to re-say even though they were transcribed correctly, such as `Acme=ak-mee`
- **report** — the list of differences; read it before trusting the result

#### PlayDiffusion Inpaint

Regenerates only the words that differ between `input_text` and `output_text`.

- **audio** — the regenerated regions spliced into your original recording with a short crossfade
- **model_audio** — PlayDiffusion's full output, which re-synthesises the entire clip
- **num_steps / temperature / diversity / guidance / rescale / topk** — sampling controls, with upstream defaults
- **audio_token_syllable_ratio** — speaking pace; 0 measures it from the take

**Category:** `APZmedia/Audio/PlayDiffusion`

---

#### PlayDiffusion TTS

Synthesises speech from text in the voice of a reference speaker. No voice training required — a short reference clip is enough.

- **reference_audio** — clip of the target voice (a few seconds is sufficient)
- **output_text** — text to synthesise

**Category:** `APZmedia/Audio/PlayDiffusion`

---

#### PlayDiffusion Voice Conversion

Transfers the timbre of a target voice onto source speech without altering the words.

- **source_audio** — the speech whose content you want to keep
- **target_voice** — the voice you want it to sound like

**Category:** `APZmedia/Audio/PlayDiffusion`

---

### PlayDiffusion Utilities

#### Audio Transcribe (Whisper)

Transcribes audio with word-level timestamps using a local [faster-whisper](https://github.com/SYSTRAN/faster-whisper) model. No internet connection or API key required after the first download. Models are stored in `ComfyUI/models/whisper/`.

- **model_size** — `tiny` / `base` / `small` / `medium` / `large-v3` (trade off speed vs accuracy)
- **language** — ISO-639-1 code (e.g. `en`, `es`) or leave blank to auto-detect
- **device** — `cuda` or `cpu`

Outputs a plain **transcript** string and a **word_times_json** string:
```json
[
  { "word": "hello", "start": 0.04, "end": 0.32 },
  { "word": "world", "start": 0.36, "end": 0.72 }
]
```

**Category:** `APZmedia/Audio/PlayDiffusion`

---

#### Word Replacer

Takes a transcript and its word timestamps, replaces a phrase, and produces everything the PlayDiffusion Inpaint node needs in one step.

- **original_phrase** — the word or phrase to replace (case-insensitive, multi-word supported)
- **replacement_phrase** — what to replace it with
- Outputs **input_text**, **output_text**, **word_times_json** (passthrough), and the **region_start_ms** / **region_end_ms** of the replaced region for the Audio Region Selector

**Category:** `APZmedia/Audio/PlayDiffusion`

---

#### Audio Region Selector

Visualises the inpaint region on a waveform and provides interactive controls for fine-tuning the selection. Useful for inspecting and manually adjusting the region before running inpainting.

**Interactive JS widget (in the node UI):**
- Canvas showing a timeline with a draggable red region (drag the handles or the shaded area)
- Word buttons — click any word from the timestamp JSON to snap the region to that word's timing
- All four controls stay in sync:
  - `region_start_ms` / `region_end_ms` — position in milliseconds
  - `region_start_frame` / `region_end_frame` — position in frames (converted via the `fps` input)

**Static IMAGE output:** a waveform preview with the selected region highlighted in red and word tick marks at the top — useful for logging or visual confirmation downstream.

**Category:** `APZmedia/Audio/PlayDiffusion`

---

### Typical Correction Workflow

```
[Load Audio] ─► [Audio Transcribe] ─► word_times_json
                                            │
                   script_text ─► [PlayDiffusion Script Corrector]
                                            │ input_text, output_text, word_times_json
[PlayDiffusion Loader] ─► client ─► [PlayDiffusion Inpaint] ─► [Save Audio]
```

For a single manual swap, use Word Replacer in place of the Script Corrector.

---

### Audio Utility Nodes

#### Speech Length Calculator

Takes a script, counts the spoken words, and tells you how many frames and seconds that speech will occupy at slow, average, and fast delivery speeds — before you book the studio or animate a single frame.

Only text inside quotation marks is counted as spoken. Everything outside is stage direction, action lines, or notes to yourself, and the node correctly does not care about any of it.

- Supports straight double quotes `"..."`, single quotes `'...'`, and smart/curly quotes `"..."` `'...'`
- **Custom separator override** — define any symbol (e.g. `|`) to mark spoken sections instead of using quotes
- **Ignore smart quotes** toggle
- WPM inputs for all three speeds (defaults: 100 / 130 / 160)
- Additional time padding for pauses, breaths, or silence
- FPS input for frame count calculation (1–240)
- Optional `text_input` connector — pipe text from another node

**Category:** `APZmedia/Audio/speech`

---

#### Audio Waveform Image

Renders an audio file as a waveform bar image — the kind you see in messaging apps. Useful for audio previews, UI mockups, or anywhere you need a visual representation of sound.

- **Steps** — number of bars
- **Mode:** `mirror` (symmetrical) or `half` (baseline style)
- **Orientation:** `horizontal` or `vertical`
- Background and foreground colors as hex strings
- Amplitude is peak-normalised; multi-channel audio is mixed to mono

**Category:** `APZmedia/Audio`

---

#### Audio Equalizer

A parametric EQ node with a visual DaVinci Resolve-style curve editor. Up to 6 bands; each band is draggable on a frequency × gain canvas.

- Filter types: peak, low shelf, high shelf, low pass, high pass
- Double-click the canvas to add a band; right-click to cycle filter type; scroll wheel to adjust Q
- Outputs processed audio at the same sample rate as the input

**Category:** `APZmedia/Audio`

---

## Model Storage

| Model | Location | Size |
|---|---|---|
| PlayDiffusion weights | `PLAYDIFFUSION_MODELS` on the server | ~10 GB |
| Whisper tiny | `ComfyUI/models/whisper/` | ~75 MB |
| Whisper base | `ComfyUI/models/whisper/` | ~145 MB |
| Whisper small | `ComfyUI/models/whisper/` | ~460 MB |
| Whisper medium | `ComfyUI/models/whisper/` | ~1.5 GB |
| Whisper large-v3 | `ComfyUI/models/whisper/` | ~3 GB |

Models are downloaded on first use. Set `APZ_WHISPER_DIR` to move the Whisper weights. PlayDiffusion fetches from [PlayHT/PlayDiffusion](https://huggingface.co/PlayHT/PlayDiffusion) on HuggingFace; Whisper fetches from the faster-whisper repository.

---

## Dependencies

Installed automatically via `requirements.txt`:

- [`faster-whisper`](https://github.com/SYSTRAN/faster-whisper) — local Whisper transcription

PlayDiffusion itself is installed only in the server venv (`playdiffusion_server/requirements.txt`).

Already present in any ComfyUI environment:

- `torch` / `torchaudio` / `numpy` / `Pillow`

---

## License

MIT — use it, adapt it, don't blame us.

## Author

**Pablo Apiolazza** — [APZmedia](https://github.com/APZmedia)

## Support

If these nodes saved you time or a miscalculated voiceover budget, consider buying me a coffee.

[![ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/pabloapz)

Issues and feature requests: [GitHub repository](https://github.com/APZmedia/comfyui-apzmedia-audio-tools)
