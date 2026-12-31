# LightX2V-Skills

[English](README.md)

**LightX2V** 的 Agent Skills 仓库，让 Cursor 等 AI 助手通过 [x2v.light-ai.top](https://x2v.light-ai.top) 完成 AI 图像/视频生成。

**Skills 目录：** https://skills.sh/ModelTC/LightX2V-Skills

## Codex 插件候选版

[LightX2V Studio](plugins/lightx2v-studio/README.md) 使用本地 CLI，支持同一素材对比模型和积分、按选择生成、在右侧画布查看进度与找回结果。插件 0.3.0-rc.3 的报价和对比程序兼容 CLI 0.3.6、0.3.7。使用旧插件时先更新插件，再更新 CLI。

只装新版 CLI 也能在 Codex 直接说「用 LightX2V 比较两款视频模型，只询价」。0.3.7 候选修订版允许 Codex 自动选择 `lightx2v-use`，需要时仍可输入 `$lightx2v-use`。安装插件后也能从 `@LightX2V Studio` 进入。见[打包和验收](docs/lightx2v-use-acceptance.md)及 [MCP 能力对照](docs/lightx2v-use-mcp.md)。

## Skills

| Skill | 用途 |
| --- | --- |
| [`lightx2v-use`](plugins/lightx2v-studio/skills/studio-entry/lightx2v-use.md) | 分镜、选模型、报价、对比与找回。由 CLI 注册，插件在缺少本地 Skill 时使用同一份说明。 |
| [`lightx2v-canvas`](distributions/cli/lightx2v-canvas.md) | CLI 参数、画布编辑、锚点、脚本、排错与恢复。保留原有命令和参考资料。 |
| `lightx2v-ai-video-generation` | 使用直接 HTTP 或 `lightx2v` CLI 生成图片、视频、数字人口播、音视频、图片超分 ISR、视频超分 VSR、动作迁移、TTS、音色克隆和工作流任务，并按实时接口发现能力。 |

## 单独安装原有的通用生成 Skill

```bash
npx skills add ModelTC/LightX2V-Skills@lightx2v-ai-video-generation -g -y
```

CLI 配套的两份 Skill 用 `lightx2v skill install` 同步。不要再把插件目录手动复制到 Agent 的全局路径。

## API 信息来源

- 网站文档：https://x2v.light-ai.top/api-docs
- Agent 总索引：https://x2v.light-ai.top/llms.txt
- Agent 可读 Markdown：https://x2v.light-ai.top/api-docs.md
- OpenAPI 结构：https://x2v.light-ai.top/openapi.json
- 实时模型目录：https://x2v.light-ai.top/api/v1/model/list
- 按任务查询实时规格：`https://x2v.light-ai.top/api/v1/model/specs?task=...`
- Skill：发现并组合上述来源，再选择直接 HTTP 或 CLI 执行。

当前模型和可能变化的媒体限制以实时模型规格为准；请求与响应字段以 OpenAPI 为准；Markdown 负责操作流程和恢复策略。

## CLI

Skill 会教 Agent 如何使用 `lightx2v` 命令行。CLI 需从独立仓库单独安装：

```bash
curl -fsSL https://raw.githubusercontent.com/ModelTC/lightx2v-studio-cli/main/install.sh | bash
```

或：`pip install "git+https://github.com/ModelTC/lightx2v-studio-cli.git"`

脚本从公开 main 安装，先用 `lightx2v --version` 核对。0.3.7 的安装脚本与 `lightx2v update` 自动同步两份 Skill，直接使用 pip 或 pipx 安装或升级时需再运行 `lightx2v skill install`。

CLI 仓库：https://github.com/ModelTC/lightx2v-studio-cli

## 相关链接

- 平台：https://x2v.light-ai.top
- API 文档：https://x2v.light-ai.top/api-docs
- Agent 可读文档：https://x2v.light-ai.top/llms.txt
- OpenAPI：https://x2v.light-ai.top/openapi.json

## 许可证

MIT
