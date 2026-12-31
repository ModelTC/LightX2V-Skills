"""Transport-independent checks for one-output comparisons. No I/O or model list."""
import re


FRESH_SECONDS = 300  # Client confirmation window, never a server price guarantee.


class Stop(ValueError):
    """A condition that needs a fresh observation or a decision from the user."""


def require(condition, reason):
    if not condition:
        raise Stop(reason)


def ident(value):
    require(isinstance(value, str) and re.fullmatch(r"[a-zA-Z0-9][\w.:-]{0,127}", value),
            "缺少有效标识，请从原始回执重新定位。")
    return value


def units(value):
    require(type(value) is int and value >= 0, "积分未确定，不能执行。")
    return value


def labels(items):
    names = [i["label"] for i in items]
    require(names and all(re.fullmatch("[A-Z]", n) for n in names)
            and len(set(names)) == len(names), "分支必须有唯一的大写字母标记。")
    return names


def choose(candidates, available):
    """Respect the creator's order and constraints, never substitute a model."""
    labels(candidates)
    offered = {(m["task"], m["model"]) for m in available if m.get("allowed") is not False}
    keys = [(v["task"], v["model"]) for v in candidates]
    require(len({model for _, model in keys}) == len(keys), "同一模型只保留一份。")
    require(all(k in offered for k in keys), "指定模型不可用，请重新核对账号和任务类型。")
    require({k[0] for k in keys} <= {"i2v", "i2av"} or {k[0] for k in keys} == {"t2i"},
            "同一组只比较文生图，或同一张首帧的视频。")
    return keys


def select(branches, only):
    names = labels(branches)
    ids = [ident(v["node_id"]) for v in branches]
    require(len(set(ids)) == len(ids), "多个分支指向同一节点。")
    require(only and len(set(only)) == len(only) and set(only) <= set(names),
            "必须明确列出要执行的已有分支，不接受重复或未知标记。")
    by_label = {v["label"]: v for v in branches}
    return [by_label[name] for name in only]


def prices(selected, items, minimum, maximum, complete):
    """Both transports must attest to an exact, complete, single-output scope."""
    require(selected and complete is True, "报价不完整，请检查未报价节点。")
    by_id = {item["node_id"]: item for item in items}
    require(len(by_id) == len(items) and set(by_id) == {v["node_id"] for v in selected},
            "报价与选中的节点不符，可能包含上游、遗漏或重复项。")
    result = {}
    for v in selected:
        row = by_id[v["node_id"]]
        require(row["model"] == v["model"] and row["task"] == v["task"]
                and units(row["count"]) == 1, "计费模型、任务类型或数量已变化。")
        result[v["label"]] = units(row["credits"])
    require(sum(result.values()) == units(minimum) == units(maximum),
            "各项费用与合计不一致，或只能取得区间报价。")
    return result


def authorize(previous, current, only, budget, now):
    start, end = previous["reviewed_at"], previous["valid_until"]
    require(type(start) is int and type(end) in (int, float) and start <= now < end <= start + FRESH_SECONDS,
            "报价已过期或时效不符，请重新确认。")
    require(previous["selection"] == current, "项目、输入、模型、范围或价格变化，请重新报价并确认。")
    require(labels(current["branches"]) == only and units(current["total"]) == units(budget),
            "执行范围或积分与本次确认不符。")


def recover(selected, operation, run=None):
    """Return observations only. Missing acknowledgement never becomes a retry."""
    rid = operation.get("run_id")
    if operation.get("accepted") is not True or not rid:
        return {"state": "unresolved", "action": "query_original"}
    if run is None:
        return {"run_id": ident(rid), "action": "inspect_run"}
    expected = {ident(v["node_id"]) for v in selected}
    require(rid == run["run_id"] and len(selected) == len(expected) == len(run["node_ids"])
            and expected and set(run["node_ids"]) == expected,
            "运行范围或身份不匹配，停止归属结果。")
    labels(selected)
    outputs = run["outputs"]
    require(all(o["node_id"] in run["node_ids"] and o["run_id"] == rid for o in outputs),
            "产物来自其他节点或运行。")
    results = []
    for branch in selected:
        node = branch["node_id"]
        state = run["nodes"].get(node, {})
        files = [o for o in outputs if o["node_id"] == node]
        require(len(files) <= 1, "出现多个输出，请按原端口和任务逐一核实。")
        file = files[0] if files else {}
        task = state.get("task_id") or file.get("task_id")
        require(not file or task and task == file.get("task_id"), "任务与产物不匹配。")
        results.append(dict(label=branch["label"], node_id=node, model=branch["model"],
                            status=state.get("status"), task_id=task, artifact=file or None))
    return {"run_id": rid, "status": run["status"], "results": results, "action": "observe"}
