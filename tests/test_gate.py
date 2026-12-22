"""Synthetic MCP replies only. These tests never open a network connection."""
import copy
from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "plugins/reelflow-test/skills/reelflow-use/scripts"))
from guarded_canvas import execute
from next_step import fingerprint, next_step
from validate_sequence import errors
from readonly_probe import probe, ORIGIN, ALLOWED, SERVER


def fixture():
    return json.loads((HERE / "fixtures/sequence.json").read_text(encoding="utf-8"))


class Provenance(unittest.TestCase):
    def setUp(self):
        self.record = fixture()
        self.take = self.record["shots"][1]["take"]
        self.prompt = self.record["shots"][2]["prompt"]

    def test_source(self):
        for key, value in (("event_id", "invented"), ("source_shot_id", "S03"),
                           ("source_revision", 9), ("event_id", "turn")):
            with self.subTest(key=key, value=value):
                item = self.take["completed"][0]
                old = item[key]
                item[key] = value
                self.assertIn("undefined event", str(list(errors(self.record))))
                item[key] = old

    def test_observed_early(self):
        self.assertFalse(list(errors(self.record)))
        del self.take["observed_beats"]
        self.assertIn("undefined event", str(list(errors(self.record))))

    def test_unknown_marker(self):
        for value in (" UNKNOWN ", "未知", "null"):
            self.take["end"]["key"] = value
            self.assertTrue(list(errors(self.record)))

    def test_parameter_source(self):
        param = dict(value="16:9", source="mock", source_revision="2",
                     verification_kind="tool_result", verified_at="2026-12-21T11:30:00Z")
        self.prompt.update(verified={"aspect_ratio": param}, model_id="M")
        self.assertFalse(list(errors(self.record)))
        param.update(verification_kind="proposal")
        self.assertTrue(list(errors(self.record)))
        param.update(verification_kind="tool_result")
        del param["verified_at"]
        self.assertTrue(list(errors(self.record)))

    def test_sequence_identity(self):
        self.record["project_id"] = "P"
        self.assertTrue(list(errors(self.record)))
        del self.record["project_id"]
        self.record["updated_at"] = "2020-01-01T00:00:00Z"
        self.assertTrue(list(errors(self.record)))


class Quote(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 1, 1, tzinfo=timezone.utc)
        self.config = dict(project_id="P", workspace_id="W", canvas_id="C", node_id="N",
                           edit_version="8", input_revision="9", body="海风", mode="T2V",
                           model_id="M", parameters={"duration_s": 6, "count": 1}, references=[])
        approval = dict(quote_ref="Q", estimated_credits=20, expires_at="2026-01-01T00:01:00Z",
                        config_fingerprint=fingerprint(self.config))
        self.quote = dict(approval, node_id="N", expected_edit_version="8",
                          expected_input_revision="9", model_id="M")
        self.f = dict(intent="generate", config=self.config, quote=self.quote,
                      supports_submit=True, request_id="req", idempotency_key="k",
                      approval=dict(approval, approved=True))

    def action(self):
        return next_step(self.f, now=self.now)["action"]

    def test_expiry(self):
        self.assertEqual(self.action(), "check_submission_inputs")
        for expiry in ["2026-01-01T00:00:00Z", "2025-12-31T23:59:00Z", "bad", None]:
            self.quote.update(expires_at=expiry)
            self.assertEqual(self.action(), "quote")

    def test_configuration_drift(self):
        for k, value in {"parameters": {"count": 2}, "body": "风停了", "model_id": "B",
                         "input_revision": "10", "references": ["other"], "node_id": "B"}.items():
            self.f.update(config=dict(self.config, **{k: value}))
            self.assertEqual(self.action(), "quote")

    def test_approval_bound(self):
        self.quote["estimated_credits"] += 1
        self.assertEqual(self.action(), "await_confirmation")
        self.f["intent"] = "quote"
        self.assertEqual(self.action(), "quoted_stop")


