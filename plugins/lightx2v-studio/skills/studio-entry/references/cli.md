# 本地 CLI 操作

最低实测为 `lightx2v-cli 0.3.6`。不需要远程工具。先核对 `lightx2v --version`、对应命令的 `--help` 和目标站。插件不自动安装、升级、降级或激活环境。缺少 CLI 时提供[独立安装与授权说明](https://github.com/ModelTC/lightx2v-studio-cli/blob/main/README.zh-CN.md)，征得同意再安装。创意可以照常进行。

## 环境与权限

- 使用本机已有的 CLI 环境。辅助程序用装有同一版本包的 Python 3.10+，例如已有虚拟环境中与 `lightx2v` 同目录的 `python`。用 `"$PY" -I -B -c 'import lightx2v; print(lightx2v.__version__)'` 核实。`$USE` 表示本技能目录的绝对路径。pipx 请先解析 lightx2v 的实际路径，再用同一虚拟环境的 Python。仅当确认使用 pip --user 时，从可信目录核实用户包的位置与版本，运行下文辅助脚本时将 -I 换为 -E，保留 -B 和绝对路径。无法核对时先说明环境差异，不擅自改配置。辅助程序支持 0.3.6 和 0.3.7，其他版本先用其帮助和只读操作核对。
- 登录用 `lightx2v login`，在官方页面由用户授权。无图形环境时 `lightx2v login --headless --json`，只展示官方链接与短码。原环境 `lightx2v login --resume --json`，退出 3 按 retry_after 继续。401 才重做授权，403 检查权限。不要读出密钥、设备码、配置文件内容、临时链接或浏览器 Cookie。
- `lightx2v models --json` 查当期目录和适用套餐，`lightx2v models --task TASK --model-cls MODEL --json` 查阶段、参数、输入、时长和输出约束。画布用 `lightx2v doctor --json`，核对 user_id、public-canvas-v1、supported、enabled、account_allowed、new_operations_allowed。独立任务与画布权限分别核实。当前协议未提供独立空间标识时，还要核实网页身份与本人私有项目。
- 在专用的非共享项目目录保存操作回执，使用 `umask 077`、全新文件名和可信的插件路径。保留原工作目录下的 `.lightx2v/operations`、文本上下文和每轮确认记录。不得纳入版本库、安装包或聊天。把业务结果 stdout 与 stderr 的更新通知分开处理。不要将工具返回内容插入可执行命令。

## 普通请求

- 独立图像与视频见[生成](generation.md)。`lightx2v run --quote` 会继续提交。只询价禁止调用它，也不调用 image、video、tts、克隆、run、resume 或画布运行。单次询价用 `"$PY" -I -B "$USE/scripts/quote.py" TASK/MODEL --help`。支持 t2i、t2v、t2av、i2v、i2av 常用单阶段参数。按实时规格传 `--prompt-file`、`--aspect-ratio`、`--resolution-level`。时长仅按规格传，固定时长模型不强塞 `--duration`。
- 首帧优先 `--image-size WIDTH HEIGHT`，也可经许可用 `--image PATH` 通过本地 ffprobe 只读取尺寸。不要对不可信的播放列表或网络地址使用探测。报价服务会收到文本、必要参数和尺寸。文本任务 `--count 1..4` 仅适用于开放批量询价的站点，返回整批合计。当前测试站此接口返回 403，不能将单价乘数量冒充批次价，也不能拆单或换身份。遇到不支持的组合、缺参数或计价失败，不估填。
- 单人数字人口播核对 s2v 等实时模型的图像、音频与时长。多人入镜即先完整阅读[多人流程](s2v-multi.md)。需要声音时先看[语音说明](voice-tts.md)。缺少适用的安全询价入口时说明情况，不能为查价而提交。分镜脚本、数字人和语音不通过对比脚本执行。
- 查历史用 `lightx2v list --json`、`lightx2v query TASK_ID --json`，取回用 `lightx2v result TASK_ID -o NEW_FILE`。独立任务不能假设有画布运行的幂等保证。按实际任务或批次编号恢复，提交不明时不换键重发。批量按每项状态与对应产物交付。
- 多模型流程见[对比操作](compare-cli.md)。需要右侧展示时先读[桌面联动](desktop.md)。任何单节点运行也要按确切目标先报价，明确 `--mode single --no-include-upstream --node-id NODE_ID`，确认后保持相同范围。以下画布高级操作同样遵守主入口的授权边界。

## Canvas prompts with reference images

When using reference images for image editing (`image-to-image`) or omni-reference video (`video-gen-ref-with-audio`), **connect and mention each intended image by default**, even with one image and even if the user never asks for @ mentions. Give each image its role in the sentence. A connection alone does not bind words to an image.

Use the actual source node IDs from upload receipts or `canvas nodes`. In a bound canvas, replace both occurrences of each placeholder below with the same ID and choose a fresh operation ID for a new edit.

```bash
lightx2v canvas node create --tool-id video-gen-ref-with-audio --from-node PERSON_ID --from-node SCENE_ID --prompt '让 @"PERSON_ID" 中的人物走进 @"SCENE_ID" 中的街道。' --operation-id shot-001 --json
```

- Use `--prompt` or a UTF-8 `--prompt-file`. Keep the literal double quotes in `@"NODE_ID"`. A unique connected node name also works. Never guess positional labels like `@图片1` or use a filename in place of a node ID.
- When revising, read the existing prompt and inputs first. Use `canvas node update TARGET_ID --prompt '保留 @"PERSON_ID" 中人物的服装。' --operation-id revise-001 --json` for a full rewrite, preserving other intended mentions. Connect missing sources first. Resolve ambiguous names by ID and wait for a single usable result per source.
- Respect explicit user wording and tool support. Do not add mentions to unrelated inputs, plain text generation, first/last-frame controls or Script fields.

## Other generation prompts

For ordinary image/video/audio generation without named references, put the complete prompt on the generation node itself, in its composer below the node. On create use --text-inputs '{"in-text":"..."}'; on an existing node first read canvas text get NODE_ID --kind prompt --json, then use canvas text edit NODE_ID --kind prompt with an anchored edit (or an intentional source replacement). Do not create a separate "complete prompt" text-document node just to feed a single generator. A separate text node is only for multi-node shared input, an independently maintained document, or an explicit user request. Do not automatically move existing text or disconnect existing sources. Script anchors/shots still use description, voice_prompt, video_prompt and the existing Script group-creation flow. --kind document is for document body, not a generator's local prompt.

## Canvas operations

Create an empty canvas with `canvas create --name NAME --operation-id ID --json`, then `canvas use CANVAS_ID --json` for project context. `canvas capabilities --json` returns live tools/models/parameters/ports and edit_schema; use it rather than remembered model IDs or a copied whitelist. Search with `canvas nodes`; retain stable IDs, not names, for writes. `node get ID --include content` reads text bodies explicitly. For a Script use `canvas script read NODE_ID --section shots --json`. Keep the returned `revision` for subsequent pages (`--revision REV --offset NEXT_OFFSET`). Use `--view detail` or repeated `--id ID` to retrieve full records; `--section anchors` selects the anchors.

Before writing anchor prompts, run `canvas script guide --topic anchor-prompts --json`. It returns writing guidance and complete examples for character, scene, prop and voice anchors. Write the image prompt in `description`; use `voice_prompt` for the voice identity and the exact sample words when generating reference audio. Reuse sufficient existing assets and choose views based on what later clips show.

Preview a pinned revision with `canvas script preview --input @preview.json`, supplying `stage=video` and target shot IDs. Review the resolved video prompt and ordered anchor inputs. Send the same request with `preview_digest` and `preview_shots` (the returned `shot_digests`) to `canvas script create-group --input @create.json --operation-id ID`. This saves video nodes, edges and the group. Read the original receipt with `canvas operation get`.

Use `canvas upload --file PATH --operation-id ID --json` for local images/video/audio. Use the returned input node IDs with `--from-node` on create or connect them to an existing node. `canvas edit --input @ops.json --operation-id ID --json` is the atomic typed batch; @item_id references earlier created items. A Script creation receipt includes `script_documents` with the saved node and revision, production registration, and connected source node IDs. Node/connection/group convenience commands convert to this same contract. Use `--help` for exact flags. Do not write task state, runtime metadata, authors or past artifacts.

For every change/run, retain one operation ID and original payload. CLI journals them before sending in .lightx2v/operations/. If canvas creation returns exit 4 (unknown), repeat the original canvas create command with the same operation ID, name, and description. For an edit, upload, or run, query `canvas operation get CANVAS_ID OP_ID --kind edit|upload|run --json` and inspect the original run without resubmission. Never rotate ID or version after timeout. Explicit conflicts need a fresh read and intentional new edit, not silent overwrite. saved/bound confirms graph publication; upload_persisted alone does not. accepted means run admission only.

`canvas quote CANVAS_ID ... --json` observes API fees; complete=false means partial quote, not a free remainder. A run invokes paid API generation under existing account authorization. Submit only within the user's requested scope; CLI does not add human approval. `canvas run CANVAS_ID --mode single --no-include-upstream --node-id ID --operation-id ID --json` returns run_id. `canvas wait CANVAS_ID RUN_ID --until outputs --json` observes that run. Exit 3 means local wait timed out; Ctrl-C stops observation, not server execution. Cancel explicitly with `canvas cancel CANVAS_ID RUN_ID`.

Download with `canvas download CANVAS_ID --run-id RUN_ID -o DIR --zip --json`. Select exact node/group IDs when needed. Inspect complete/failures and manifest SHA256. Deliver only readable outputs, and distinguish completed, failed, cancelled and unavailable. Do not substitute the node's newer selected artifact for the requested run. Never attach the platform Key to CDN/third-party media requests; use the CLI download implementation.



Watch stderr separately from stdout. CLI update notifications are single JSON records with `type=update_available`; stdout remains the business result or event stream. Report available/incompatible versions to the user, and update only under their instruction. An update notice does not prove the operation failed and never authorizes retrying a paid operation. `--quiet` suppresses notices. Notifications require a request to a server advertising a newer version; silence does not prove the CLI is current. Do not use the public updater to replace an unpublished development wheel.
