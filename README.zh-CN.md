# LightX2V Studio Skills

[English](README.md) · [LightX2V Studio](https://x2v.light-ai.top) · [CLI 使用教程](https://github.com/ModelTC/lightx2v-studio-cli/blob/main/README.zh-CN.md) · [API 文档](https://x2v.light-ai.top/api-docs)

在 Codex 等 AI 助手里用 LightX2V Studio 创作图片、视频和数字人口播。同一张图可以先对比模型和积分，选定后再生成。在 Studio 画布上可以查看进度、单独重做一版，或找回上次的结果。

> 用 LightX2V 给这张咖啡产品图选两个适合做 5 秒竖屏广告的视频模型。比较运镜效果预期，列出每版积分和合计。只询价，不上传原图，不生成。

## 选一种用法

| 我想做什么 | 从哪里开始 |
| --- | --- |
| 直接说需求，让 Codex 选模型、报价和接着创作 | 安装 CLI 0.3.7，使用 [`lightx2v-use`](plugins/lightx2v-studio/skills/studio-entry/lightx2v-use.md) |
| 查画布命令、编辑节点或排查任务 | 同一套 CLI 自带 [`lightx2v-canvas`](distributions/cli/lightx2v-canvas.md) |
| 从 `@LightX2V Studio` 进入，使用图标和三个开场问题 | 在 CLI 基础上安装 [Codex 插件](plugins/lightx2v-studio/README.md) |
| 在 Cursor 等助手中通过 HTTP API 或 CLI 调用生成能力 | 单独安装 [`lightx2v-ai-video-generation`](.agents/skills/lightx2v-ai-video-generation/SKILL.md) |

## 在 Codex 里开始创作

需要 Python 3.10+。如果已安装插件 rc.1 或 rc.2，请先按[插件指南](plugins/lightx2v-studio/README.md)更新插件，再升级 CLI。

在 macOS 或 Linux 上安装 [LightX2V CLI](https://github.com/ModelTC/lightx2v-studio-cli)，首次使用时按浏览器提示登录 Studio 账号。

```bash
curl -fsSL https://raw.githubusercontent.com/ModelTC/lightx2v-studio-cli/main/install.sh | bash
lightx2v --version
lightx2v login
```

从 0.3.7 起，安装脚本和 `lightx2v update` 会同步两份 Skill。直接用 pip 或 pipx 安装或升级后，运行一次 `lightx2v skill install`。

新开 Codex 对话，试试上面的询价示例。Codex 可以自动选择创作 Skill，也可以用 `$lightx2v-use` 指定。查画布命令时可用 `$lightx2v-canvas` 或 `lightx2v canvas --help`。

只询价时不上传原始媒体、不创建生成任务。生成前先确认模型、数量和积分。中断后按原任务找回结果，避免重复提交。

## 可选的 Codex 插件

使用支持本地插件市场的 Codex，在包含 `.agents` 和 `plugins` 的本仓库根目录执行以下命令。

```bash
codex plugin marketplace add "$PWD"
codex plugin add lightx2v-studio@lightx2v-skills
codex plugin list
```

新开对话，输入 `@lightx2v`，选择 **LightX2V Studio**。在支持内置浏览器的 Codex 中，可以让助手在右侧打开同一张 Studio 画布，查看各版进度。网页端请登录同一账号。

插件 0.3.0-rc.3 使用本地 CLI。它优先复用已安装的 `lightx2v-use`，使用 CLI 0.3.6 时可读取随插件提供的创作说明。无需手动复制 Skill。插件不会代装 CLI，当前版本不提供远程 MCP 登录。

## 单独安装通用生成 Skill

如果要通过 HTTP API 或 CLI 调用图像、视频、数字人、语音、超分或画布能力，可用 Node.js 和 npx 安装这份独立 Skill。

```bash
npx skills add ModelTC/LightX2V-Skills --skill lightx2v-ai-video-generation
```

这条命令只安装通用生成 Skill。使用前可查看 [Skills 目录](https://skills.sh/ModelTC/LightX2V-Skills)和 [API 调用指南](.agents/skills/lightx2v-ai-video-generation/references/direct-api.md)。

## 开发与维护

- 两份 CLI Skill 和插件由本仓库统一维护。参阅[导出与验收](docs/lightx2v-use-acceptance.md)、[画布联动](plugins/lightx2v-studio/skills/studio-entry/references/desktop.md)和 [MCP 接入计划](docs/lightx2v-use-mcp.md)。
- [Agent 索引](https://x2v.light-ai.top/llms.txt)和 [Markdown 文档](https://x2v.light-ai.top/api-docs.md)介绍画布操作与结果恢复。请求和响应字段见 [OpenAPI](https://x2v.light-ai.top/openapi.json)。
- 可用模型和输入限制以[实时模型目录](https://x2v.light-ai.top/api/v1/model/list)和 `GET /api/v1/model/specs?task=...` 为准。

[MIT 许可证](LICENSE)
