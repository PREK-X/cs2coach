"""
Diffs RoundFacts dataclass fields against all fact dicts in the eval JSON.
Run from project root: python evals/check_schema.py
Exits non-zero if any mismatch found.
"""
import dataclasses
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from round_facts import RoundFacts

EVAL_PATH = Path(__file__).parent / "mistake_detector_cases.json"

schema_fields = {f.name for f in dataclasses.fields(RoundFacts)}

eval_data = json.loads(EVAL_PATH.read_text())

used_fields: dict[str, list[str]] = {}  # field -> [case_ids that use it]
for rule, cases in eval_data.items():
    if rule.startswith("_"):
        continue
    for case in cases:
        facts = case.get("facts", {})
        for field in facts:
            used_fields.setdefault(field, []).append(case["case_id"])

in_eval_not_schema = {f: used_fields[f] for f in used_fields if f not in schema_fields}
in_schema_not_eval  = schema_fields - set(used_fields)

ok = True

if in_eval_not_schema:
    ok = False
    print("FAIL — fields in eval facts but NOT in RoundFacts schema:")
    for field, cases in sorted(in_eval_not_schema.items()):
        print(f"  '{field}'  (used by: {', '.join(cases)})")
else:
    print("OK — all eval fact fields exist in RoundFacts schema")

if in_schema_not_eval:
    # Not a hard failure — schema can have fields the current evals don't exercise
    print("\nINFO — schema fields not yet exercised by any eval fact dict:")
    for field in sorted(in_schema_not_eval):
        print(f"  '{field}'")

sys.exit(0 if ok else 1)
