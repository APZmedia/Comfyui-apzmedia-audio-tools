# Research: Italian-capable speech editing

**Date:** 2026-12-17. Desk research from repositories, model cards and papers. Nothing was installed, downloaded or run, so no quality claim below has been checked by ear.

**Need:** replace a few words inside an existing voiceover take, in Italian, keeping the voice and leaving the rest untouched.

**Background:** PlayDiffusion is English only.

## How "in place" these models are

None of the open models edits the waveform in place. They regenerate a masked span (or the whole clip) and then re-decode the clip through their own codec or vocoder. To keep the rest of the take untouched, splice only the edited region back into the original. `nodes/splice.py` already does that splice, and `nodes/script_diff.py` already finds the words to change; neither depends on PlayDiffusion, though each model needs its own region mapping.

## Candidates

| Candidate | Editing | Italian | License, commercial use | Weights / VRAM | Windows | Maturity, ComfyUI |
|---|---|---|---|---|---|---|
| **LEMAS-Edit, flow matching** (`multilingual_grl`) | Masked span you choose by time; whole segment re-vocoded at 24 kHz | **Yes**: model card and README list it | Weights tagged CC BY 4.0; **initialisation source and non-commercial training data unresolved** (see below) | 1.4 GB needed (9.9 GB full repo). VRAM not published | No `fairseq2` or other blocker found in the imports; not run. Its pinned `requirements.txt` includes Linux-only NVIDIA packages, so install a trimmed set | Last push 2026-03, 22 stars. No editing node (a community node does TTS only) |
| LEMAS-Edit, autoregressive | Masked codec tokens | Yes (7 languages) | **Risk**: the paper says it is warm-started from VoiceCraft, whose weights are CC BY-NC-SA | 7.0 GB | As above | As above |
| **VoiceCraft-X** | Word-level edit, needs Montreal Forced Aligner | **Yes**, strongest evidence: listening tests on Italian edits close to the original | **CC BY-NC 4.0. No commercial use** without the authors' permission | 3.6 GB needed. VRAM not published | Likely WSL (MFA via conda) | Last push 2025-11, research code, no node |
| **Tencent AuK** (1.5B) | Instruction: replace / insert / remove | **Not stated.** Published evaluation and examples are Chinese and English | MIT, commercial use allowed | 6.8 GB plus encoders. 17 to 25 GB peak VRAM measured by the authors (5 s clip) | Not verified | 2026-09, active, official and community ComfyUI nodes |
| **FireRedTTS3-Instruct** | Instruction edit | **Doubtful.** 24 languages applies to the Base cloning model; editing is evaluated on Chinese and English only, and a ComfyUI wrapper reports Instruct cloning fails outside those | Apache 2.0 | 8.5 + 3.8 GB (about 7 GB in bf16). 8 to 14 GB VRAM | Yes, per the wrapper | 2026-09, ComfyUI nodes exist |
| F5-TTS `speech_edit` + Italian finetune | Masked span by time | Yes (Italian only) | **Risk**: finetune is tagged CC BY 4.0 but its base `SWivid/F5-TTS` is CC BY-NC 4.0 | Not checked | Yes | F5 code active; edit script needs adapting |
| Step-Audio-EditX | Instruction edit, mainly emotion and style | **No** (zh, en, yue, Sichuanese, ja, ko) | Apache 2.0 | 12 to 15 GB VRAM | | |
| MaskGCT / Metis | Masked generation | **No** | CC BY-NC 4.0 | | | |
| dots.tts.edit | Instruction edit | **No** (English, Mandarin) | | | | |
| PlayDiffusion | Masked span | **No** | Apache 2.0 | 10.3 GB | No | Archived upstream |

## LEMAS license: unresolved

- The weights and repository are tagged CC BY 4.0, which by itself would allow commercial use with attribution.
- The paper says LEMAS-TTS "builds upon the F5-TTS architecture". It does not say whether training started from the F5 checkpoint (CC BY-NC 4.0), and the public repositories carry no training code that would show it.
- Its training data list includes Emilia (original subset CC BY-NC 4.0 on its dataset card) and multilingual TEDx (CC BY-NC-ND 4.0 on OpenSLR 100).
- Whether a model trained on non-commercial data may be used commercially is a legal judgement. It is the owner's call; the authors could be asked.
- The phonemizer and eSpeak NG it needs are GPL-3 code, relevant if the software is ever distributed.

AuK (MIT) is the only Italian-possible candidate found without a license question, but its Italian support is unproven.

## Hosted options

- **ElevenLabs:** no public API for editing words in uploaded audio was found. Studio can regenerate selected words of audio it generated itself, which does not cover a voice-changed take through an API.
- **fal:** the speech-editing listing found is PlayDiffusion (`fal-ai/playai/inpaint/diffusion`), which is English only. Other fal "audio inpainting" endpoints are for music and sound effects.
- **Descript:** word-level "Regenerate" in its editor. Italian support for it was not confirmed, and it is not an editable ComfyUI workflow.
- **Free Hugging Face demos** exist for LEMAS-Edit and AuK. They allow a listening probe with no install, but uploading a client take sends it to a third party, so use them only with a non-client clip or the owner's consent.

## Fallback: regenerate the sentence

