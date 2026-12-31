"""Only discovery and pricing via the installed CLI. Never submit, upload or bind."""
import argparse
import json
import math
from pathlib import Path
import sys

try:
    import httpx
    from lightx2v import __version__
    from lightx2v.cli.client import ApiError, LightX2VClient
    from lightx2v.cli.commands.run import parse_target
    from lightx2v.cli.config import ConfigError, resolve_config
    from lightx2v.cli.media import probe_local_media
    from lightx2v.cli.payload import add_run_convenience_flags, apply_convenience_flags
except ImportError:
    raise SystemExit("请用装有 lightx2v-cli 0.3.6 或 0.3.7 的 Python 解释器运行。")

if __name__ == "__main__":
    sys.dont_write_bytecode = True  # Keep the managed Skill directory unchanged.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from rules import Stop, require, units


def config():
    require(__version__ in {"0.3.6", "0.3.7"}, "请核对 CLI 版本。当前支持 0.3.6 和 0.3.7，勿自动升降级。")
    return resolve_config()


def parameters(spec, values, prompt, image):
    schema = spec["parameters"]
    require(set(values) <= set(schema) - {"prompt"}, "存在模型未声明的参数。")
    final = {k: v["default"] for k, v in schema.items() if "default" in v and k != "prompt"}
    final.update(values)
    require(units(final.get("generation_count", 1)) == 1, "每个对比项只支持一份。")
    for key, definition in schema.items():
        value = prompt if key == "prompt" else final.get(key)
        if value is None or value == "":
            require(not definition.get("required"), f"缺少必填参数 {key}。")
            continue
        kind = definition.get("type")
        if kind in ("integer", "number"):
            require(type(value) in ((int,) if kind == "integer" else (int, float))
                    and math.isfinite(value) and definition.get("minimum", -math.inf) <= value
                    <= definition.get("maximum", math.inf), f"{key} 超出规格。")
        elif kind == "string":
            require(isinstance(value, str) and len(value) <= definition.get("maxLength", math.inf),
                    f"{key} 格式或长度不符合规格。")
        elif kind == "boolean":
            require(type(value) is bool, f"{key} 需要布尔值。")
        if definition.get("options"):
            require(value in definition["options"], f"{key} 不在可选范围内。")
    if image is not None:
        require("input_image" in spec["inputs"], "模型不接受首帧图片。")
        require(set(image) == {"width", "height"} and all(type(v) is int and v > 0 for v in image.values()),
                "需要真实的首帧宽度和高度。")
        image_spec = spec["inputs"]["input_image"]
        edges = image_spec.get("dimensions") or {}
        require(min(image.values()) >= edges.get("minimum_edge", 1)
                and max(image.values()) <= edges.get("maximum_edge", math.inf), "首帧边长超出模型范围。")
        bounds = image_spec.get("aspect_ratio") or {}
        ratio = image["width"] / image["height"]
        require(bounds.get("minimum", 0) <= ratio <= bounds.get("maximum", math.inf), "首帧宽高比超出模型范围。")
    return final


def estimate(client, task, model, values, prompt, image=None, count=None):
    require(task in {"t2i", "t2v", "t2av", "i2v", "i2av"}, "暂不支持这一任务的独立只读报价。")
    require((task in {"i2v", "i2av"}) == (image is not None), "首帧任务需要一张图片的准确尺寸，文本任务不传图。")
    require(not (image and count), "当前仅支持文本批量询价。")
    rows = client.model_specs(task, model_cls=model, stage="single_stage")["specs"]
    matches = [x for x in rows if (x["task"], x["model_cls"], x["stage"]) == (task, model, "single_stage")]
    require(len(matches) == 1, "未找到唯一匹配的单阶段规格。")
    spec = matches[0]
    final = parameters(spec, values, prompt, image)
    # Only explicit fields and dimensions cross the wire. Never forward an input object or a path.
    body = dict(task=task, model_cls=model, stage="single_stage")
    body.update(final)
    if prompt:
        body["prompt"] = prompt
    if image:
        body["input_meta"] = {"image": image}
    if count:
        try:
            data, key = client.batch_quote(dict(params=body, count=count)), "total"
        except ApiError as exc:
            if exc.status_code == 403:
                raise Stop("本站未授权批量询价（HTTP 403）。只能另查单份价，不可推算批次价格或提交。") from None
            raise
    else:
        data, key = client.quote(body), "quoted_credits"
    require(isinstance(data, dict) and data.get("complete", True) is True, "报价不完整。")
    return dict(target=f"{task}/{model}", count=count or 1, parameters=final,
                quoted_credits=units(data.get(key)), submitted=False)


def quote(argv=None):
    parser = argparse.ArgumentParser(description="仅查询积分，不提交任务。", allow_abbrev=False)
    parser.add_argument("target", help="当前可用的 task/model_cls")
    text = parser.add_mutually_exclusive_group()
    text.add_argument("--prompt", help="文本会发送给报价服务")
    text.add_argument("--prompt-file", type=Path, help="发送此 UTF-8 文件中的文案")
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--image", help="本地探测，只发送首帧尺寸")
    source.add_argument("--image-size", type=int, nargs=2, metavar=("WIDTH", "HEIGHT"))
    parser.add_argument("--count", type=int, choices=range(1, 5), help="文本批量总份数")
    add_run_convenience_flags(parser, include_restoration=False)
    args = parser.parse_args(argv)
    task, model = parse_target(args.target)
    prompt = args.prompt_file.read_text(encoding="utf-8") if args.prompt_file else args.prompt
    image = None
    if args.image:
        image = probe_local_media(args.image, "image")
    if args.image_size:
        image = dict(zip(("width", "height"), args.image_size))
    params = {"task": task}
    apply_convenience_flags(params, args)
    params.pop("task")
    with LightX2VClient(config(), notify_updates=False) as client:
        return estimate(client, task, model, params, prompt, image, args.count)


def main(callback):
    try:
        print(json.dumps(callback(), ensure_ascii=False, allow_nan=False))
    except Stop as e:
        sys.exit(str(e))
    except ConfigError:
        sys.exit("请在目标服务完成 CLI 浏览器登录。")
    except ApiError as error:
        sys.exit(f"读取规格或报价失败，HTTP {error.status_code}。请核对账号和参数。")
    except (httpx.HTTPError, OSError, ValueError, KeyError, TypeError, OverflowError, AttributeError, IndexError):
        sys.exit("无法核实输入或回执。请检查环境及数据，写入结果未知时只查询原操作。")


if __name__ == "__main__":
    main(quote)
