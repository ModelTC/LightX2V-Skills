"""Same project and source, two transports. This is not an MCP client or a live MCP test."""
import copy
import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "plugins/lightx2v-studio/skills/studio-entry/scripts"))
from rules import Stop, authorize, choose, prices, recover, select

COFFEE = json.loads((HERE / "coffee.json").read_text(encoding="utf-8"))
PAIR = COFFEE["variants"]
A, B = [v["node_id"] for v in PAIR]


def cli_example():
    d = COFFEE["cli"]
    catalog = [dict(task=m["task"], model=m["model_cls"]) for m in d["models"]]
    q = d["quote"]
    items = [dict(node_id=r["node_id"], model=r["model_cls"], task=r["task_type"],
                  count=1, credits=r["quoted_credits"]) for r in q["items"]]
    s = d["status"]
    run = dict(run_id=s["run_id"], node_ids=s["nodes_to_run"], status=s["status"], nodes=s["nodes"],
               outputs=[dict(x, run_id=s["run_id"]) for x in d["outputs"]])
    return catalog, items, q["min_credits"], q["max_credits"], q["complete"], d["operation"], run


def remote_example():
    d = COFFEE["future_mcp_simulation"]["structuredContent"]
    if d["project_id"] != COFFEE["project"]:
        raise Stop("Unexpected project")
    catalog = [dict(task=m["operation"], model=m["id"]) for m in d["models"]]
    targets = d["targets"]
    items = [dict(node_id=t["node"], model=t["model"], task=t["operation"],
                  count=t["copies"], credits=t["cost"]) for t in targets]
    op = dict(operation_id=d["request_id"], accepted=d["admitted"], run_id=d["execution"])
    run = dict(run_id=d["execution"], node_ids=[t["node"] for t in targets], status=d["state"],
               nodes={t["node"]: dict(status=t["state"], task_id=t["job"]) for t in targets},
               outputs=[dict(t["artifact"], run_id=d["execution"], task_id=t["job"], node_id=t["node"])
                        for t in targets])
    return catalog, items, d["total_credits"], d["total_credits"], d["complete"], op, run


