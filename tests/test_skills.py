"""Offline contract tests. Docstrings identify scenarios for manual prompt replays."""
import json
import re
import sys
import unittest
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator

HERE = Path(__file__).resolve().parent
PLUGIN = HERE.parent / "plugins/reelflow-test"
SKILLS = PLUGIN / "skills"
for directory in ("reelflow-storyboard", "reelflow-use"):
    sys.path.insert(0, str(SKILLS / directory / "scripts"))

from next_step import next_step
from lineage import fingerprint, quote_config
from validate_sequence import VALIDATOR, errors


def reference(tag, role):
    return {"tag": tag, "role": role, "allow": [role], "exclude": ["配乐"]}


class OfflineSequence(unittest.TestCase):
    def setUp(self):
        self.sequence = json.loads((HERE / "fixtures/sequence.json").read_text(encoding="utf-8"))
        self.a, self.b, self.c = self.sequence["shots"]
        self.prompt = self.c["prompt"]

    def valid(self):
        self.assertEqual(list(errors(self.sequence)), [])

    def fails(self, issue):
        self.assertTrue(any(issue in err for err in errors(self.sequence)), issue)

    def test_01_product(self):
        """银色旋钮首帧，6 秒内沿轴推近并停留一秒，字标完整。"""
        self.c.update(duration_s=6, purpose="展示旋钮", join="start",
                      start={"logo": "完整"}, end={"logo": "完整"}, locks=["logo"],
                      beats=[dict(id="push", start_s=0, end_s=5, action="沿轴线缓推"),
                             dict(id="hold", start_s=5, end_s=6, action="停在完整字标上")])
        self.sequence.update(shots=[self.c], total_s=6)
        self.prompt.update(mode="I2V", references=[reference("旋钮图", "first")],
                           body="银色旋钮保持原轮廓和字标。前五秒沿轴线缓推，最后一秒停住。")
        self.valid()
        self.c["end"]["logo"] = "缺损"
        self.c["beats"][-1]["end_s"] = 6.01
        self.fails("lock changed")
        self.fails("outside shot")
        self.prompt["references"] = []
        self.fails("one first")

    def test_02_dialogue(self):
        """甲问，乙先反应再答，保持相向视线、手部静止与清晰口型。"""
        self.a.update(purpose="问答", duration_s=4,
                      start={"axis": "甲左乙右"}, end={"axis": "甲左乙右"}, locks=["axis"],
                      beats=[dict(id="ask", start_s=0, end_s=1.5, action="甲看右", speaker="甲",
                                  line="你看过了？", voice="on_screen", framing="稳定近景"),
                             dict(id="pause", start_s=1.5, end_s=2, action="乙眨眼"),
                             dict(id="reply", start_s=2, end_s=4, action="乙看左", speaker="乙",
                                  line="没有。", voice="on_screen", framing="手不遮嘴")])
        del self.a["take"]
        self.sequence.update(shots=[self.a], total_s=4)
        self.valid()
        del self.a["beats"][0]["speaker"]
        del self.a["beats"][2]["framing"]
        self.fails("speaker")
        self.fails("framing")

    def test_03_take(self):
        """上镜提前插钥匙，下镜不得重复插入或使用原计划终点。"""
        self.valid()
        self.c["start"] = self.b["end"]
        self.c["beats"][0]["id"] = "insert"
        self.fails("continuity mismatch")
        self.fails("repeated event")

    def test_04_reference(self):
        """固定机位，人物图、走廊图和环绕视频分别只给脸、空间和动作。"""
        refs = [reference("甲", "identity"), reference("乙", "space"), reference("丙", "motion")]
        refs[-1].update(asset_id="movie", exclude=["运镜", "人物", "原声"])
        self.prompt.update(mode="R2V", references=refs)
        self.valid()
        refs.append(dict(reference("另一个标签", "camera"), asset_id="movie"))
        self.fails("duplicate reference")
        refs.pop()
        refs[2]["allow"].append("运镜")
        self.fails("contradictory transfer")

    def test_06_length(self):
        """离线只要正文，按 Unicode 码点含标点、空格、换行计算 80 字。"""
        self.prompt["body"] = "字" * 76 + "。 🪶\n"
        self.valid()
        self.prompt["body"] += "末"
        self.fails("over character budget")

    def test_07_revision(self):
        """第二镜改用右手，旧片和旧文案失效，后续起点须跟着调整。"""
        self.b["revision"] += 1
        self.fails("stale take")
        del self.b["take"]
        self.b["end"]["key"] = "乙右手"
        self.c["revision"] += 1
        self.fails("continuity mismatch")
        self.fails("stale prompt")
        self.fails("accepted continuous parent")

    def test_08_first_last(self):
        """固定机位室内到室外仅 1 秒，路径需 3 秒。提示冲突，不擅改时长。"""
        self.prompt.update(mode="first_last", references=[reference("室内", "first")])
        self.fails("one last")
        self.prompt["references"].append(reference("室外", "last"))
        self.c["duration_s"] = 1
        self.fails("outside shot")
        self.fails("duration mismatch")

    def test_unknown_terminal_state(self):
        self.c["start"]["key"] = self.b["take"]["end"]["key"] = None
        self.fails("unknown continuation state")

    def test_delivery_evidence(self):
        self.sequence.update(project_id="P", workspace_id="W", canvas_id="C")
        self.prompt.update(model_id="M")
        self.c["delivery"] = dict(project_id="P", workspace_id="W", canvas_id="C", node_id="N",
                                  sequence_revision=2, prompt_revision=1, result_id="R",
                                  model_id="M", quote_id="Q", request_id="req", idempotency_key="k",
                                  edit_version="2", input_revision="4",
                                  document_revision=8, status="verified", revision=2)
        delivery = self.c["delivery"]
        delivery["config_fingerprint"] = fingerprint(quote_config(self.sequence, self.c, delivery))
        self.fails("evidence")
        self.c["delivery"].update(task_id="T", evidence="本次任务 T 的结果回读")
        self.valid()
        self.prompt["body"] += "。"
        self.fails("configuration fingerprint mismatch")
        self.c["delivery"]["revision"] = 1
        self.fails("stale delivery")

    def test_transition(self):
        self.c["join"] = "transition"
        self.fails("bridge")
        self.c.update(bridge="叠化到次日", overlap_s=0.3)
        self.sequence["total_s"] = 7.7
        self.prompt["mode"] = "T2V"
        self.valid()