class Guard(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.db = Path(folder.name) / "audit.sqlite"
        self.seq = fixture()
        self.seq.update(project_id="P", workspace_id="W", canvas_id="C")
        self.op = dict(shot_id="S03", revision=2, sequence_revision=2,
                       operation="update_node", node_id="N", edit_version="3",
                       document_revision="8", request_id="req", idempotency_key="key")
        self.node = dict(id="N", client_id="n", edit_version="3", config={"prompt": "旧"})
        self.canvas = dict(canvas_id="C", workspace_id="W", document_revision="8",
                           nodes=[self.node, dict(id="A", client_id="a")], edges=[])
        self.calls = []
        self.effect = None

    def adapter(self, name, args):
        self.calls.append(name)
        if name == "list_canvases":
            self.assertEqual(args, {"project_id": "P"})
            response = dict(items=[{"canvas_id": "C", "workspace_id": "W"}])
        elif name == "get_canvas":
            response = self.canvas
        else:
            if self.effect == "timeout_before":
                raise TimeoutError
            response = dict(document_revision="9")
            self.canvas["document_revision"] = "9"
            if name == "update_node":
                self.assertEqual(args["expected_edit_version"], "3")
                self.node.update(edit_version="4", config=args["config_patch"])
                if self.effect == "summary":
                    del self.node["config"]
                response.update(node_id="N", edit_version="4")
            elif name == "create_node":
                self.assertEqual(args["expected_document_revision"], "8")
                self.canvas["nodes"].append(dict(id="B", edit_version="1",
                                                 client_id=args["client_id"], config=args["config"]))
                response.update(node_id="B", edit_version="1")
            elif name == "connect_nodes":
                self.canvas["edges"].append(dict(id="E", **args))
                response.update(edge_id="E")
            else:
                self.fail(name)
            if self.effect == "timeout_after":
                raise TimeoutError
        return {"structuredContent": copy.deepcopy(response)}

    def run_op(self):
        digest = fingerprint(dict(sequence=self.seq, operation=self.op))
        return execute(self.adapter, self.db, self.seq, self.op, authorized_digest=digest)

    def test_update(self):
        self.assertEqual(self.run_op()["action"], "saved_stop")
        self.assertEqual(self.calls, ["list_canvases", "get_canvas", "update_node", "get_canvas"])
        db = sqlite3.connect(self.db)
        self.addCleanup(db.close)
        status, evidence = db.execute("select status, evidence from operations").fetchone()
        self.assertEqual(status, "saved_stop")
        self.assertEqual(json.loads(evidence)["shot_id"], "S03")

    def test_summary_not_proof(self):
        self.effect = "summary"
        self.assertEqual(self.run_op()["reason"], "prompt_unverified")

    def test_same_content(self):
        self.node["config"]["prompt"] = self.seq["shots"][2]["prompt"]["body"]
        self.assertEqual(self.run_op()["reason"], "already_matches")
        self.assertNotIn("update_node", self.calls)

    def test_missing_versions_no_io(self):
        for field in ("document_revision", "edit_version"):
            value = self.op.pop(field)
            self.assertEqual(self.run_op()["action"], "block")
            self.assertFalse(self.calls)
            self.op[field] = value

    def test_authorization(self):
        outcome = execute(self.adapter, self.db, self.seq, self.op)
        self.assertEqual(outcome["action"], "block")
        self.assertFalse(self.calls)

    def test_invalid_record_no_io(self):
        del self.seq["shots"][1]["take"]["observed_beats"]
        self.assertEqual(self.run_op()["reason"], "invalid_sequence")
        self.assertFalse(self.calls)

    def test_conflict(self):
        self.node["edit_version"] = "4"
        self.assertEqual(self.run_op()["action"], "block")
        self.assertNotIn("update_node", self.calls)

    def test_request_reservation(self):
        self.effect = "timeout_before"
        self.assertEqual(self.run_op()["action"], "read_back")
        self.assertEqual(self.run_op()["reason"], "request_already_reserved")
        self.op["request_id"] = "new"
        self.assertEqual(self.run_op()["reason"], "request_already_reserved")
        self.assertEqual(self.calls.count("update_node"), 1)

    def test_create_timeout_after_commit(self):
        self.effect = "timeout_after"
        self.op.update(operation="create_node", template=dict(node_type="MOCK",
                       position={}, size={}, config=dict(prompt=self.seq["shots"][2]["prompt"]["body"])))
        self.assertFalse(self.run_op()["safe_to_retry"])
        self.assertEqual(self.calls[-1], "get_canvas")
        self.assertEqual(self.run_op()["action"], "block")
        self.assertEqual(self.calls.count("create_node"), 1)

    def test_edge(self):
        self.op.update(operation="connect_nodes", source_node_id="A", input_binding="ref")
        self.assertEqual(self.run_op()["action"], "saved_stop")
        self.op.update(request_id="req2", idempotency_key="key2", document_revision="9")
        self.assertEqual(self.run_op()["action"], "block")
        self.assertEqual(self.calls.count("connect_nodes"), 1)


class ReadonlyScope(unittest.TestCase):
    def test_readonly_no_private_output(self):
        calls = []

        def rpc(name, **params):
            if name == "thread/start":
                return {"thread": {"id": "private"}}
            if name == "mcpServerStatus/list":
                return {"data": [dict(name=SERVER, httpOrigin=ORIGIN, tools=ALLOWED)]}
            self.assertEqual(name, "mcpServer/tool/call")
            calls.append(params["tool"])
            canvas = dict(canvas_id="private", workspace_id="private", document_revision="2",
                          nodes=[{"config": {"prompt": "private"}}])
            data = {"list_models": dict(items=[]), "list_projects": dict(items=[{"project_id": "private"}]),
                    "list_canvases": dict(items=[canvas]), "get_canvas": canvas}
            return {"structuredContent": data[params["tool"]]}

        result = probe(rpc)
        self.assertNotIn("private", json.dumps(result))
        self.assertEqual(calls, ["list_models", "list_projects", "list_canvases", "get_canvas"])

    def test_wrong_origin(self):
        def rpc(method, **params):
            if method == "thread/start":
                return {"thread": {"id": "test"}}
            self.assertEqual(method, "mcpServerStatus/list")
            return {"data": [dict(name=SERVER, httpOrigin="https://example.org", tools=ALLOWED)]}

        with self.assertRaises(RuntimeError):
            probe(rpc)
