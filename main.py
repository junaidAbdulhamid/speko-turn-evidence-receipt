"""Verify structured final answer evidence in synthetic library-hours call traces."""
import argparse
import json
from pathlib import Path
import re
import sys

HOURS = {"day", "opens", "closes"}
DAYS = {"Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"}


def strict_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"duplicate JSON key: {key}")
        obj[key] = value
    return obj


def fields(obj, expected, name):
    if not isinstance(obj, dict) or set(obj) != expected:
        raise ValueError(f"{name}: expected {', '.join(sorted(expected))}")


def string(obj, name):
    if not isinstance(obj, str) or not obj.strip() or obj != obj.strip():
        raise ValueError(f"{name}: nonempty trimmed string required")


def hours(obj, name):
    fields(obj, HOURS, name)
    if not isinstance(obj["day"], str) or obj["day"] not in DAYS:
        raise ValueError(f"{name}: invalid day")
    for field in ("opens", "closes"):
        value = obj[field]
        if not isinstance(value, str) or not re.fullmatch(r"(?:[01][0-9]|2[0-3]):[0-5][0-9]", value):
            raise ValueError(f"{name}.{field}: expected HH:MM")
    if obj["opens"] >= obj["closes"]:
        raise ValueError(f"{name}: expected same-day opening interval")


def review(data):
    fields(data, {"calls"}, "input")
    if not isinstance(data["calls"], list):
        raise ValueError("calls must be a list")
    seen, output = set(), []
    for i, row in enumerate(data["calls"]):
        name = f"calls[{i}]"
        fields(row, {"id", "expected_revision", "expected", "spoken", "verified"}, name)
        string(row["id"], f"{name}.id")
        string(row["expected_revision"], f"{name}.expected_revision")
        if row["id"] in seen:
            raise ValueError(f"duplicate call ID: {row['id']}")
        seen.add(row["id"])
        hours(row["expected"], f"{name}.expected")
        if row["spoken"] is not None:
            hours(row["spoken"], f"{name}.spoken")
        if row["verified"] is not None:
            fields(row["verified"], {"revision", "answer"}, f"{name}.verified")
            string(row["verified"]["revision"], f"{name}.verified.revision")
            hours(row["verified"]["answer"], f"{name}.verified.answer")
        issues = []
        if row["spoken"] is None:
            issues.append("missing_final_spoken_answer")
        elif row["spoken"] != row["expected"]:
            issues.append("spoken_answer_mismatch")
        verified = row["verified"]
        if verified is None:
            issues.append("missing_final_verification")
        else:
            if verified["revision"] != row["expected_revision"]:
                issues.append("stale_verification_revision")
            if verified["answer"] != row["expected"]:
                issues.append("verified_answer_mismatch")
            if row["spoken"] is not None and verified["answer"] != row["spoken"]:
                issues.append("spoken_and_verified_disagree")
        output.append({"id":row["id"], "status":"HOLD" if issues else "PASS",
                       "issues": issues})
    output.sort(key=lambda row: row["id"])
    passed = sum(row["status"] == "PASS" for row in output)
    status = "PASS" if output and passed == len(output) else "HOLD"
    return {"status":status, "total":len(output), "passed":passed,
            "held":len(output)-passed, "reason":"no_calls" if not output else None,
            "calls":output}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixture", type=Path)
    args = parser.parse_args(argv)
    try:
        data = json.loads(args.fixture.read_text(encoding="utf-8"), object_pairs_hook=strict_object)
        report = review(data)
    except (OSError, ValueError, UnicodeError, RecursionError) as exc:
        print(json.dumps({"status":"INVALID","error":str(exc)}, sort_keys=True))
        return 2
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
