# LightX2V-Skills

[中文](README.zh-CN.md)

Agent skills for **LightX2V** — AI image/video generation via [x2v.light-ai.top](https://x2v.light-ai.top).

**Skills directory:** https://skills.sh/ModelTC/LightX2V-Skills

## LightX2V Studio for Codex

The [LightX2V Studio plugin](plugins/lightx2v-studio/README.md) uses the local CLI for creation, model comparisons, quotes and live Canvas progress. Studio 0.3.0-rc.3 supports CLI 0.3.6 and 0.3.7. Upgrade the plugin before moving to CLI 0.3.7.

The revised CLI 0.3.7 candidate lets Codex select `lightx2v-use` automatically. Try “Compare two video models in LightX2V and quote both without generating.” Explicit `$lightx2v-use` and optional `@LightX2V Studio` remain available. See [packaging and acceptance](docs/lightx2v-use-acceptance.md) and the [MCP capability map](docs/lightx2v-use-mcp.md).

## Skills

| Skill | Use |
| --- | --- |
| [`lightx2v-use`](plugins/lightx2v-studio/skills/studio-entry/lightx2v-use.md) | Storyboards, model selection, pricing, comparisons and recovery. The CLI registers the Skill. The plugin provides the same guide for older clients. |
| [`lightx2v-canvas`](distributions/cli/lightx2v-canvas.md) | CLI help, Canvas editing, anchors, scripts, troubleshooting and recovery. Distributed by the CLI. |
| `lightx2v-ai-video-generation` | Use direct HTTP or the `lightx2v` CLI for image, video, digital-human, audio-video, ISR/VSR, animate, TTS, voice clone, and workflow tasks. Includes live API discovery and execution references. |

## Install the original standalone generation Skill

```bash
npx skills add ModelTC/LightX2V-Skills@lightx2v-ai-video-generation -g -y
```

Use `lightx2v skill install` to sync the two CLI Skills. Avoid copying a second instance from the plugin to a global skill directory.

## API sources

- Website: https://x2v.light-ai.top/api-docs
- Agent index: https://x2v.light-ai.top/llms.txt
- Agent-readable Markdown: https://x2v.light-ai.top/en/api-docs.md
- OpenAPI schema: https://x2v.light-ai.top/openapi.json
- Live model catalog: https://x2v.light-ai.top/api/v1/model/list
- Task-scoped model specs: `https://x2v.light-ai.top/api/v1/model/specs?task=...`
- Skill: discovers and combines these sources, then chooses direct HTTP or the CLI.

Live model specs are authoritative for current models and mutable media constraints. OpenAPI defines exact request and response shapes; Markdown explains workflows and recovery behavior.

## CLI

The skill teaches your agent how to use `lightx2v`. Install the CLI from the separate repo:

```bash
curl -fsSL https://raw.githubusercontent.com/ModelTC/lightx2v-studio-cli/main/install.sh | bash
```

Or: `pip install "git+https://github.com/ModelTC/lightx2v-studio-cli.git"`

The script installs from public main. Check `lightx2v --version`. Starting in 0.3.7 the installer and `lightx2v update` sync both Skills automatically. After direct pip/pipx installs or upgrades run `lightx2v skill install`.

CLI repo: https://github.com/ModelTC/lightx2v-studio-cli

## Links

- Platform: https://x2v.light-ai.top
- API docs: https://x2v.light-ai.top/api-docs
- Agent-readable docs: https://x2v.light-ai.top/llms.txt
- OpenAPI: https://x2v.light-ai.top/openapi.json

## License

MIT