class CanvasDecisions(unittest.TestCase):
    def setUp(self):
        self.base = dict(intent="save", operation="update_node", write="pending",
                         write_authorized=True, document_revision="8", edit_version="3",
                         node_id="N", request_id="req", idempotency_key="key")

    def test_05_update_only(self):
        self.assertEqual(next_step(self.base)["action"], "apply_scoped_change")
        self.base.update(write="verified", task="completed")
        self.assertEqual(next_step(self.base)["action"], "read_back")
        self.base.update(readback_verified=True)
        self.assertEqual(next_step(self.base)["action"], "saved_stop")
        with self.assertRaises(ValueError):
            next_step(dict(self.base, submission="sent"))

    def test_09_conflict(self):
        self.assertEqual(next_step(dict(self.base, write="conflict"))["action"], "compare_versions")
        snapshot = dict(before={"body": "海风", "x": 1}, desired={"body": "潮水退去"})
        for current, expected in [
            ({"body": "风停了"}, "resolve_concurrent_edit"),
            ({"body": "潮水退去"}, "verify_remaining_steps"),
            ({"body": "海风", "x": 2}, "rebase_on_latest_version"),
            ({"x": 2}, "read_back"),
        ]:
            with self.subTest(current=current):
                snapshot["current"] = current
                result = next_step(dict(self.base, write="conflict", snapshot=snapshot))
                self.assertEqual(result["action"], expected)
                self.assertFalse(result["safe_to_retry"])

    def test_10_partial_batch(self):
        for state, action in [("partial", "reconcile_partial"), ("unknown", "read_back"),
                              ("missing_edge", "bind_missing_edge")]:
            result = next_step(dict(self.base, operation="connect_nodes", write=state))
            self.assertEqual(result["action"], action)
            self.assertFalse(result["safe_to_retry"])

    def test_11_no_submission_or_old_preview(self):
        facts = dict(intent="generate", task="completed")
        self.assertEqual(next_step(facts)["action"], "not_submitted")
        facts.update(submission="unknown", node_id="N", request_id="req", task_id="T")
        self.assertEqual(next_step(facts)["action"], "reconcile_original_request")
        result = dict(node_id="N", request_id="req", task_id="old", result_stale=False, result_id="R")
        facts.update(submission="sent", result=result)
        self.assertEqual(next_step(facts)["action"], "reconcile_original_request")
        result.update(task_id="T", result_stale=True)
        self.assertEqual(next_step(facts)["action"], "verify_output")
        result.update(result_stale=False)
        self.assertEqual(next_step(facts)["action"], "verified_result")

    def test_quote_scope(self):
        self.assertEqual(next_step(dict(intent="quote", write="pending"))["action"], "clarify_write_scope")
        with self.assertRaises(ValueError):
            next_step(dict(intent="generate", supports_submit="false"))

    def test_write_identity(self):
        for key in ["request_id", "idempotency_key", "edit_version", "document_revision", "node_id"]:
            case = self.base.copy()
            del case[key]
            result = next_step(case)
            self.assertEqual(result["action"], "block")
            self.assertIn(key, result["required_evidence"])


class Package(unittest.TestCase):
    def test_manifest(self):
        manifest = json.loads((PLUGIN / ".codex-plugin/plugin.json").read_text(encoding="utf-8"))
        self.assertEqual((PLUGIN / manifest["skills"]).resolve(), SKILLS.resolve())
        self.assertTrue((PLUGIN / manifest["mcpServers"]).is_file())
        self.assertEqual(len(list(SKILLS.glob("*/SKILL.md"))), 4)
        for f in SKILLS.glob("*/SKILL.md"):
            header = yaml.safe_load(f.read_text(encoding="utf-8").split("---", 2)[1])
            ui = yaml.safe_load((f.parent / "agents/openai.yaml").read_text(encoding="utf-8"))
            self.assertEqual(f.parent.name, header["name"])
            self.assertIn("$" + header["name"], ui["interface"]["default_prompt"])
        Draft202012Validator.check_schema(VALIDATOR.schema)

    def test_links(self):
        for f in SKILLS.rglob("*.md"):
            for link in re.findall(r"\]\(([^)]+)\)", f.read_text(encoding="utf-8")):
                target = (f.parent / link).resolve()
                self.assertTrue(target.is_file() and SKILLS.resolve() in target.parents, link)


if __name__ == "__main__":
    unittest.main()
