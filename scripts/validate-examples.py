#!/usr/bin/env python3
"""Validate every samples/*.map.json and examples/*.map.json against json-schema/schema.json.

Usage: python3 scripts/validate-examples.py
Exits non-zero if any document fails. Requires `jsonschema` (pip install jsonschema).
"""

import json
import sys
from pathlib import Path

import jsonschema

ROOT = Path(__file__).resolve().parent.parent
SCHEMA = json.loads((ROOT / "json-schema" / "schema.json").read_text())


def main() -> int:
    validator = jsonschema.Draft202012Validator(SCHEMA)
    docs = sorted((ROOT / "samples").glob("*.map.json")) + sorted((ROOT / "examples").glob("*.map.json"))
    if not docs:
        print("no documents found", file=sys.stderr)
        return 1
    failures = 0
    for doc_path in docs:
        doc = json.loads(doc_path.read_text())
        errors = sorted(validator.iter_errors(doc), key=lambda e: list(e.absolute_path))
        if errors:
            failures += 1
            print(f"FAIL {doc_path.relative_to(ROOT)}")
            for err in errors:
                where = "/".join(str(p) for p in err.absolute_path) or "(root)"
                print(f"  {where}: {err.message}")
        else:
            print(f"ok   {doc_path.relative_to(ROOT)}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
