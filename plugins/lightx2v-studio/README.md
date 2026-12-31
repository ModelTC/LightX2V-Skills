# LightX2V Studio · CLI 候选包

在 Codex 输入 `@LightX2V Studio`，可做图片、视频、数字人、语音、分镜，或在 Studio 画布里比较多款模型。菜单简介为「图片、视频、数字人与画布创作」。内部入口 `studio-entry` 优先沿用 CLI 的 `lightx2v-use`。

## 安装前

- 需要支持本地插件市场和本地执行的 Codex。使用现有 [LightX2V CLI](https://github.com/ModelTC/lightx2v-studio-cli/blob/main/README.zh-CN.md)。本版对比与报价程序支持 CLI 0.3.6 和 0.3.7，使用能导入同一版本包的 Python 3.10+。本地探测图片尺寸用 ffprobe，已有准确尺寸可以直接提供。安装插件不会安装或升级依赖。
- 运行 `lightx2v --version`、`lightx2v models --json` 和 `lightx2v doctor --json` 核对版本、服务与账号。首次使用按需要执行 `lightx2v login`，在浏览器完成授权。右侧画布另用本人的网页会话。不要把密钥粘贴到对话里。没有 CLI 时仍可讨论脚本和分镜。
- 本版不连接远程 MCP。已经装过同名本地预览版时，先在独立配置验证或由本人卸载旧入口。用过 rc.1 或 rc.2 的用户先把插件换成本版再升级 CLI。rc.1 只接受 CLI 0.3.6，rc.2 仍会注册同名的创作 Skill。勿同时启用同名插件，勿手动复制插件内的 Skill 到全局目录。

## 与 CLI 一起使用

CLI 0.3.7 随包提供 `lightx2v-use` 和 `lightx2v-canvas`。官方脚本和 `lightx2v update` 会同步两份 Skill。直接用 pip 或 pipx 时，在安装或升级后运行 `lightx2v skill install`。

只装 CLI 0.3.7 修订版时，可以直接说「用 LightX2V 给这张产品图挑两个视频模型，只查积分」。Codex 可以自动选择 `lightx2v-use`。若未选中，用 `$lightx2v-use` 指定。查命令或排错仍可用 `$lightx2v-canvas`。

已装插件时，`@LightX2V Studio` 与本地创作使用同一份说明。插件只注册 `studio-entry`。当前会话中有本地创作 Skill 时沿用它，只有旧 CLI 或没有该 Skill 时读取随包说明。旧版收藏的 `$lightx2v-studio:lightx2v-use` 请换用 `@LightX2V Studio`。三个开场问题、图标和展示名称不变。卸载插件不影响本地自动匹配。

## 安装与卸载

解压并保留整个 `LightX2V-Studio-CLI` 目录，包含隐藏的 `.agents/plugins/marketplace.json` 和同级 `plugins` 目录。打开该目录的终端。使用源码时在本仓库根目录执行相同命令。仅在准备使用的 Codex 配置中执行。

```sh
codex plugin marketplace add "$PWD"
codex plugin add lightx2v-studio@lightx2v-skills
codex plugin list
```

新开对话，输入 `@lightx2v`，选中 **LightX2V Studio**，先试不生成的开场问题。右侧联动需要宿主支持可见内置浏览器。首次访问 Studio 时在网页登录，核对账号、空间和项目名称。

卸载插件后，如果市场中没有其他需要保留的插件，再移除这个市场。

```sh
codex plugin remove lightx2v-studio@lightx2v-skills
codex plugin marketplace remove lightx2v-skills
```

卸载不会取消服务端已接受的任务。请保留私有项目目录中的操作回执，便于以后按原运行找回。插件无需改动 CLI 的安装与登录。

## 三个开场问题

- 给冷萃咖啡设计两版 5 秒竖屏广告，只写分镜，不生成视频。
- 这张图适合用哪两个模型做视频？比较效果预期和积分，先别生成。
- 帮我找回上次在 Studio 做的视频，保存到当前项目，不要重新生成。

## 一次对比可以这样说

1. “这张商品图要做 5 秒竖屏广告。选两个模型，列出能对齐和不能对齐的条件、单价和合计。只问价，不上传。”
2. “新建一个私有项目，先在右侧打开。我允许把这张图传到这个项目一次。把 A 和 B 摆好，先别跑。”
3. “我刚在网页调了 B 的提示词，读回最新内容，只报 B 的积分，A 不动。”
4. 核对账号、服务、素材版本、模型、参数、数量、范围和积分后，再决定是否明确确认。当前接口没有服务端锁价，要求绝对不超支时停在询价。
5. “找回刚才那次的 B，下载原片。保留旧版，把镜头推进改慢一点，只改文案，重新报价。”

同一提示词文生图可直接说“给这段文案挑两个能做 9:16 海报的模型，先比价格”。图生视频共用一张已保存首帧。比较效果要拿到可检查的实际作品。服务返回不完整、价格变化或提交超时时，先按原记录核实，避免重复生成。

更多细节见[本地环境](skills/studio-entry/references/cli.md)、[对比操作](skills/studio-entry/references/compare-cli.md)、[右侧画布](skills/studio-entry/references/desktop.md)和[创作规则](skills/studio-entry/references/creation.md)。
