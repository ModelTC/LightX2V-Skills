# LightX2V Studio 的创作规则与两种接入方式

当前插件使用本地 CLI。下表的远程列用于设计和模拟测试，尚未完成联调。

## 分工

- **LightX2V-Skills** 维护入口、[创作决策](../plugins/lightx2v-studio/skills/studio-entry/references/creation.md)、[桌面操作](../plugins/lightx2v-studio/skills/studio-entry/references/desktop.md)、本地适配器和验收。`scripts/rules.py` 不做 I/O，定义选择、计价、授权和按原身份恢复的判断。远程版从同一创作规则生成面向工具的说明，复用验收数据，不向客户端分发 Python 作为执行前提。
- **lightx2v-studio-cli** 提供独立命令、登录和结构化回执。发布版 0.3.6 自带 `lightx2v-canvas`。候选版 0.3.7 同时分发 `lightx2v-use`，两份内容由 Skills 仓库导出。Codex 可自动匹配本地创作 Skill，插件入口优先沿用它。本地命令示例见[操作手册](../plugins/lightx2v-studio/skills/studio-entry/references/compare-cli.md)。
- **Studio 服务端**管理授权、素材、画布、任务、费用和持久化状态。候选修复只涉及原生画布显示。未来 OAuth 服务端直接复用这些服务，不能通过 shell 调用 CLI。

## 实际接口对照

下面的 `canvas` 等命令均以 `lightx2v` 开头。`compare.py` 等脚本随插件和 CLI 0.3.7 的创作 Skill 提供。远程候选支持单个视频目标。已有画布仅支持一个符合条件的 `t2v` 或 `i2v` 节点，不能直接复用本次两个 `i2av` 分支。两条路径都需要本人授权。标“待开发”的能力不能用于本阶段验收。

| 操作 | CLI 0.3.6、0.3.7 与本包 | 关键输入与返回 | 权限和费用 | 远程候选及缺口 |
|---|---|---|---|---|
| 连接 | `compare.py origin`、`doctor --json`、`canvas context` | 服务、用户、协议、已有目录绑定和能否新建操作 | 登录独立，读取不生成。缺空间字段时核对网页 | `studio_status` 检查可用性、授权范围、积分和准入。待开发明确的可编辑空间与宿主身份对照 |
| 模型 | `models`、`models --task … --model-cls …`、`compare.py candidates` | 任务、阶段、参数、输入、输出、套餐限制 | 只读，筛选时不发送文案或媒体。目录不能证明有生成权限 | `studio_models` 提供 i2v、t2v、i2av、t2av，缺 t2i 及跨类型一致的可用性筛选 |
| 定位 | `canvas list --search`、`canvas get`、`canvas runs`，独立历史用 `list` | 项目名、时间、workflow_id、所有者、版本、节点、运行 | 本人私有、可编辑，重名先消歧。只读 | `studio_find` 搜索本人任务、图片、请求、画布和节点。待补项目版本、可编辑权限和私有深链 |
| 打开 | Codex 内置浏览器打开核实过的私有项目地址 | 来源、workflow_id、页面账号及项目名 | 不开分享，不转交 CLI 凭证，不产生任务 | 仍为宿主操作。远程服务提供核实过的私有链接，浏览器会话独立登录 |
| 原始素材 | `canvas upload` 或复用已保存的静态输入 | 许可文件、版本、operation_id，返回节点、file_id、哈希和尺寸 | 获准上传，只传一次。检查 saved 及 bound，无生成 | `studio_find` 的 images，`studio_prepare` 的 upload 和 `studio_result`。待补受控宿主引用到画布输入节点的绑定。远程端不接受本机文件路径 |
| 建图、连线 | `canvas create`、`capabilities`、`edit`、`text get/edit`、`compare.py layout` | 原版本、端口、同批别名、文案及操作标识，返回 item_nodes、连接、版本、epoch | 确认后写私有项目。先在右侧打开空项目，提交生成另行确认 | 待开发带版本前置条件的项目创建、节点修改、连线、协作文本和编辑回执 |
| 只读报价 | `quote.py`、`compare.py estimate`，建图后 `review` 用 `canvas quote` | 先用参数和尺寸，再用明确节点、single 和禁用上游。检查每份、总价与完整性 | 不上传、不建单、不预占。`run --quote` 会继续提交，禁止用于纯询价 | `studio_quote` 支持单个视频或单节点，返回 quote_id。待补 t2i、精确多节点清单及统一过期语义 |
| 授权运行 | `compare.py submit` 使用 `canvas run` | 账号、空间、输入版本、参数、报价、确认范围、operation_id，返回 accepted、run_id | 确认后重价，超额或变化即停。客户端复核没有服务端锁价能力 | `studio_prepare` 按 request_id、目标、quote_id、max_credits 创建待确认项。待补整个多节点范围的原子上限、局部失败与重做 |
| 实时进度 | `canvas status/stream/wait` 和 Studio 自带运行发现 | workflow_id、run_id、nodes_to_run、task_id、状态和产物准备情况 | 只读。关闭页面不结束任务。取消另需授权 | `studio_result` 按 request_id 或 task_id 短等至多 10 秒。待补多节点状态、缺口恢复和进度订阅 |
| 断线与重做 | `canvas operation get --kind …`、`compare.py result`、`canvas runs` | 原操作、运行、节点、任务及输出端口 | 查询不重发。重做先重新报价确认，仅为选中项创建新操作 | `studio_find` 请求历史、`studio_result` 原请求恢复。待补整组映射、丢回执后按节点找回和单分支继承 |
| 交付 | `canvas outputs/download`，独立任务 `query/result` | 原任务、运行、节点、输出名、下载清单、SHA256 | 读取授权结果。过期重取，失败保留成功分支 | `studio_result` 现有单项结果。待补完整多分支及跨会话历史、可撤销的交付引用与按原身份续取 |

## 下一阶段的边界

远程插件计划使用独立的插件 ID，通过 Streamable HTTP 连接 Studio。本包不包含远程服务配置或凭证。下列权限和接口以接入时的服务声明为准。

1. 保留 `studio.read`。按动作分开核对 `studio.upload`、`studio.canvas`、`studio.generate` 和 `studio.cancel`。当前候选的画布权限不能直接推定为可编辑任意画布。按账号、空间、项目、素材及令牌资源重新检查权限，登录和付费确认独立。
2. 把同一目标清单的版本、输入、参数、费用上限和操作标识绑定为一次有效授权。服务端在接受任务时原子校验。同一标识只返回原回执，未知结果保持待查。取消只影响明确目标。
3. 打包时只换执行说明及 `mcp.json`，移除本地解释器、CLI、媒体工具和本地路径依赖。两个市场的插件 ID、配置、凭证各自独立。不上线前不把远程候选当成可用服务，不因失败切换执行方式。
4. [固定回执](../tests/lightx2v_use/coffee.json) 中 `cli` 是隔离站真实回执的字段摘录，`future_mcp_simulation` 为假设的未来格式。两边使用同一首帧哈希、文案和节点身份。仅用于比较决策，未实现新的协议。在没有 CLI、Python、FFmpeg 的独立客户端上按[验收表](lightx2v-use-acceptance.md)重跑，并增加 OAuth 登录、续期、撤销、权限降低及跨空间拒绝。
