# 多模型对比操作

先读[创作规则](creation.md)和[本地环境](cli.md)。以下每节有不同的授权范围，按用户当前意图停在对应步骤。`$PY` 是装有 CLI 0.3.6 或 0.3.7 的 Python，`$USE` 是当前技能目录。工作目录应限本人访问，设 `umask 077`。每次写入前生成并保留独立操作标识，可用 `"$PY" -I -c 'import uuid; print(uuid.uuid4().hex)'`。下文变量只引用已核实的值，文件名每轮另取。

## 1. 选模型或只问价格

```sh
"$PY" -I -B "$USE/scripts/compare.py" origin
lightx2v models --json
lightx2v doctor --json
"$PY" -I -B "$USE/scripts/compare.py" candidates criteria.json
```

`criteria.json` 按以下结构填写。`origin` 用上一步核对过的服务来源。可以加 `member_plan`，仅填已核实的套餐。筛选只发模型目录和规格读取请求。数字表示这个示例的目标，不代表每个模型的默认值。

```json
{
  "origin": "<已核对的服务来源>",
  "tasks": ["i2v", "i2av"],
  "prompt": "缓慢推进，保持咖啡瓶标签和棕色玻璃清晰。",
  "image_size": {"width": 540, "height": 960},
  "parameters": {"video_duration_seconds": 5}
}
```

1. 根据真实素材及目标写硬条件。若目标需要同步声音，只筛相应任务。固定时长的模型可能没有可调时长参数，需要另核实输出规格。文生图用 `tasks: ["t2i"]`，删除 `image_size`，改用支持的画幅等参数。
2. 查 `candidates` 的参数、输出、能力与 `excluded` 原因。保留满足硬条件的，先求可对齐，再选有意义的不同方案。必要时用 `lightx2v models --task "$TASK" --model-cls "$MODEL" --json` 复查格式、尺寸、倍率、时长和互斥参数。筛选不证明当前账号具备全部权益。无法判断时标明未核实。用户指定型号不可用时不得自动代选。
3. 询价才发送文案、参数和必要尺寸。`plan.json` 复用 `origin`、`prompt`、适用时的 `image_size`，去掉筛选字段 `tasks`、`member_plan` 和全局 `parameters`，加入 `variants`。每个分支填一份已核实参数。允许加入已核实的 `user_id`。禁止添加媒体路径、二进制、网址、授权信息或其他输入。支持同一提示词文生图、同一张首帧的单阶段视频。

```json
{
  "origin": "<已核对的服务来源>",
  "prompt": "缓慢推进，保持咖啡瓶标签和棕色玻璃清晰。",
  "image_size": {"width": 540, "height": 960},
  "variants": [
    {"label":"A","task":"i2av","model":"<模型 A>","parameters":{"video_duration_seconds":5,"enhance_prompt":false,"resolution_level":"<A 的档位>"}},
    {"label":"B","task":"i2av","model":"<模型 B>","parameters":{"video_duration_seconds":5,"enhance_prompt":false,"resolution_level":"<B 的档位>"}}
  ]
}
```

```sh
"$PY" -I -B "$USE/scripts/compare.py" estimate plan.json
```

按 `estimates` 分别报告选择理由、真实默认值、差异、单份积分和 `total`。有任一失败时不把缺项当零。只荐模型在筛选后结束，只询价在这里结束。不要使用会提交的 `run --quote`。

## 2. 获准摆放

按[桌面联动](desktop.md)确认网页身份、空间和可编辑性。私有项目按 `workflow_id` 定位。旧项目用 `canvas list --search` 消歧后先在右侧打开。只有明确新建时才执行下面的创建命令。

```sh
lightx2v canvas create --name "$PROJECT" --operation-id "$CREATE_OP" --json
```

立即在右侧打开已确认的空项目。确认可见后，`lightx2v canvas get "$W" --json` 读取最新版本和节点。首选复用已有、就绪的静态原图。仅在需要且获准上传时，选择空位传一次原图。文生图跳过上传。

```sh
lightx2v canvas upload "$W" --file "$IMAGE" --name "商品首帧" --x 120 --y 120 --version "$V" --operation-id "$UPLOAD_OP" --json
```

