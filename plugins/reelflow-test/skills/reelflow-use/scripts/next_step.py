"""Offline decision aid for one ReelFlow operation. No network or tool execution."""
import json
import sys
from pathlib import Path
from datetime import datetime, timezone

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "reelflow-storyboard/scripts"))
from lineage import fingerprint


def compare_fields(snapshot):
    """Compare only fields in the requested patch, ignoring unrelated edits."""
    if not isinstance(snapshot, dict) or set(snapshot) != {"before", "current", "desired"}:
        raise ValueError("Expected before, current and desired objects")
    if any(not isinstance(obj, dict) for obj in snapshot.values()) or not snapshot["desired"]:
        raise ValueError("Expected object snapshots and a nonempty patch")
    before, current, desired = (snapshot[k] for k in ("before", "current", "desired"))
    if not (desired.keys() <= current.keys() and desired.keys() <= before.keys()):
        return "read_back"
    def differs(key, other):
        # Python treats True and 1 as equal. A JSON patch must distinguish them.
        return json.dumps(current[key], sort_keys=True) != json.dumps(other[key], sort_keys=True)

    changed = [k for k in desired if differs(k, desired)]
    if not changed:
        return "verify_remaining_steps"
    if any(differs(k, before) for k in changed):
        return "resolve_concurrent_edit"
    return "rebase_on_latest_version"


def decision(action, reason, *required, retry=False):
    return dict(action=action, reason=reason, safe_to_retry=retry,
                required_evidence=list(required))


def present(obj, key):
    value = obj.get(key)
    return isinstance(value, str) and bool(value.strip())


def valid_version(value, positive=False):
    return (isinstance(value, str) and value.isascii() and value.isdecimal()
            and (not positive or value.strip("0") != ""))


def billing(f, now):
    if f["intent"] == "generate" and not f.get("supports_submit"):
        return decision("not_submitted", "submission_unavailable", "supported_tool")
    cfg = f.get("config")
    keys = ("node_id", "model_id", "edit_version", "input_revision",
            "project_id", "workspace_id", "canvas_id", "mode", "body")
    if not isinstance(cfg, dict) or not all(present(cfg, key) for key in keys):
        return decision("read_back", "configuration_incomplete", *keys)
    if not isinstance(cfg.get("parameters"), dict) or not isinstance(cfg.get("references"), list):
        return decision("read_back", "configuration_incomplete", "parameters", "references")
    if not all(valid_version(cfg[k], positive=True) for k in ("edit_version", "input_revision")):
        return decision("read_back", "invalid_revision", "edit_version", "input_revision")
    digest = fingerprint(cfg)
    q = f.get("quote")
    if not isinstance(q, dict) or not present(q, "quote_ref"):
        return decision("quote", "quote_missing", "quote_ref")
    try:
        expiry = datetime.fromisoformat(q["expires_at"].replace("Z", "+00:00"))
        if expiry.tzinfo is None or expiry <= now:
            return decision("quote", "quote_expired", "expires_at")
    except (KeyError, ValueError, AttributeError, TypeError):
        return decision("quote", "invalid_expiry", "expires_at")
    bound = dict(node_id=cfg["node_id"], model_id=cfg["model_id"],
                 expected_edit_version=cfg["edit_version"],
                 expected_input_revision=cfg["input_revision"], config_fingerprint=digest)
    if any(q.get(k) != v for k, v in bound.items()):
        return decision("quote", "configuration_changed", "current_quote")
    if type(q.get("estimated_credits")) is not int or q["estimated_credits"] < 0:
        return decision("quote", "invalid_cost", "estimated_credits")
    if f["intent"] == "quote":
        return decision("quoted_stop", "quote_only")
    approval = f.get("approval")
    if (not isinstance(approval, dict) or approval.get("approved") is not True
            or type(approval.get("estimated_credits")) is not int or any(
            approval.get(k) != q[k] for k in ("quote_ref", "estimated_credits", "config_fingerprint", "expires_at"))):
        return decision("await_confirmation", "approval_not_bound", "server_approval")
    if not all(present(f, k) for k in ("request_id", "idempotency_key")):
        return decision("block", "missing_request_identity", "request_id", "idempotency_key")
    return decision("check_submission_inputs", "requires_server_authorization", "server_approval")