class TestDecisions(unittest.TestCase):
    def test_transport_parity_without_positional_assumptions(self):
        def decide(example):
            models, items, low, high, complete, op, run = example()
            choice = choose(PAIR, models)
            selected = select(PAIR, ["A", "B"])
            totals = prices(selected, items, low, high, complete)
            redo = select(PAIR, ["B"])
            approval = dict(branches=selected, total=sum(totals.values()), asset=COFFEE["asset"],
                            prompt=COFFEE["prompt"], project=COFFEE["project"])
            authorize(dict(selection=approval, reviewed_at=1, valid_until=301), approval, ["A", "B"], high, 2)
            return (choice, totals, redo, op["operation_id"], recover(selected, {}),
                    recover(selected, op), recover(selected, op, run))

        public = decide(cli_example)
        self.assertEqual(public, decide(remote_example))
        self.assertEqual(public[1], {"A": 500, "B": 3050})
        self.assertEqual([v["node_id"] for v in public[2]], [B])
        self.assertEqual(public[4]["action"], "query_original")
        self.assertEqual(public[5]["action"], "inspect_run")
        self.assertEqual([i["node_id"] for i in public[6]["results"]], [A, B])
        self.assertEqual([r["node_id"] for r in COFFEE["cli"]["quote"]["items"]], [B, A])

    def test_catalog_cannot_substitute_a_disallowed_or_missing_model(self):
        for offered in (PAIR[:1], [PAIR[0], dict(PAIR[1], allowed=False)]):
            with self.assertRaises(Stop):
                choose(PAIR, offered)
        for bad in (dict(PAIR[1], task="t2i"), dict(PAIR[0], label="B"), dict(PAIR[1], label="A")):
            with self.assertRaises(Stop):
                choose([PAIR[0], bad], [PAIR[0], bad])

    def test_text_models_and_arbitrary_catalog_ids(self):
        rows = [dict(label=v, task="t2i", model="new-" + v) for v in ("A", "B")]
        self.assertEqual(choose(rows, rows[::-1]), [("t2i", "new-A"), ("t2i", "new-B")])

    def test_selection_is_explicit_and_unique(self):
        self.assertEqual(select(PAIR, ["B", "A"]), PAIR[::-1])
        for only in ([], ["C"], ["B", "B"], [""]):
            with self.assertRaises(Stop):
                select(PAIR, only)
        with self.assertRaises(Stop):
            select([PAIR[0], dict(PAIR[1], node_id=A)], ["B"])

    def test_invalid_quotes(self):
        for example in (cli_example, remote_example):
            _, items, low, high, _, _, _ = example()
            for bad in [items[:1], items + items, items + [dict(items[0], node_id="upstream")]]:
                with self.assertRaises(Stop):
                    prices(PAIR, bad, low, high, True)
            for values in [dict(credits=-1), dict(credits=True), dict(credits=None),
                           dict(count=2), dict(count=True), dict(model="substitute"), dict(task="t2i")]:
                with self.assertRaises(Stop):
                    prices(PAIR, [dict(items[0], **values), items[1]], low, high, True)
            for args in [(low, high, False), (low-1, high, True), (low+1, high+1, True)]:
                with self.assertRaises(Stop):
                    prices(PAIR, items, *args)
            with self.assertRaises(Stop):
                prices(PAIR[1:], items, low, high, True)

    def test_fresh_exact_review_including_changes_with_same_total(self):
        selection = dict(branches=PAIR, prices=[500, 3050], total=3550, prompt=COFFEE["prompt"],
                         account="qa", space="personal", version=5, asset=COFFEE["asset"])
        ticket = dict(selection=selection, reviewed_at=100, valid_until=400)
        only = ["A", "B"]
        for key, value in (("version", 6), ("prompt", "slow"), ("account", "other"), ("space", "team"),
                           ("prices", [501, 3049]), ("asset", dict(COFFEE["asset"], sha256="changed"))):
            with self.assertRaises(Stop):
                authorize(ticket, dict(selection, **{key: value}), only, 3550, 150)
        for scope, budget, now in [(["B"], 3550, 150), (only, 3551, 101), (only, 3550, 99), (only, 3550, 400)]:
            with self.assertRaises(Stop):
                authorize(ticket, selection, scope, budget, now)
        with self.assertRaises(Stop):
            authorize(dict(ticket, valid_until=401), selection, only, 3550, 200)

    def test_partial_failure_and_unknown_acceptance(self):
        for example in (cli_example, remote_example):
            _, _, _, _, _, op, data = example()
            run = copy.deepcopy(data)
            run["outputs"] = [o for o in run["outputs"] if o["node_id"] == B]
            run["nodes"][A]["status"] = "ERROR"
            run["status"] = "failed"
            result = recover(PAIR, op, run)
            self.assertIsNone(result["results"][0]["artifact"])
            self.assertEqual(result["results"][1]["artifact"]["node_id"], B)
            self.assertEqual(recover(PAIR, dict(op, accepted=False), run)["action"], "query_original")
            self.assertEqual(recover(PAIR, {"accepted": True})["action"], "query_original")

    def test_wrong_identity_does_not_attach_results(self):
        for example in (cli_example, remote_example):
            *_, op, run = example()
            for update in [dict(node_ids=[A]), dict(node_ids=[A, A, B]), dict(run_id="other"),
                           dict(outputs=run["outputs"] * 2)]:
                with self.assertRaises(Stop):
                    recover(PAIR, op, dict(run, **update))
            for field in ("node_id", "task_id", "run_id"):
                broken = copy.deepcopy(run)
                broken["outputs"][0][field] = "wrong"
                with self.assertRaises(Stop):
                    recover(PAIR, op, broken)
