# Roadmap: PlayDiffusion voiceover correction

Goal: given a take and its script, replace the wrong words in place. See STATE.md for the current status.

## Phase 1: Dependency analysis — done
- [x] Dependency tree from upstream `pyproject.toml` (research/dependency-analysis.md)
- [x] Conflicts with ComfyUI: torch 2.6.0 and Python 3.11 pins
- [x] Platform requirement: Linux or macOS only (`fairseq2n`), NVIDIA GPU

## Phase 2: Architecture — done
- [x] Isolated HTTP server, outside ComfyUI's Python
- [x] On Windows the server runs in WSL2 (supersedes the Windows venv of 2026-04-13)

## Phase 4: LEMAS-Edit speech correction node — done

- [x] Node, localhost server, example workflow
- [x] Tested inside ComfyUI; post-voice-changer correction is the documented path
- [ ] Resolve the LEMAS commercial license
- [ ] Reel generator calls the workflow (in that repository)

## Phase 3: PlayDiffusion inpaint path — stopped (English only)
- [x] Fix request defaults, response format, file transfer
- [x] Script Corrector node and splice into the original take
- [x] Unit tests and transport smoke test
- [x] Research Italian-capable alternatives (research/multilingual-speech-editing.md)
- [ ] Owner approves the test of LEMAS-Edit and of sentence regeneration
- [ ] Listening test on the Italian take, plus English control
- [ ] Node for the chosen model; deploy to ComfyUI
- [ ] Real correction in ComfyUI: Italian take, plus English control; save before/after
- [ ] Save the working workflow in `workflows/`

**Done when:** one or two words are replaced on a real take inside ComfyUI and the owner accepts the sound.

## Phase 4: Reel generator integration — proposal written
- [x] Written and kept outside this public repository
- [ ] Owner decides language route and correction order
- [ ] Implement in apzmedia-reel-generator (separate task)

## Later: TTS and voice conversion
- [ ] Test PlayDiffusion TTS and RVC in ComfyUI (code updated, never run)

## Decisions log

| Date | Decision | Context |
|---|---|---|
| 2026-04-12 | Start research project | Auto-install fails on embedded Python |
| 2026-04-13 | Isolated server over HTTP | torch and numpy pins |
| 2026-12-17 | Server in WSL2; audio sent in the request | No Windows build of `fairseq2n` |
| 2026-12-17 | Inpaint first; no automatic installs | Owner's priority and disk constraints |
| 2026-12-17 | Splice edited regions into the original | Upstream re-vocodes the whole clip |
| 2026-12-17 | Do not install PlayDiffusion | Italian is required |
