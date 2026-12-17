# State

**Updated:** 2026-12-17
**Priority:** word correction of a voiceover against its script.
**Current phase:** LEMAS-Edit node (`APZ_LemasSpeechEdit`) built and tested inside ComfyUI. The owner picked correction after the voice changer. Open: LEMAS commercial license, and the reel generator integration (not started here).

## Real status

### LEMAS speech edit (current)

- Node, localhost server and example workflow (`workflows/lemas_speech_edit.json`); 8 unit tests pass.
- Tested in ComfyUI on a real Italian take: matches the owner-approved file (correlation 0.999 on the word), rest of the take unchanged.
- The server must be started by hand; nothing starts it with ComfyUI.

### PlayDiffusion (removed)

Dropped on 2026-12-17 by the owner's decision: the model is English only and the voiceovers are Italian. Its nodes, server, install steps and the utility nodes built only for it (Word Replacer, Audio Region Selector) were removed; git history keeps them.

## Risks and open questions

1. **LEMAS license** for commercial use is unresolved.
2. The LEMAS server is started by hand; a node run fails until it is up.
3. `nodes/audio_upload.py` still calls `torchaudio.load`, which likely fails on ComfyUI Portable. Not part of the correction path.
