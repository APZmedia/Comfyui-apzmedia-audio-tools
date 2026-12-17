# State

**Updated:** 2026-12-17
**Priority:** word correction (inpaint) of a voiceover against its script. TTS and RVC come after.
**Current phase:** LEMAS-Edit node (`APZ_LemasSpeechEdit`) built and tested inside ComfyUI. The owner picked correction after the voice changer. Open: LEMAS commercial license, and the reel generator integration (not started here).

## Real status

### LEMAS speech edit (current)

- Node, localhost server and example workflow (`workflows/lemas_speech_edit.json`); 16 unit tests pass.
- Tested in ComfyUI on a real Italian take: matches the owner-approved file (correlation 0.999 on the word), rest of the take unchanged.
- The server must be started by hand; nothing starts it with ComfyUI.

### PlayDiffusion (parked)

Before this update no PlayDiffusion node could have completed a call, and nothing had been run end to end.

| Item | State |
|---|---|
| Server install | Never possible on Windows: `fairseq2n` has no Windows wheel, and PlayDiffusion needs Python 3.11 |
| Inpaint / TTS defaults | Fixed in code: guidance 3.0 and ratio 3.5 were outside upstream limits |
| Server responses | Fixed in code: raw bytes inside JSON could not be serialised |
| `requirements.txt` | Fixed: it installed PlayDiffusion into ComfyUI's Python |
| `install.py` | Removed: syntax error, and it started a large install by itself |
| Writing WAV in ComfyUI | Fixed: `torchaudio.save` fails on this install (torchcodec cannot load FFmpeg) |
| Script-versus-take correction | New: PlayDiffusion Script Corrector node |
| Keeping the rest of the take | New: regenerated regions are spliced into the original |
| Unit tests | 11 pass (`python -m unittest discover -s tests`) |
| Transport smoke test | Passed with real nodes and server, stand-in model |
| Real model inference | **Not run** |
| Test inside ComfyUI | **Not run**; node not deployed (absent from `custom_nodes`) |

## Risks and open questions

1. **Language.** The model is English only (model card `language: en`). The target voiceovers are Italian. Test Italian first, with an English control to separate a language failure from a bug.
2. **Upstream is archived** (2026-06-11). Dependencies are pinned to commits.
3. `nodes/audio_upload.py` still calls `torchaudio.load`, which likely fails here too. Not part of the correction path.
