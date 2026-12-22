"""Validate an offline ReelFlow sequence. Never contacts a provider."""
import argparse
import json
import sys
from datetime import datetime
from decimal import Decimal
from pathlib import Path

from lineage import fingerprint, quote_config

try:
    from jsonschema import Draft202012Validator
except ImportError:
    sys.exit("Offline validation needs jsonschema >=4.18,<5")

SCHEMA = Path(__file__).resolve().parents[1] / "schemas/sequence.schema.json"
VALIDATOR = Draft202012Validator(json.loads(SCHEMA.read_text(encoding="utf-8")))


def timestamp(value):
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is None or "T" not in value:
        raise ValueError("expected timestamp with offset")
    return dt


def provenance_errors(sequence, shot):
    prompt = shot.get("prompt", {})
    kinds = {"requested": {"user"}, "suggested": {"proposal"},
             "verified": {"model_schema", "tool_result"}}
    for group, allowed in kinds.items():
        for name, item in prompt.get(group, {}).items():
            if item["verification_kind"] not in allowed:
                yield f"incorrect source for {name}"
            if group == "verified" or "verified_at" in item:
                try:
                    if timestamp(item["verified_at"]) > timestamp(sequence["updated_at"]):
                        yield f"verification newer than sequence: {name}"
                except (KeyError, ValueError):
                    yield f"invalid verification time: {name}"
    if prompt.get("verified") and not prompt.get("model_id"):
        yield "verified settings require model_id"
    if "delivery" in shot:
        delivery = shot["delivery"]
        for field in ("project_id", "workspace_id", "canvas_id", "sequence_revision"):
            if sequence.get(field) != delivery[field]:
                yield f"delivery mismatch: {field}"
        for field in ("prompt_revision", "model_id"):
            if field in delivery and delivery[field] != prompt.get(field):
                yield f"delivery mismatch: {field}"
        if "config_fingerprint" in delivery:
            try:
                if delivery["config_fingerprint"] != fingerprint(quote_config(sequence, shot, delivery)):
                    yield "configuration fingerprint mismatch"
            except (KeyError, TypeError, ValueError):
                yield "incomplete billing configuration"


def prompt_errors(prompt):
    body = prompt["body"]
    if len(body) > prompt.get("max_chars", len(body)):
        yield "prompt over character budget"
    tags, assets, roles = set(), set(), []
    for ref in prompt["references"]:
        tag = ref["tag"].strip()
        asset = ref.get("asset_id", tag).strip()
        if tag in tags or asset in assets or tag in assets or asset in tags:
            yield f"duplicate reference: {tag}"
        if {s.strip() for s in ref["allow"]} & {s.strip() for s in ref["exclude"]}:
            yield f"contradictory transfer: {tag}"
        tags.add(tag)
        assets.add(asset)
        roles.append(ref["role"])
    mode = prompt["mode"]
    required = {"I2V": ["first"], "V2V": ["source"], "first_last": ["first", "last"]}
    for role in required.get(mode, []):
        if roles.count(role) != 1:
            yield f"{mode} needs exactly one {role}"
    if (mode == "T2V" and roles) or (mode == "R2V" and not roles):
        yield f"references incompatible with {mode}"


def errors(sequence):
    invalid = list(VALIDATOR.iter_errors(sequence))
    if invalid:
        for exc in invalid:
            yield f"{exc.json_path}: {exc.message}"
        return

    try:
        if timestamp(sequence["created_at"]) > timestamp(sequence["updated_at"]):
            yield "sequence revision predates creation"
    except ValueError:
        yield "invalid sequence timestamp"
    seen, completed, definitions = set(), set(), {}
    previous = None
    accepted_parent = False
    previous_duration = 0
    total = Decimal(0)
    for shot in sequence["shots"]:
        key = shot["shot_id"]
        for error in provenance_errors(sequence, shot):
            yield f"{key}: {error}"
        if key in seen:
            yield f"{key}: duplicate shot"
        seen.add(key)
        for part in ("take", "prompt", "delivery"):
            if part in shot and shot[part]["revision"] != shot["revision"]:
                yield f"{key}: stale {part}"
        if (previous is None) != (shot["join"] == "start"):
            yield f"{key}: only the first shot starts a sequence"
        if previous is not None and shot["join"] == "continuous":
            for field, value in previous.items():
                if field not in shot["start"] or shot["start"][field] != value:
                    yield f"{key}: continuity mismatch on {field}"

        duration = shot["duration_s"]
        overlap = shot.get("overlap_s", 0)
        if overlap > min(previous_duration, duration):
            yield f"{key}: overlap too long"
        previous_duration = duration
        total += Decimal(str(duration)) - Decimal(str(overlap))
        take = shot.get("take", {})
        source = (key, shot["revision"])
        for beat in shot["beats"] + take.get("observed_beats", []):
            if beat["id"] in definitions:
                yield f"{key}: repeated event {beat['id']}"
            definitions[beat["id"]] = source
            if not beat["start_s"] < beat["end_s"] <= duration:
                yield f"{key}: beat outside shot {beat['id']}"
        events = set()
        for record in take.get("completed", []):
            event = record["event_id"]
            origin = (record["source_shot_id"], record["source_revision"])
            if definitions.get(event) != origin:
                yield f"{key}: undefined event or stale source: {event}"
            if event in events or event in completed:
                yield f"{key}: repeated completion {event}"
            events.add(event)
        observed = {b["id"] for b in take.get("observed_beats", [])}
        if observed and (take.get("verdict") != "accepted" or not observed <= events):
            yield f"{key}: observed beats need accepted evidence"
        if take.get("verdict") == "accepted":
            previous = take["end"]
            for field in shot["end"].keys() - previous.keys():
                yield f"{key}: missing observed field {field}, use null if unknown"
            completed.update(events)
        else:
            previous = shot["end"]
        for field in shot.get("locks", []):
            value = shot["start"].get(field)
            if value is None or value != shot["end"].get(field) or value != previous.get(field):
                yield f"{key}: lock changed or unknown: {field}"
        if "prompt" in shot:
            for error in prompt_errors(shot["prompt"]):
                yield f"{key}: {error}"
            if shot["prompt"]["mode"] == "continuation":
                if not accepted_parent or shot["join"] != "continuous":
                    yield f"{key}: continuation needs an accepted continuous parent"
                if None in shot["start"].values():
                    yield f"{key}: unknown continuation state"
        accepted_parent = take.get("verdict") == "accepted"
    if "total_s" in sequence and total != Decimal(str(sequence["total_s"])):
        yield f"duration mismatch: {total} s"


def reject_constant(value):
    raise ValueError(f"Invalid JSON number: {value}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sequence", type=Path)
    args = parser.parse_args()
    try:
        record = json.loads(args.sequence.read_text(encoding="utf-8"),
                            parse_constant=reject_constant)
        issues = list(errors(record))
    except (OSError, ValueError) as exc:
        sys.exit(str(exc))
    if issues:
        sys.exit("\n".join(issues))
    print(f"Offline record checks passed for {len(record['shots'])} shot(s).")
