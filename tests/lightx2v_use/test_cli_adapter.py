"""Offline adapter checks, with the released CLI installed. No account is read."""
import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch, call

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parents[1] / "plugins/lightx2v-studio/skills/studio-entry/scripts"
sys.path.insert(0, str(SCRIPTS))
import rules

HAS_CLI = importlib.util.find_spec("lightx2v") is not None
if HAS_CLI:
    import compare
    import quote


@unittest.skipUnless(HAS_CLI, "requires lightx2v-cli 0.3.6 or 0.3.7")
class TestAdapter(unittest.TestCase):
    def setUp(self):
        self.src = json.loads((HERE / "coffee.json").read_text(encoding="utf-8"))
        self.rows = self.src["variants"]
        self.w = self.src["project"]
        self.only_b = self.rows[1:]
        self.a, self.b = [v["node_id"] for v in self.rows]

    def client(self):
        c = Mock()
        c.model_specs.return_value = {"specs": [{
            "model_cls": "m", "task": "i2av", "stage": "single_stage",
            "parameters": {"prompt": {"type": "string", "required": True},
                           "video_duration_seconds": {"type": "integer", "minimum": 4, "maximum": 10},
                           "enhance_prompt": {"type": "boolean", "default": False}},
            "inputs": {"input_image": {"dimensions": {"minimum_edge": 300},
                                       "aspect_ratio": {"minimum": .4, "maximum": 2.5}}}}]}
        c.quote.return_value = {"quoted_credits": 17}
        return c

    def test_help_leaves_managed_skill_unchanged_even_without_bytecode_flag(self):
        with tempfile.TemporaryDirectory() as tmp:
            scripts = Path(tmp) / "scripts"
            shutil.copytree(SCRIPTS, scripts, ignore=shutil.ignore_patterns("__pycache__"))
            for helper in ("compare.py", "quote.py"):
                subprocess.run([sys.executable, "-I", scripts / helper, "--help"], cwd=tmp,
                               check=True, capture_output=True, timeout=15)
                self.assertFalse(list(scripts.rglob("*.pyc")))

    def test_supported_cli_and_unverified_version(self):
        with patch.object(quote, "resolve_config") as resolve:
            for version in ("0.3.6", "0.3.7"):
                with patch.object(quote, "__version__", version):
                    self.assertIs(quote.config(), resolve.return_value)
            resolve.reset_mock()
            with patch.object(quote, "__version__", "0.3.8"), self.assertRaises(rules.Stop):
                quote.config()
            resolve.assert_not_called()

    def test_metadata_only(self):
        c = self.client()
        size = {"width": 540, "height": 960}
        rec = quote.estimate(c, "i2av", "m", {"video_duration_seconds": 5}, "text", size)
        self.assertFalse(rec["submitted"])
        self.assertEqual(c.method_calls, [
            call.model_specs("i2av", model_cls="m", stage="single_stage"),
            call.quote(dict(task="i2av", model_cls="m", stage="single_stage", video_duration_seconds=5,
                            prompt="text", enhance_prompt=False, input_meta={"image": size}))])

    def test_unknown_fields_and_incompatible_conditions_do_not_reach_billing(self):
        normal = dict(width=540, height=960)
        for params, image in [({}, None), ({"input_image": "local.jpg"}, normal), ({}, dict(normal, path="a")),
                              ({}, dict(width=50, height=90)), ({}, dict(width=300, height=3000)),
                              ({"video_duration_seconds": 3}, normal), ({"enhance_prompt": 1}, normal)]:
            c = self.client()
            with self.assertRaises(rules.Stop):
                quote.estimate(c, "i2av", "m", params, "text", image)
            c.quote.assert_not_called()

    def test_complete_zero_is_different_from_missing_price(self):
        c = self.client()
        size = dict(width=540, height=960)
        for reply in ({}, {"quoted_credits": 0, "complete": False}, {"quoted_credits": True}):
            c.quote.return_value = reply
            with self.assertRaises(rules.Stop):
                quote.estimate(c, "i2av", "m", {}, "text", size)
        c.quote.return_value = {"quoted_credits": 0, "complete": True}
        self.assertEqual(quote.estimate(c, "i2av", "m", {}, "text", size)["quoted_credits"], 0)

    def test_origin_does_not_emit_userinfo_or_query_secrets(self):
        with patch.object(compare, "config") as config:
            for bad in ("http://studio.invalid", "https://name:secret@studio.invalid",
                        "https://studio.invalid/?token=secret", "https://studio.invalid/a"):
                config.return_value = SimpleNamespace(base_url=bad)
                with self.assertRaises(rules.Stop):
                    compare.origin()
            config.return_value = SimpleNamespace(base_url="https://studio.invalid/")
            self.assertEqual(compare.origin(), "https://studio.invalid")

    def test_exact_scope(self):
        self.assertEqual(compare.scope(self.only_b),
                         ["--mode", "single", "--no-include-upstream", "--node-id", self.b])
        self.assertEqual(compare.scope(self.rows)[3:], ["--node-id", self.a, "--node-id", self.b])
        with self.assertRaises(rules.Stop):
            compare.scope([])

    def test_wrong_account_or_space(self):
        request = dict(workflow_id=self.w, user_id="u", origin="https://studio.invalid")
        with patch.object(compare, "cli") as cli, patch.object(compare, "origin", return_value=request["origin"]):
            cli.return_value = dict(user_id="v", enabled=True, supported=True, account_allowed=True,
                                    protocol="public-canvas-v1", new_operations_allowed=True)
            with self.assertRaises(rules.Stop):
                compare.context(request)
            cli.return_value = dict(**request, visibility="private", workspace_id="other")
            with self.assertRaises(rules.Stop):
                compare.read_graph(request)

    def test_extra_inputs_and_unverified_source_versions(self):
        asset = dict(self.src["asset"], file_id="fixture")
        binding = dict(branches=self.rows, asset=asset, source_node_id="input")
        target = dict(id=self.b, tool_id="video-gen-image-with-audio", data={"model": self.only_b[0]["model"]})
        graph = dict(workflow_id=self.w, user_id="self", nodes=[
            dict(id="input", tool_id="image-input", output_value={"out-image": [dict(asset, status="ready")]}),
            target], connections=[dict(source_node_id="input", target_node_id=self.b,
                                      source_port_id="out-image", target_port_id="in-image")])
        self.assertEqual(compare.checked_nodes(binding, graph, self.only_b), [target])
        with self.assertRaises(rules.Stop):
            compare.checked_nodes(dict(binding, asset=dict(asset, sha256="other")), graph, self.only_b)
        graph["connections"].append(dict(graph["connections"][0], source_node_id="paid"))
        with self.assertRaises(rules.Stop):
            compare.checked_nodes(binding, graph, self.only_b)

    def test_submit_fails_closed_on_lost_response(self):
        selected = dict(binding={"workflow_id": self.w}, branches=self.only_b, total=3050)
        ticket = dict(operation_id="op", reviewed_at=100, valid_until=400, selection=selected)
        with tempfile.TemporaryDirectory() as folder, patch.object(compare, "observe", return_value=selected), \
                patch.object(compare.time, "time", return_value=120), patch.object(compare, "cli") as cli:
            path = Path(folder) / "review.json"
            compare.put(path, ticket)
            with self.assertRaises(rules.Stop):
                compare.submit(ticket, path, ["B"], 3050, "other")
            with self.assertRaises(rules.Stop):
                compare.submit(ticket, path, ["B"], 3049, "op")
            cli.assert_not_called()
            cli.side_effect = rules.Stop("dropped")
            for _ in range(2):
                with self.assertRaises(rules.Stop):
                    compare.submit(ticket, path, ["B"], 3050, "op")
            cli.assert_called_once_with("canvas", "run", self.w, *compare.scope(self.only_b), "--operation-id", "op")
            self.assertTrue(Path(str(path) + ".attempt").is_file())
            with self.assertRaises(FileExistsError):
                compare.put(path, ticket)

    def test_result_unknown_only_queries_original(self):
        ticket = dict(operation_id="op", selection=dict(binding={"workflow_id": self.w}, branches=self.only_b))
        with patch.object(compare, "context", return_value=self.w), patch.object(compare, "cli") as cli:
            cli.return_value = dict(operation_id="op", kind="run", found=False)
            self.assertEqual(compare.result(ticket)["action"], "query_original")
            cli.assert_called_once_with("canvas", "operation", "get", self.w, "op", "--kind", "run")

    def test_result_filters_signed_urls(self):
        d = self.src["cli"]
        ticket = dict(operation_id=d["operation"]["operation_id"],
                      selection=dict(binding={"workflow_id": self.w}, branches=self.rows))
        status = dict(d["status"], workflow_id=self.w, outputs_ready=True)
        outputs = dict(run_id=status["run_id"], outputs=[dict(v, url="secret") for v in d["outputs"]])
        with patch.object(compare, "context", return_value=self.w), patch.object(compare, "cli") as cli:
            cli.side_effect = [d["operation"], status, outputs]
            result = compare.result(ticket)
            self.assertTrue(result["outputs_ready"])
            self.assertNotIn("secret", json.dumps(result))
            self.assertEqual([v["node_id"] for v in result["results"]], [self.a, self.b])