Generate only the wrong sentence with the same TTS voice, run it through the same voice changer, match loudness, and crossfade it in at the surrounding pauses.

- **For:** Italian and voice identity are already proven in the chain; commercial terms are the ones already in use; nothing to install.
- **Against:** replaces a whole sentence, so intonation and pace may not match its neighbours; a mispronunciation can recur; each retry costs money.
- **Cost:** a few US cents per sentence attempt with the hosted TTS and voice changer.

## Ranked recommendation

1. **LEMAS-Edit, flow-matching backend.** The only in-place candidate with stated Italian support, a permissive weight tag and a small footprint. License questions above and low maturity are the risks.
2. **Sentence regeneration.** The baseline LEMAS must beat by ear. If it does not, ship this and stop.
3. AuK: probe Italian by ear first if the LEMAS license questions are not acceptable; MIT and ComfyUI support make it attractive if it works.
4. VoiceCraft-X: quality reference only, unless the authors grant commercial use.
5. FireRedTTS3-Instruct, F5 Italian: only if the above fail.

## Minimal test plan

Same two edits for both, on the Italian take: one swap of similar length and one to a longer word.

**A. LEMAS-Edit (needs install approval)**

1. Get word times with Whisper large-v3 (`it`); confirm the transcript matches the script.
2. Run the flow-matching edit on the sentence containing each word, splice the region into the original.
3. Controls, using clips shipped in the repository under `eval/abx/lemas-edit/`: an `en_*` and an `it_*` clip. They are probably the authors' own edited outputs, not clean recordings, so they show that the install works and what good Italian sounds like, nothing more.
4. Save original, raw model output and spliced result.

**B. Sentence regeneration (no install; needs approval for the API spend)**

Regenerate the same two sentences and splice them.

**Pass:** the new word is heard correctly in a blind listen by the owner; no audible seam; voice indistinguishable from the rest; re-transcription contains the new word.

### What A installs

A separate Python 3.10 environment with torch 2.1 (CUDA 12.1) and a trimmed set of the repository's requirements, a clone pinned to a commit, about 1.4 GB of weights (`multilingual_grl` and Vocos), and Whisper large-v3 (about 3 GB). Natively on Windows; nothing changes in ComfyUI. If it does not run there, stop and ask. A ComfyUI node is written only if the test passes.

## Test results (2026-12-17)

One mispronounced word in one real Italian take. Audio is kept out of this public repository.

| | A: LEMAS-Edit flow matching, word edit | B: regenerate the sentence with the voiceover's TTS and voice changer |
|---|---|---|
| Runs | Natively on Windows (Python 3.10, torch 2.1.0 cu121) | Hosted API |
| Time | About 2 to 3.5 s per seed, model already loaded | About 9 s per attempt |
| Peak VRAM | 0.76 GB | none locally |
| What changes | About 0.7 s around the word | The whole sentence; take length changes with it |
| Level | New audio was about 1.4x louder; matched in the splice afterwards | Matched to the original sentence in the splice |
| Attempts | 3 seeds | 2 takes |

- Whisper large-v3 writes the correct word for the original, mispronounced take as well. Transcription cannot detect this kind of error or confirm the fix; a person has to listen.
- A correction step therefore needs the user to be able to name the words to redo (the corrector node's `force_words`).
- The quality verdict is by ear and is still pending. No model is chosen yet.
- The license question above is still unresolved for commercial use.


### Before or after the voice changer

The error was traced to the TTS source, upstream of the voice changer. LEMAS-Edit was run on both sides of it.

| | Correct after the voice changer | Correct the TTS source, then voice changer |
|---|---|---|
| Audio outside the edited word | Unchanged | The whole sentence is converted again and differs |
| Length | Unchanged | About 20 ms longer |
| Paid calls | None | One voice changer call |
| Frication of the wrong consonant | Removed in the spectrogram | Removed in the spectrogram, and still absent after conversion |

Unlike transcription, a spectrogram of the word onset showed this error clearly. By ear, the owner picked correction after the voice changer. It is now the documented path, and the node `APZ_LemasSpeechEdit` implements it. Tested inside ComfyUI, the node reproduces the chosen result.


## Sources

- LEMAS: https://github.com/LEMAS-Project/LEMAS-Edit , https://huggingface.co/LEMAS-Project/LEMAS-Edit , https://arxiv.org/abs/2601.04233
- VoiceCraft-X: https://github.com/zszheng147/VoiceCraft-X , https://arxiv.org/abs/2511.12347
- AuK: https://github.com/Tencent-Hunyuan/AuK , https://huggingface.co/tencent/AuK , https://arxiv.org/abs/2609.08936
- FireRedTTS3: https://github.com/FireRedTeam/FireRedTTS3 , https://github.com/Saganaki22/FireRedTTS3-ComfyUI , https://arxiv.org/abs/2608.17492
- Licenses of training data: https://huggingface.co/datasets/amphion/Emilia-Dataset , https://www.openslr.org/100
- F5: https://huggingface.co/SWivid/F5-TTS , https://huggingface.co/alien79/F5-TTS-italian
- Others: https://github.com/stepfun-ai/Step-Audio-EditX , https://huggingface.co/amphion/MaskGCT , https://github.com/studio-dots-ai/dots.tts , https://fal.ai/models/fal-ai/playai/inpaint/diffusion/api
