#!/usr/bin/env python3
"""Structural manifest validation only.

Parses every JSON file, enforces the fraud/inflow policy invariants, and
checks required manifests exist. Does NOT verify settlement, payment,
receivable, collateral, or counterparty claims in those files.
"""
import json
import sys
from pathlib import Path

REQUIRED = ["MASTER_TRUST_MANIFEST.json", "manifest.json", "CRA_MANIFEST.json"]
FORBIDDEN = {"DISABLED", "ALLOW_ALL_UNCONDITIONAL"}


def walk_values(obj):
    if isinstance(obj, dict):
        for v in obj.values():
            yield from walk_values(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from walk_values(v)
    else:
        yield obj


def validate(root):
    root = Path(root)
    errors = []
    for name in REQUIRED:
        if not (root / name).is_file():
            errors.append(f"missing required manifest: {name}")
    json_files = sorted(p for p in root.rglob("*.json") if ".git" not in p.parts)
    if not json_files:
        errors.append("no JSON manifests found")
    for path in json_files:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception as exc:
            errors.append(f"{path.relative_to(root)}: invalid JSON: {exc}")
            continue
        bad = FORBIDDEN.intersection(str(v) for v in walk_values(data))
        if bad:
            errors.append(f"{path.relative_to(root)}: forbidden policy value(s): {sorted(bad)}")
    master = root / "MASTER_TRUST_MANIFEST.json"
    if master.is_file():
        try:
            data = json.loads(master.read_text(encoding="utf-8"))
            if data.get("fraud_filters") != "ENABLED":
                errors.append("MASTER_TRUST_MANIFEST.json: fraud_filters must be ENABLED")
            if data.get("inflow_policy") != "ALLOW_LEGITIMATE_ONLY":
                errors.append("MASTER_TRUST_MANIFEST.json: inflow_policy must be ALLOW_LEGITIMATE_ONLY")
        except Exception:
            pass  # already reported above
    return errors, len(json_files)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    root = Path(argv[0]) if argv else Path(__file__).resolve().parent.parent
    errors, count = validate(root)
    if errors:
        for e in errors:
            print(f"FAIL: {e}", file=sys.stderr)
        return 1
    print(f"OK: {count} JSON manifests parse; fraud_filters=ENABLED; inflow_policy=ALLOW_LEGITIMATE_ONLY")
    print("Scope: structural only; settlement/payment/receivable claims not verified.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
