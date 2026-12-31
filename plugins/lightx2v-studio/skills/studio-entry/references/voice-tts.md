# TTS and cloned voices

Read this reference for built-in speech synthesis or voice cloning. Follow SKILL.md for browser authorization and task scope. These commands generate audio or change saved voices; they are not connection checks.

## Choose and inspect a voice

Run `lightx2v voices --json`. Use `voice_type` and `resource_id` from the same returned row. Names and examples are not evidence that a voice is available to this account.

```bash
lightx2v tts --text "你好，欢迎使用 LightX2V。" \
  --voice-type VOICE_TYPE --resource-id RESOURCE_ID -o speech.mp3
```

The built-in command accepts `--context-texts`, `--emotion`, `--emotion-scale` (integer, default 3), `--speech-rate`, `--loudness-rate` and `--pitch` (integers, default 0). Support and valid ranges depend on the selected voice/service; consult current API specifications rather than inventing universal ranges. Output defaults to MP3. Inspect the returned content type and playable file.

## Clone once and reuse

First inspect saved voices with `lightx2v voice-clone list --json`; reuse the requested existing voice. When the user requests cloning from their reference:

```bash
lightx2v voice-clone create ./reference.wav --text "与参考录音一致的文字" --save-name "My voice" --json
```

After creation succeeds, the CLI automatically requests fixed Chinese and English previews in sequence and returns `preview_urls`. The server stores the preview audio. With `--save-name`, saving happens after both preview attempts. A later standalone `save` associates existing previews without synthesizing again. Preview failures are reported by language in `preview_errors`, while retaining the speaker ID and continuing the optional save; preview-only failures keep the create/save success exit code. Do not rerun `create` to recover previews.

Omit `--text` to use server ASR. Use clean reference audio and verify current service format, size and duration requirements. Do not fabricate a transcript. Creation uploads the recording; saving can fail after cloning succeeds. Preserve the returned `speaker_id` and `save_error`; do not clone again merely to retry saving.

```bash
lightx2v voice-clone save SPEAKER_ID "My voice" --json
lightx2v voice-clone tts --speaker-id SPEAKER_ID --text "你好。" -o cloned.wav
```

Clone synthesis accepts `--style` (default 正常), `--speed` (float, default 1.0), `--volume` and `--pitch` (floats, default 0.0), and `--language` (default ZH_CN). Read `voice-clone tts --help` and current service language codes before selecting another language. Do not substitute a flag, language code or parameter range from the built-in TTS command. Clone output defaults to WAV. Do not send built-in-only tone/context parameters to cloned synthesis.

Delete only a voice the user requested to remove:
`lightx2v voice-clone delete SPEAKER_ID --json`.

## Saved Canvas speech

For a saved project, discover the current TTS tool, voice fields and ports with `canvas capabilities --json`. Put the script in that node's prompt composer; preserve existing references. Connect its audio output to the digital-human audio input and the chosen image/video to the matching visual input. Read actual port names and configurations instead of copying legacy whole-graph JSON.

## Recovery

- Built-in synthesis fails: re-read the voice list and check the paired resource ID and supported parameters.
- Clone exists but is not saved: retry `voice-clone save` with the original speaker ID.
- Clone quality is poor: inspect noise, speech/transcript alignment and service requirements; do not repeatedly submit unchanged audio.
- Audio succeeds but the digital human fails: preserve the audio and inspect that node's image/video input, audio connection and live model constraints.
- HTTP 401: repeat browser authorization under SKILL.md. Parameter, balance or permission failures require correction rather than identical retries.
- Output files can overwrite the requested path; choose distinct names when preserving previous takes. Inspect playback and distinguish audio success from video completion.
