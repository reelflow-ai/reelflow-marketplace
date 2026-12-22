"""Host API for one authorized, non-billable canvas operation. No transport by default."""
from copy import deepcopy
import json
from pathlib import Path
import sqlite3
import sys

from next_step import decision, fingerprint, next_step

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "reelflow-storyboard/scripts"))
from validate_sequence import errors


def unwrap(response):
    """Accept only a successful MCP structuredContent object, never prose or old previews."""
    if (not isinstance(response, dict) or response.get("isError", False) is not False
            or not isinstance(response.get("structuredContent"), dict)):
        raise ValueError("unverified MCP response")
    return response["structuredContent"]


def find_node(canvas, key, value):
    matches = [n for n in canvas["nodes"] if n[key] == value]
    if len(matches) > 1:
        raise ValueError("ambiguous node")
    return matches[0] if matches else None


def read(call, seq):
    scope = {k: seq[k] for k in ("canvas_id", "workspace_id")}
    canvas = unwrap(call("get_canvas", scope))
    if any(canvas[k] != v for k, v in scope.items()):
        raise ValueError("canvas scope mismatch")
    if not all(isinstance(canvas[k], list) for k in ("nodes", "edges")):
        raise ValueError("incomplete snapshot")
    if not str(canvas["document_revision"]).isdigit():
        raise ValueError("invalid canvas revision")
    return canvas


def plan(seq, shot, op, canvas):
    """Map a prompt-only patch, host-approved node template or explicit reference."""
    tool = op["operation"]
    if op["document_revision"] != canvas["document_revision"]:
        raise ValueError("stale document")
    if tool == "update_node":
        node = find_node(canvas, "id", op["node_id"])
        if not node or node["edit_version"] != op["edit_version"]:
            raise ValueError("stale node")
        return dict(node_id=node["id"], expected_edit_version=node["edit_version"],
                    config_patch={"prompt": shot["prompt"]["body"]})
    args = dict(workspace_id=seq["workspace_id"], client_id=op["idempotency_key"],
                expected_document_revision=canvas["document_revision"])
    if tool == "create_node":
        if find_node(canvas, "client_id", args["client_id"]):
            raise ValueError("existing client ID")
        template = op["template"]
        if set(template) != {"node_type", "position", "size", "config"}:
            raise ValueError("unexpected node template")
        if template["config"]["prompt"] != shot["prompt"]["body"]:
            raise ValueError("different prompt")
        return {**args, **template}
    if tool != "connect_nodes":
        raise ValueError("unsupported operation")
    source, target = op["source_node_id"], op["node_id"]
    if (source == target or not find_node(canvas, "id", source)
            or not find_node(canvas, "id", target)):
        raise ValueError("invalid endpoints")
    edge = dict(source_node_id=source, target_node_id=target, input_binding=op["input_binding"])
    if any(all(e[k] == v for k, v in edge.items()) for e in canvas["edges"]):
        raise ValueError("edge exists")
    return {**args, **edge}


def evidence(op, shot, canvas, receipt):
    """Never infer prompt contents from ID, version or preview alone."""
    revision = canvas["document_revision"]
    if (not receipt or receipt.get("document_revision") != revision
            or int(revision) <= int(op["document_revision"])):
        return decision("read_back", "unmatched_write_revision", "receipt", "document_revision")
    tool = op["operation"]
    if tool == "connect_nodes":
        node_id = op["node_id"]
        if not any(e["id"] == receipt["edge_id"] and e["target_node_id"] == node_id
                   and e["source_node_id"] == op["source_node_id"]
                   and e["input_binding"] == op["input_binding"] for e in canvas["edges"]):
            return decision("reconcile_partial", "edge_unverified", "edge_id")
    else:
        node_id = receipt["node_id"]
        node = find_node(canvas, "id", node_id)
        if not node or node["edit_version"] != receipt["edit_version"]:
            return decision("read_back", "node_unverified", "edit_version")
        if tool == "update_node" and node_id != op["node_id"]:
            return decision("block", "wrong_target")
        if tool == "create_node" and node["client_id"] != op["idempotency_key"]:
            return decision("block", "wrong_client_id")
        if (node.get("config") or {}).get("prompt") != shot["prompt"]["body"]:
            return decision("reconcile_partial", "prompt_unverified", "readable_prompt")
    return next_step(dict(intent="save", write="verified", readback_verified=True,
                          document_revision=revision, node_id=node_id))


