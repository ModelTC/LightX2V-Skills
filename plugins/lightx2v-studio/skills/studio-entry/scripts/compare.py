"""Narrow adapter to the released LightX2V CLI. No implicit upload, edit, run or retry."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from urllib.parse import urlsplit
from uuid import uuid4

if __name__ == "__main__":
    sys.dont_write_bytecode = True  # Keep the managed Skill directory unchanged.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from quote import LightX2VClient, config, estimate, main, parameters
import lightx2v.cli
from rules import FRESH_SECONDS, Stop, authorize, choose, ident, labels, prices, recover, require, select, units

TOOLS = {"t2i": "text-to-image", "i2v": "video-gen-image", "i2av": "video-gen-image-with-audio"}


def put(path, value):
    # An existing receipt must never be replaced by a new request.
    with open(path, "x", encoding="utf-8", opener=lambda p, f: os.open(p, f, 0o600)) as f:
        json.dump(value, f, ensure_ascii=False, allow_nan=False, indent=2)


def cli(*args, payload=None):
    with tempfile.TemporaryDirectory() as tmp:
        # pip --user requires the user site. Run the selected package by absolute
        # path so the project directory cannot shadow it when -I is unavailable.
        entry = ["-I", "-B", "-m", "lightx2v.cli"] if sys.flags.no_user_site else [
            "-E", "-B", str(Path(lightx2v.cli.__file__).with_name("__main__.py"))]
        cmd = [sys.executable, *entry, *args, "--json"]
        if payload is not None:
            path = Path(tmp) / "request.json"
            put(path, payload)
            cmd.extend(["--input", "@" + str(path)])
        try:
            p = subprocess.run(cmd, capture_output=True, timeout=150, stdin=subprocess.DEVNULL)
            data = json.loads(p.stdout)
        except (subprocess.TimeoutExpired, json.JSONDecodeError):
            raise Stop("未收到可核实的回执。若涉及写入，请凭原操作标识查询，勿重发。") from None
        if p.returncode or not isinstance(data, dict) or data.get("ok") is False:
            raise Stop("CLI 未确认操作。检查版本、登录、权限和参数，若已发送写入请先查原操作。")
        return data


def origin():
    base = config().base_url.rstrip("/")
    loc = urlsplit(base)
    require(loc.hostname and loc.username is None and loc.password is None and not loc.query and not loc.fragment
            and not loc.path and loc.port != 0
            and (loc.scheme == "https" or loc.scheme == "http" and loc.hostname in {"127.0.0.1", "localhost", "::1"}),
            "请核对安全的 Studio 服务地址。")
    return base


def context(request, *, write=False):
    require(origin() == request["origin"], "服务地址已变化。")
    info = cli("doctor")
    require(info["protocol"] == "public-canvas-v1" and info["enabled"] and info["supported"]
            and info["account_allowed"] and info["user_id"] == request["user_id"],
            "账号或画布权限不符。")
    if write:
        require(info.get("new_operations_allowed") is True, "当前无法新建操作。")
    return ident(request["workflow_id"])


def read_graph(request):
    graph = cli("canvas", "get", ident(request["workflow_id"]))
    require(graph["workflow_id"] == request["workflow_id"] and graph["user_id"] == request["user_id"]
            and graph["visibility"] == "private", "请定位本人可编辑的私有画布。")
    for key in ("space_id", "workspace_id", "team_id"):
        require(graph.get(key) == request.get(key), "项目空间不匹配。")
    return graph


def candidates(request):
    """Read the catalog without sending the creative text or media."""
    require(set(request) <= {"origin", "tasks", "prompt", "parameters", "image_size", "member_plan"}
            and request["origin"] == origin(), "请核对服务和筛选条件。")
    tasks = request["tasks"]
    image = request.get("image_size")
    require(isinstance(tasks, list) and tasks and len(set(tasks)) == len(tasks)
            and (set(tasks) <= {"i2v", "i2av"} if image else tasks == ["t2i"]),
            "按一张静态首帧筛视频，或仅筛文生图。")
    accepted, skipped = [], []
    with LightX2VClient(config(), notify_updates=False) as client:
        index = {(m["task"], m["model_cls"]): m for m in client.list_models()["models"]
                 if m["stage"] == "single_stage"}
        for task in tasks:
            specs = client.model_specs(task, stage="single_stage")["specs"]
            for spec in specs:
                model = spec["model_cls"]
                entry = index.get((task, model))
                if not entry or spec["task"] != task or spec["stage"] != "single_stage":
                    continue
                try:
                    plans = entry.get("supported_plans", [])
                    require(entry.get("allowed") is not False and
                            ("member_plan" not in request or request["member_plan"] in plans),
                            "账号套餐尚未确认支持。")
                    values = parameters(spec, request.get("parameters", {}), request["prompt"], image)
                except Stop as why:
                    skipped.append(dict(task=task, model=model, reason=str(why)))
                    continue
                accepted.append(dict(task=task, model=model, parameters=values, supported_plans=plans,
                                     output=spec.get("output"), inputs=spec["inputs"],
                                     capabilities=spec.get("capabilities", {})))
    return {"candidates": accepted, "excluded": skipped, "entitlement_verified": False, "submitted": False}


def variants(plan):
    require(set(plan) <= {"origin", "user_id", "space_id", "workspace_id", "team_id", "workflow_id",
                         "version", "prompt", "image_size", "source_node_id", "variants"}, "包含未识别的方案字段。")
    require(plan["origin"] == origin(), "请核对服务地址。")
    if "user_id" in plan and "workflow_id" not in plan:
        require(cli("doctor")["user_id"] == plan["user_id"], "报价账号不符。")
    rows = plan["variants"]
    require(isinstance(rows, list) and len(rows) >= 2 and isinstance(plan["prompt"], str) and plan["prompt"].strip(), "比较需要至少两个模型和完整文案。")
    for row in rows:
        require(set(row) == {"label", "task", "model", "parameters"}, "每个分支需要明确模型、标记和参数。")
    options = cli("models")["models"]
    choose(rows, [dict(task=m["task"], model=m["model_cls"], allowed=m.get("allowed")) for m in options if m["stage"] == "single_stage"])
    video = rows[0]["task"] != "t2i"
    require(video == bool(plan.get("image_size")), "首帧方案需要真实尺寸，文生图请省略尺寸。")
    return rows


def compare_prices(plan):
    rows = variants(plan)
    results = []
    with LightX2VClient(config(), notify_updates=False) as client:
        for v in rows:
            observed = estimate(client, v["task"], v["model"], v["parameters"],
                                plan["prompt"], plan.get("image_size"))
            results.append({"label": v["label"], **observed})
    return {"estimates": results, "total": sum(r["quoted_credits"] for r in results), "submitted": False}


def source(graph, node_id):
    if not node_id:
        return None
    src = next((n for n in graph["nodes"] if n["id"] == ident(node_id)), None)
    require(src and src["tool_id"] == "image-input", "需要一个已保存的静态首帧节点。")
    files = src["output_value"]["out-image"]
    require(len(files) == 1 and files[0]["status"] == "ready", "首帧缺失、未就绪或不唯一。")
    file = files[0]
    require(file.get("user_id", graph["user_id"]) == graph["user_id"]
            and file.get("workflow_id", graph["workflow_id"]) == graph["workflow_id"]
            and file.get("file_id") and file.get("sha256"), "无法绑定首帧的归属和版本。")
    return {k: file[k] for k in ("file_id", "sha256", "width", "height")}


def build_items(plan, graph, rows):
    src = plan.get("source_node_id")
    asset = source(graph, src)
    require(bool(asset) == bool(plan.get("image_size")) and
            (not asset or {k: asset[k] for k in ("width", "height")} == plan["image_size"]),
            "素材与询价条件不匹配。")
    queries = []
    for v in rows:
        require("model" not in v["parameters"], "模型名称请放在分支顶层。")
        queries.append({"tool_id": TOOLS[v["task"]], "parameters": {"model": v["model"], **v["parameters"]}})
    caps = cli("canvas", "capabilities", graph["workflow_id"], payload={"queries": queries})
    require(caps["version"] == graph["version"] and len(caps["items"]) == len(rows), "画布版本或可用规格变化。")
    # One row for an empty comparison. On occupied boards let Studio find vacancies
    # around the source or main content, respecting measured cards and group bounds.
    new_board = len(rows) <= 3 and all(n["id"] == src for n in graph["nodes"])
    anchor = graph["nodes"][0] if src else None
    items = []
    for index, (v, query) in enumerate(zip(rows, queries)):
        matches = [m for m in caps["items"] if m["selected_model"] == v["model"] and m["tool_id"] == query["tool_id"]]
        require(len(matches) == 1, "模型或工具没有准确匹配，禁止自动替换。")
        m = matches[0]
        spec, ports = m["model_spec"], m["ports"]
        require(m["configuration_status"] == "ready" and m["contract"]["creatable"]
                and spec["task"] == v["task"] and spec["stage"] == "single_stage"
                and spec["model_cls"] == v["model"] and ports["in-text"]["visible"]
                and (not src or ports["in-image"]["visible"] and ports["in-image"]["role"] == "first_frame"),
                "模型未就绪，或输入端口与任务不符。")
        values = parameters(spec, v["parameters"], plan["prompt"], plan.get("image_size"))
        require(m["normalized_parameters"] == {"model": v["model"], **values},
                "服务调整了参数，请核对实际规格后重新规划。")
        label = v["label"]
        items.append(dict(action="create", item_id=label, name=f"{label} · {v['model']}",
                          tool_id=m["tool_id"], parameters=m["normalized_parameters"],
                          text_inputs={"in-text": plan["prompt"]}))
        if new_board:
            start = anchor["x"] + max(820, (anchor.get("width") or 0) + 180) if anchor else 120
            items[-1]["position"] = {"x": start + 720 * index, "y": anchor["y"] if anchor else 120}
        if src:
            items.append(dict(action="connect", item_id="to_" + label, source_node_id=src,
                              source_port_id="out-image", target_node_id="@" + label, target_port_id="in-image"))
    return {"items": items}, asset


def layout(plan, apply):
    wid = context(plan, write=bool(apply))
    graph = read_graph(plan)
    require(graph["version"] == plan["version"], "画布已变更，请重读后再摆放。")
    rows = variants(plan)
    payload, asset = build_items(plan, graph, rows)
    if not apply:
        return {"preview": payload, "version": graph["version"], "saved": False}
    receipt = cli("canvas", "edit", wid, "--version", str(plan["version"]), "--operation-id", ident(apply),
                  payload=payload)
    require(receipt["workflow_id"] == wid and receipt["operation_id"] == apply and receipt["saved"]
            and receipt["bound"] and receipt["generation_started"] is False, "未确认建图结果，请查询原编辑回执。")
    branches = [dict(label=v["label"], node_id=receipt["item_nodes"][v["label"]],
                     model=v["model"], task=v["task"]) for v in rows]
    binding = {k: plan[k] for k in ("origin", "user_id", "workflow_id", "space_id", "workspace_id",
                                   "team_id", "source_node_id") if k in plan}
    binding.update(asset=asset, branches=branches, edit_operation=apply, version=receipt["version"])
    saved = read_graph(binding)
    require(saved["version"] == binding["version"], "保存后画布有新改动，请核对原编辑回执。")
    nodes = checked_nodes(binding, saved, select(branches, labels(branches)))
    creates = [i for i in payload["items"] if i["action"] == "create"]
    require(all(n["name"] == item["name"] and n["data"] == item["parameters"]
                for n, item in zip(nodes, creates)), "保存参数与预览不符，请复查原回执。")
    return binding


def scope(branches):
    require(branches, "不允许空范围。")
    return ["--mode", "single", "--no-include-upstream",
            *(arg for v in branches for arg in ("--node-id", ident(v["node_id"])))]


def checked_nodes(binding, graph, selected):
    src = binding.get("source_node_id")
    require(source(graph, src) == binding["asset"], "首帧已更换，请确认新的素材版本。")
    nodes = {n["id"]: n for n in graph["nodes"]}
    checked = []
    for v in selected:
        node_id = v["node_id"]
        n = nodes.get(node_id)
        video = v["task"] in ("i2av", "i2v")
        require(n and n["tool_id"] == TOOLS[v["task"]] and n["data"]["model"] == v["model"]
                and video == bool(src), "节点已变更或模型不再符合原方案。")
        dependencies = [(e["source_node_id"], e["source_port_id"], e["target_port_id"])
                        for e in graph["connections"] if e["target_node_id"] == node_id]
        require(dependencies == ([(src, "out-image", "in-image")] if video else []),
                "输入连线变化或包含额外上游，暂停运行。")
        require(units(n["data"].get("generation_count", 1)) == 1,
                "对比项必须只生成一份。")
        checked.append(n)
    return checked


def observe(binding, only, *, write=False):
    selected = select(binding["branches"], only)
    wid = context(binding, write=write)
    graph = read_graph(binding)
    nodes = checked_nodes(binding, graph, selected)
    branches = []
    for v, n in zip(selected, nodes):
        text = cli("canvas", "text", "get", v["node_id"], "--canvas-id", wid, "--kind", "prompt")
        require(text["source"].strip(), "请先核对节点的实际提示词。")
        branches.append(dict(**v, name=n["name"], parameters=n["data"], prompt=text["source"],
                             epoch=text["epoch"], count=1))
    q = cli("canvas", "quote", wid, *scope(selected))
    require(q["workflow_id"] == wid and q["accepted"] is False and not q["unquoted_node_ids"],
            "无法确认完整的只读报价。")
    rows = []
    by_id = {v["node_id"]: v for v in branches}
    for item in q["items"]:
        require(item["workflow_id"] == wid and item["tool_id"] == TOOLS.get(item["task_type"]),
                "报价不属于当前画布或任务。")
        branch = by_id.get(item["node_id"])
        preview = item["params_preview"]
        require(branch and item["summary"] == branch["prompt"]
                and preview["model_cls"] == branch["model"] and preview["task"] == branch["task"]
                and all(preview[k] == v for k, v in branch["parameters"].items() if k in preview),
                "报价预览与当前提示词、模型或参数不一致。")
        count = preview.get("generation_count", 1)
        require(units(count) == 1, "报价预览包含额外份数。")
        rows.append(dict(node_id=item["node_id"], task=item["task_type"], model=item["model_cls"],
                         count=item.get("count", 1), credits=item["quoted_credits"]))
    amounts = prices(selected, rows, q["min_credits"], q["max_credits"], q["complete"])
    for v in branches:
        v["credits"] = amounts[v["label"]]
    require(read_graph(binding)["version"] == graph["version"], "询价期间画布已变更，请重新读取。")
    return {"binding": binding, "version": graph["version"], "branches": branches,
            "total": sum(amounts.values()), "server_price_lock": False, "expires_at": q.get("expires_at")}


def review(binding, only):
    now = int(time.time())
    selection = observe(binding, only)
    expiry = selection["expires_at"]
    require(expiry is None or type(expiry) in (int, float) and time.time() < expiry < 10**11,
            "报价时效未知或已过期。")
    return {"selection": selection, "operation_id": "compare-" + uuid4().hex, "reviewed_at": now,
            "valid_until": min(now + FRESH_SECONDS, expiry or now + FRESH_SECONDS)}


def submit(ticket, path, only, budget, confirmation):
    op = ident(ticket["operation_id"])
    require(confirmation == op, "确认标识与本次报价不一致。")
    binding = ticket["selection"]["binding"]
    pending = path.with_name(path.name + ".attempt")
    require(not pending.exists(), "已有提交尝试，请用原报价文件恢复。")
    current = observe(binding, only, write=True)
    authorize(ticket, current, only, budget, time.time())
    # Fail closed even if the client exits after sending but before printing the response.
    put(pending, {"operation_id": op, "workflow_id": binding["workflow_id"]})
    reply = cli("canvas", "run", binding["workflow_id"], *scope(current["branches"]), "--operation-id", op)
    require(reply["operation_id"] == op and reply["mode"] == "single" and reply["accepted"] is True,
            "受理状态未知，请查原操作。")
    return dict(operation_id=op, run_id=ident(reply["run_id"]), status=reply["status"],
                replayed=reply["replayed"], scope=only, quoted_credits=current["total"])


def result(ticket):
    sel = ticket["selection"]
    wid = context(sel["binding"])
    op = ident(ticket["operation_id"])
    r = cli("canvas", "operation", "get", wid, op, "--kind", "run")
    require(r["operation_id"] == op and r["kind"] == "run", "操作不符。")
    observation = recover(sel["branches"], r if r.get("found") else {})
    if "run_id" not in observation:
        return {"operation_id": op, **observation}
    rid = observation["run_id"]
    s = cli("canvas", "status", wid, rid)
    require((s["workflow_id"], s["run_id"]) == (wid, rid), "项目或运行标识不符。")
    outputs = []
    if s.get("outputs_ready") or s["status"] in ("succeeded", "failed", "partial", "cancelled"):
        o = cli("canvas", "outputs", wid, rid)
        require(o["run_id"] == rid, "产物运行标识不符。")
        for file in o.get("outputs") or []:
            outputs.append({k: file.get(k, rid if k == "run_id" else None)
                            for k in ("node_id", "run_id", "task_id", "port_id", "kind", "file_id", "output_name")})
    run = dict(run_id=rid, node_ids=s["nodes_to_run"], nodes=s["nodes"], outputs=outputs, status=s["status"])
    return dict(workflow_id=wid, operation_id=op, outputs_ready=s.get("outputs_ready") is True,
                **recover(sel["branches"], r, run))


def command():
    parser = argparse.ArgumentParser(description="模型对比。只有 layout --apply 写画布，只有 submit 提交计费。")
    sub = parser.add_subparsers(required=True, dest="verb")
    sub.add_parser("origin", help="仅打印已配置的服务来源，不显示凭证")
    for name in ("candidates", "estimate", "layout", "review", "submit", "result"):
        p = sub.add_parser(name, allow_abbrev=False)
        p.add_argument("file", type=Path)
        if name == "layout":
            p.add_argument("--apply", metavar="EDIT_OPERATION_ID")
        if name in ("review", "submit"):
            p.add_argument("--only", required=True, help="本次选中的标签，如 B 或 A,B")
        if name == "submit":
            p.add_argument("--confirmed-credits", type=int, required=True)
            p.add_argument("--confirm-operation", required=True, help="仅在用户明确确认后传入本次报价中的操作标识")
        p.add_argument("--out", type=Path)
    args = parser.parse_args()
    if args.verb == "origin":
        return {"origin": origin()}
    if args.verb == "review" or args.verb == "layout" and args.apply:
        require(args.out, "需要 --out 指向新的私有回执文件。")
    if args.out:
        require(args.out.parent.is_dir() and not os.path.lexists(args.out), "请使用新的回执文件。")
    request = json.loads(args.file.read_text(encoding="utf-8"))
    if args.verb == "candidates":
        value = candidates(request)
    elif args.verb == "estimate":
        value = compare_prices(request)
    elif args.verb == "layout":
        value = layout(request, args.apply)
    elif args.verb == "review":
        value = review(request, args.only.split(","))
    elif args.verb == "submit":
        value = submit(request, args.file, args.only.split(","), args.confirmed_credits, args.confirm_operation)
    else:
        value = result(request)
    if args.out:
        put(args.out, value)
    return value


if __name__ == "__main__":
    main(command)