上述坐标适用于空项目，有内容的旧项目优先省略坐标，让 Studio 选择空位。已有其他节点时辅助程序同样采用原生自动布局，空画布或仅有共享首帧时将两版并排。确认 `saved`、`bound`、`generation_started=false`，记录 `item_nodes.upload`。复制 `plan.json` 为 `layout.json`，补充 `user_id`、`workflow_id`、最新整数 `version`。若返回 `space_id`、`workspace_id`、`team_id`，按原字段保留。视频加入 `source_node_id`，对应同一份首帧。核实文件 ID、哈希和尺寸。

```sh
"$PY" -I -B "$USE/scripts/compare.py" layout layout.json
```

先审阅预览中的空位、模型、参数、连线和文案。授权范围及页面可见性匹配后才写入。

```sh
"$PY" -I -B "$USE/scripts/compare.py" layout layout.json --apply "$EDIT_OP" --out map.json
```

程序用 `canvas capabilities` 校验端口和规格，再用同一版本的 `canvas edit` 批量新建及连线，回读核对位置之外的配置与接线。保存 `map.json` 的标签与节点映射。确认右侧可看到输入及所有分支，图生视频只有一个共享首帧。只摆图时到此停止。

## 3. 重新报价并等待确认

```sh
"$PY" -I -B "$USE/scripts/compare.py" review map.json --only A,B --out ticket.json
```

只跑 B 则直接用 `--only B`。改选 B 后要重开一个仅 B 的报价文件。读回网页手改后的提示词、版本、模型、输入和每项积分，按[确认范围](creation.md#3-确认范围)向用户说明。`review` 不提交。授权有效期最多 300 秒，服务返回更短时取更短。`server_price_lock=false` 表示临提交重读仍不能原子锁价。要求服务端绝对上限时不得提交。

## 4. 仅在明确确认后运行

```sh
"$PY" -I -B "$USE/scripts/compare.py" submit ticket.json --only "$LABELS" --confirmed-credits "$CREDITS" --confirm-operation "$RUN_OP" --out admission.json
```

`LABELS`、`CREDITS`、`RUN_OP` 分别匹配已确认范围、精确总积分和这一份 `ticket.json` 的 `operation_id`。不能仅因拿到文件就执行。脚本每次用同一组 `--mode single --no-include-upstream --node-id …` 报价和运行，提交前再核对。`.attempt` 在发送前独占创建，保留它及原文件，不能删除、复制报价另跑或篡改确认时间。若确认内容已发生变化，先停止并解释差异。

## 5. 找回和仅重做 B

```sh
"$PY" -I -B "$USE/scripts/compare.py" result ticket.json
lightx2v canvas operation get "$W" "$RUN_OP" --kind run --json
lightx2v canvas wait "$W" "$RUN_ID" --until outputs --json
lightx2v canvas download "$W" --run-id "$RUN_ID" --node-id "$NODE_B" -o "$NEW_DEST" --json
```

- `result` 只读，先查原操作，再关联原运行和节点。没有 `run_id` 或出现 `query_original` 就继续核对原回执，不能新建操作。编辑或上传中断时用原标识加 `--kind edit` 或 `--kind upload`，文本用 `--kind text`。先核对原画布、节点和回执，再重建映射。创建中断按 [CLI 恢复说明](cli.md#canvas-operations)处理。
- 没有本地记录时在本人范围用 `canvas list`、`canvas runs "$W" --json`、`canvas status "$W" "$RUN_ID" --json` 和 `canvas outputs "$W" "$RUN_ID" --json` 找回，核对日期、分支、任务和端口。链接过期时按原身份重取。下载校验 `complete`、`failures` 和 SHA256。只对可播放的原片评价效果。
- 仅改 B 时，先保存旧运行及产物身份。用户自己已改好的内容直接读回。获准代改才在同一目录用协作文本接口做最小替换，`edits.json` 形如 `{"edits":[{"old":"缓慢推进","new":"推进速度减半"}]}`。上下文过期、存在多人冲突或找不到唯一原文时停下重读。

```sh
lightx2v canvas text get "$NODE_B" --canvas-id "$W" --kind prompt --json
lightx2v canvas text edit "$NODE_B" --canvas-id "$W" --kind prompt --input @edits.json --operation-id "$TEXT_OP" --json
"$PY" -I -B "$USE/scripts/compare.py" review map.json --only B --out redo-b.json
```

仅想改文案就停在编辑。重做要等新的确认，按新报价只提交 B，原 A 和旧 B 的运行标识继续保留。更换首帧或模型时原映射不再适用，先还原用户意图和新身份再定方案，不覆盖历史分支。