def execute(call, journal, sequence, operation, *, authorized_digest=None):
    """Host injects a scoped adapter and a digest from independent authorization.
    Journal must be a persistent, access-controlled SQLite path shared by all workers.
    """
    sequence, operation = deepcopy((sequence, operation))
    issues = list(errors(sequence))
    if issues:
        return decision("block", "invalid_sequence", "corrected_sequence")
    op = operation
    if not isinstance(op, dict):
        return decision("block", "invalid_operation")
    digest = fingerprint({"sequence": sequence, "operation": op})
    if not authorized_digest or digest != authorized_digest:
        return decision("block", "missing_scoped_authorization")
    try:
        shot = next(s for s in sequence["shots"] if s["shot_id"] == op["shot_id"])
        if ("prompt" not in shot or op["revision"] != shot["revision"]
                or op["sequence_revision"] != sequence["sequence_revision"]):
            raise ValueError("wrong revision")
        keys = ("operation", "document_revision", "request_id", "idempotency_key",
                "node_id", "edit_version")
        facts = {k: op[k] for k in keys if k in op}
        check = next_step(dict(facts, intent="save", write="pending", write_authorized=True))
        if check["action"] != "apply_scoped_change":
            return check
        if not journal or str(journal) == ":memory:":
            return decision("block", "persistent_journal_required")
        projects = unwrap(call("list_canvases", {"project_id": sequence["project_id"]}))
        if not any(x["canvas_id"] == sequence["canvas_id"]
                   and x["workspace_id"] == sequence["workspace_id"] for x in projects["items"]):
            raise ValueError("canvas outside project")
        before = read(call, sequence)
        args = plan(sequence, shot, op, before)
        if op["operation"] == "update_node":
            current = find_node(before, "id", op["node_id"])
            if (current.get("config") or {}).get("prompt") == shot["prompt"]["body"]:
                return decision("saved_stop", "already_matches")
    except (KeyError, TypeError, ValueError, StopIteration, OSError):
        return decision("block", "invalid_or_stale_preconditions", "latest_snapshot")

    # Commit reservation BEFORE the call. A crash leaves an unresolved entry, never a retry.
    db = sqlite3.connect(journal)
    try:
        with db:
            db.execute("""CREATE TABLE IF NOT EXISTS operations(
                request_id TEXT PRIMARY KEY, idem TEXT UNIQUE, digest TEXT,
                status TEXT, evidence TEXT, updated_at TEXT DEFAULT CURRENT_TIMESTAMP)""")
            cursor = db.execute("INSERT OR IGNORE INTO operations(request_id,idem,digest,status) VALUES (?,?,?,?)",
                                (op["request_id"], op["idempotency_key"], digest, "reserved"))
            if not cursor.rowcount:
                return decision("read_back", "request_already_reserved", "original_receipt")
        receipt = {}
        try:
            receipt = unwrap(call(op["operation"], args))
        except (OSError, ValueError, RuntimeError):
            pass  # Unknown outcome. Reconcile below, never send a second write.
        try:
            after = read(call, sequence)
            outcome = evidence(op, shot, after, receipt)
        except (OSError, KeyError, TypeError, ValueError, RuntimeError):
            outcome = decision("read_back", "write_result_unknown", "current_snapshot")
        record = {k: receipt[k] for k in ("node_id", "edge_id", "edit_version", "document_revision")
                  if k in receipt}
        record.update(project_id=sequence["project_id"], workspace_id=sequence["workspace_id"],
                      canvas_id=sequence["canvas_id"], source_revision=sequence["source_revision"],
                      sequence_id=sequence["sequence_id"], sequence_revision=sequence["sequence_revision"],
                      shot_id=shot["shot_id"], revision=shot["revision"],
                      prompt_revision=shot["prompt"]["prompt_revision"], operation=op["operation"],
                      reason=outcome["reason"])
        with db:
            db.execute("UPDATE operations SET status=?, evidence=?, updated_at=CURRENT_TIMESTAMP WHERE request_id=?",
                       (outcome["action"], json.dumps(record), op["request_id"]))
        return outcome
    finally:
        db.close()
