---
name: studio-entry
description: 用户选择 @LightX2V Studio 插件时进入。若当前会话缺少本地 lightx2v-use，也可接续明确指定 LightX2V Studio 的创作请求。Use for the LightX2V Studio plugin entry.
---

# LightX2V Studio 插件入口

本入口只选择一份创作说明。不要在这里执行命令、上传、建图或提交。

- 当前请求已经在处理时，沿用那份说明和原操作标识，不重复启动。
- 当前会话列有独立的 `lightx2v-use` 时，直接读该 Skill 的 `SKILL.md`，按其所在目录的说明继续，到此结束。不要同时读取下面的备用说明。
- 仅在缺少该 Skill 时，按[随插件提供的创作说明](lightx2v-use.md)继续，使用当前目录的资料。无需安装或升级 CLI 来选择入口。

收到一般创作请求时，若用户没有指定 LightX2V，也没有正在继续的 LightX2V 项目，不在此处选择平台。进入创作流程不代表同意付费。