def next_step(facts, *, now=None):
    """Decide one operation. The host supplies trusted facts and the clock."""
    f = facts
    flags = {"supports_submit", "write_authorized", "readback_verified"}
    choices = {
        "intent": {"save", "quote", "generate"},
        "write": {"none", "pending", "conflict", "unknown", "partial", "missing_edge", "verified"},
        "operation": {"create_node", "update_node", "connect_nodes"},
        "submission": {"none", "sent", "unknown"},
        "task": {"unknown", "running", "failed", "completed"},
    }
    fields = set("snapshot request_id idempotency_key document_revision edit_version node_id "
                 "config quote approval task_id result missing_steps".split())
    if not isinstance(f, dict) or "intent" not in f:
        raise ValueError("intent required")
    for k, v in f.items():
        if k in choices and isinstance(v, str) and v in choices[k]:
            continue
        if k in flags and type(v) is bool:
            continue
        if k not in fields:
            raise ValueError(f"Invalid fact: {k}")

    intent = f["intent"]
    if f.get("submission", "none") != "none":
        if intent != "generate":
            raise ValueError("Submission evidence requires generation intent")
        r = f.get("result")
        match = ("request_id", "task_id", "node_id")
        if not isinstance(r, dict) or not all(present(f, k) and f[k] == r.get(k) for k in match):
            return decision("reconcile_original_request", "unmatched_task", *match)
        if f.get("task") == "completed":
            if r.get("result_stale") is False and present(r, "result_id"):
                return decision("verified_result", "current_result_identified")
            return decision("verify_output", "stale_or_missing_result", "result_id", "result_stale")
        if f.get("task") == "failed":
            return decision("report_failure", "task_failed")
        return decision("check_status", "task_unresolved", "task_id")

    write = f.get("write", "none")
    if write == "unknown":
        return decision("read_back", "write_result_unknown", "node_id", "document_revision")
    if write == "conflict":
        action = compare_fields(f["snapshot"]) if "snapshot" in f else "compare_versions"
        return decision(action, "concurrent_edit", "latest_snapshot")
    if write == "partial":
        return decision("reconcile_partial", "partial_success", "verified_nodes", "missing_edges")
    if write in ("pending", "missing_edge"):
        if not f.get("write_authorized"):
            return decision("clarify_write_scope", "write_not_authorized", "authorization")
        if intent == "generate" and not f.get("supports_submit"):
            return decision("not_submitted", "submission_unavailable")
        op = f.get("operation")
        if not op or (write == "missing_edge" and op != "connect_nodes"):
            return decision("block", "invalid_operation", "operation")
        keys = ["document_revision", "request_id", "idempotency_key"]
        if op == "update_node":
            keys += ["node_id", "edit_version"]
        missing = [k for k in keys if not present(f, k)]
        if missing:
            return decision("block", "missing_write_evidence", *missing)
        if not valid_version(f["document_revision"]) or (op == "update_node" and
                not valid_version(f["edit_version"], positive=True)):
            return decision("block", "invalid_revision", "fresh_versions")
        action = "bind_missing_edge" if write == "missing_edge" else "apply_scoped_change"
        return decision(action, "initial_attempt", "durable_reservation", "post_write_readback")
    if write == "verified" and not (f.get("readback_verified") and present(f, "document_revision")
                                    and present(f, "node_id")):
        return decision("read_back", "unverified_write", "node_id", "document_revision")
    if intent == "save":
        return (decision("saved_stop", "write_verified") if write == "verified"
                else decision("locate_target", "no_target", "snapshot"))
    return billing(f, now or datetime.now(timezone.utc))


if __name__ == "__main__":
    try:
        print(json.dumps(next_step(json.load(sys.stdin)), ensure_ascii=False))
    except (ValueError, KeyError) as exc:
        sys.exit(f"Invalid decision input: {exc}")
