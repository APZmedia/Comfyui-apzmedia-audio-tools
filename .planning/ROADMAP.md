# Roadmap: voiceover correction

Goal: given a take and its script, replace the wrong words in place. See STATE.md for the current status.

## Phase 1: PlayDiffusion analysis — done, later dropped
Dependencies and platform requirements (research/dependency-analysis.md).

## Phase 2: PlayDiffusion architecture and inpaint path — dropped
Removed on 2026-12-17: PlayDiffusion is English only and Italian is required.

## Phase 3: Italian-capable model — done
- [x] Research (research/multilingual-speech-editing.md)
- [x] LEMAS-Edit and sentence regeneration compared by ear on one real take

## Phase 4: LEMAS-Edit speech correction node — done
- [x] Node, localhost server, example workflow
- [x] Tested inside ComfyUI; post-voice-changer correction is the documented path
- [ ] Resolve the LEMAS commercial license

## Phase 5: Reel generator integration — proposal written
- [ ] Reel generator calls the workflow (in that repository)

## Decisions log

| Date | Decision | Context |
|---|---|---|
| 2026-04-12 | Start research project | Auto-install fails on embedded Python |
| 2026-04-13 | Isolated server over HTTP | torch and numpy pins |
| 2026-12-17 | Drop PlayDiffusion and remove its nodes | English only; Italian is required |
| 2026-12-17 | LEMAS-Edit behind a localhost server | Own environment, nothing installed into ComfyUI |
| 2026-12-17 | Correct after the voice changer | Owner's pick by ear |
