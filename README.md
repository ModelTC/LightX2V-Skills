# LightX2V Studio Skills

[中文](README.zh-CN.md) · [LightX2V Studio](https://x2v.light-ai.top) · [CLI guide](https://github.com/ModelTC/lightx2v-studio-cli/blob/main/README.md) · [API docs](https://x2v.light-ai.top/api-docs)

Use LightX2V Studio in Codex or another AI assistant to create images, videos and talking avatars. Compare models and credit estimates for the same image before you generate. Follow progress on the Studio canvas, retry one version or recover an earlier result.

> Use LightX2V to pick two video models for a five-second vertical ad based on this coffee photo. Compare the camera motion I can expect and quote each version and the total in credits. Don’t upload the original or generate anything yet.

## Choose how to start

| Goal | What to use |
| --- | --- |
| Ask Codex to choose models, quote a project or continue creating | Install CLI 0.3.7 for [`lightx2v-use`](plugins/lightx2v-studio/skills/studio-entry/lightx2v-use.md) |
| Look up canvas commands, edit nodes or troubleshoot tasks | The same CLI includes [`lightx2v-canvas`](distributions/cli/lightx2v-canvas.md) |
| Select `@LightX2V Studio` and see three starter prompts | Add the optional [Codex plugin](plugins/lightx2v-studio/README.md) alongside the CLI |
| Use the HTTP API or CLI from Cursor or another agent | Install [`lightx2v-ai-video-generation`](.agents/skills/lightx2v-ai-video-generation/SKILL.md) separately |

## Create in Codex

Use Python 3.10 or later. If you have plugin rc.1 or rc.2, [update the plugin](plugins/lightx2v-studio/README.md) before upgrading the CLI.

On macOS or Linux, install the [LightX2V CLI](https://github.com/ModelTC/lightx2v-studio-cli). On first use, follow the browser prompts to sign in to Studio.

```bash
curl -fsSL https://raw.githubusercontent.com/ModelTC/lightx2v-studio-cli/main/install.sh | bash
lightx2v --version
lightx2v login
```

Starting with 0.3.7, the installer and `lightx2v update` sync both skills. After a direct pip or pipx install or upgrade, run `lightx2v skill install` once.

Open a new Codex chat and try the quote above. Codex can select the creative skill automatically, or you can specify `$lightx2v-use`. For canvas commands, use `$lightx2v-canvas` or `lightx2v canvas --help`.

Quote requests leave original media on your device and do not create generation tasks. Confirm the models, quantity and credits before generating. If the connection drops, look up the original task to avoid a duplicate submission.

## Optional Codex plugin

Use a Codex version that supports local plugin marketplaces. Run these commands from the root of this checkout, where `.agents` and `plugins` sit side by side.

```bash
codex plugin marketplace add "$PWD"
codex plugin add lightx2v-studio@lightx2v-skills
codex plugin list
```

Start a new chat, type `@lightx2v` and select **LightX2V Studio**. If your Codex client supports a visible in-app browser, ask it to open the Studio canvas on the right to follow each version. Sign in on the web with the same account.

Plugin 0.3.0-rc.3 uses the local CLI. It reuses `lightx2v-use` when available and includes a copy of the guide for CLI 0.3.6. No manual skill copying is needed. The plugin does not install the CLI or provide remote MCP sign-in.

## Standalone generation skill

For image, video, avatar, speech, upscaling and canvas tasks through the HTTP API or CLI, use Node.js and npx to install the standalone skill.

```bash
npx skills add ModelTC/LightX2V-Skills --skill lightx2v-ai-video-generation
```

This installs only the standalone generation skill. See the [skills directory](https://skills.sh/ModelTC/LightX2V-Skills) and [direct API guide](.agents/skills/lightx2v-ai-video-generation/references/direct-api.md).

## Development and reference

- This repository maintains the two bundled CLI skills and the plugin. See [export and verification](docs/lightx2v-use-acceptance.md), [live canvas progress](plugins/lightx2v-studio/skills/studio-entry/references/desktop.md) and [planned MCP support](docs/lightx2v-use-mcp.md).
- The [agent index](https://x2v.light-ai.top/llms.txt) and [Markdown docs](https://x2v.light-ai.top/en/api-docs.md) cover canvas operations and result recovery. See [OpenAPI](https://x2v.light-ai.top/openapi.json) for request and response schemas.
- Check the [live model catalog](https://x2v.light-ai.top/api/v1/model/list) and `GET /api/v1/model/specs?task=...` for current models and input limits.

[MIT license](LICENSE)
