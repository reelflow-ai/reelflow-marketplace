"""Build a reproducible local quote binding from a validated v2 sequence."""
import hashlib
import json


def fingerprint(config):
    raw = json.dumps(config, sort_keys=True, ensure_ascii=False,
                     separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def quote_config(sequence, shot, node):
    prompt = shot["prompt"]
    scope = {k: sequence[k] for k in ("project_id", "workspace_id", "canvas_id",
                                      "sequence_id", "sequence_revision", "source_revision")}
    target = {k: node[k] for k in ("node_id", "edit_version", "input_revision")}
    return dict(**scope, **target, shot_id=shot["shot_id"], revision=shot["revision"],
                prompt_revision=prompt["prompt_revision"], model_id=prompt["model_id"],
                mode=prompt["mode"], body=prompt["body"], references=prompt["references"],
                source_node_ids=node.get("source_node_ids", []), duration_s=shot["duration_s"],
                parameters=prompt.get("verified", {}))
