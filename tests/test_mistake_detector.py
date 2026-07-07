import json
from pathlib import Path

import pytest

from mistake_detector import force_buy_low_odds, died_untraded_entry, no_utility_on_full_buy

CASES_PATH = Path(__file__).parent.parent / "evals" / "mistake_detector_cases.json"

with open(CASES_PATH) as f:
    _ALL_CASES = json.load(f)

RULES = {
    "force_buy_low_odds": force_buy_low_odds,
    "died_untraded_entry": died_untraded_entry,
    "no_utility_on_full_buy": no_utility_on_full_buy,
}


class FakeFacts:
    def __init__(self, **kwargs):
        self.__dict__.update(kwargs)


def _collect_cases():
    params = []
    for rule_name, fn in RULES.items():
        for case in _ALL_CASES.get(rule_name, []):
            params.append((rule_name, fn, case))
    return params


@pytest.mark.parametrize(
    "rule_name,fn,case", _collect_cases(),
    ids=[f"{r}::{c['case_id']}" for r, _, c in _collect_cases()],
)
def test_rule_case(rule_name, fn, case):
    facts = FakeFacts(**case["facts"])
    result = fn(facts)
    got_flag = result["code"] if result else None
    expect_flag = case["expect_flag"]

    assert got_flag == expect_flag, (
        f"[{rule_name}::{case['case_id']}] expected flag={expect_flag!r}, got={got_flag!r}. "
        f"facts={case['facts']}"
    )

    if expect_flag is not None and "expect_severity" in case:
        got_severity = result["severity"]
        expect_severity = case["expect_severity"]
        assert got_severity == expect_severity, (
            f"[{rule_name}::{case['case_id']}] expected severity={expect_severity!r}, "
            f"got={got_severity!r}. facts={case['facts']}"
        )
