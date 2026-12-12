"""Offline evaluation of binary forecasts. No network or broker code."""
import argparse
from datetime import datetime, timezone
import json
from math import isfinite
from pathlib import Path
import re
from statistics import fmean

ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9:_-]{0,63}")
MAX_BYTES = 2_000_000

def read_rows(path):
    with Path(path).open("rb") as stream:
        data = stream.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("input exceeds 2 MB")
    rows = json.loads(data)
    if not isinstance(rows, list):
        raise ValueError("expected a list of records")
    return rows

def iso(value):
    if not isinstance(value, str) or "T" not in value:
        raise ValueError("timestamp must be ISO 8601 with timezone")
    t = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if t.tzinfo is None:
        raise ValueError("timestamp must have timezone")
    return t.astimezone(timezone.utc)

def field(value):
    if not isinstance(value, str) or not ID.fullmatch(value):
        raise ValueError("event and revision must be short identifiers")
    return value

def table(rows, allowed, required):
    result = {}
    for row in rows:
        if not isinstance(row, dict) or not required <= row.keys() or row.keys() - allowed:
            raise ValueError("invalid record fields")
        key = (field(row["event"]), field(row["revision"]))
        if key in result:
            raise ValueError("duplicate event and revision")
        result[key] = row
    return result

def probability(value):
    if type(value) not in (int, float) or not 0 <= value <= 1 or not isfinite(value):
        raise ValueError("probability must be a number in [0, 1]")
    return float(value)

BASE = {"event", "revision"}
F = BASE | {"issued_at", "closes_at", "probability"}
S = BASE | {"settled_at", "status"}

def score(forecasts, outcomes):
    f = table(forecasts, F | {"baseline"}, F)
    o = table(outcomes, S | {"outcome"}, S)
    for item in o.values():
        iso(item["settled_at"])
        status = item["status"]
        if status not in ("final", "void", "pending"):
            raise ValueError("invalid result status")
        if status == "final":
            if type(item.get("outcome")) is not int or item["outcome"] not in (0, 1):
                raise ValueError("final outcome must be the integer 0 or 1")
        elif "outcome" in item:
            raise ValueError("only final outcomes may have a value")
    evaluated, paired, reference = [], [], []
    counts = dict(late=0, unmatched=0, pending=0, void=0, early_result=0)
    for key, item in f.items():
        issued, close = iso(item["issued_at"]), iso(item["closes_at"])
        p = probability(item["probability"])
        baseline = probability(item["baseline"]) if "baseline" in item else None
        other = o.get(key)
        if issued >= close:
            counts["late"] += 1
        elif other is None:
            counts["unmatched"] += 1
        elif other["status"] != "final":
            counts[other["status"]] += 1
        elif iso(other["settled_at"]) < close:
            counts["early_result"] += 1
        else:
            y = other["outcome"]
            brier = (p - y) ** 2
            evaluated.append(brier)
            if baseline is not None:
                paired.append(brier)
                reference.append((baseline - y) ** 2)
    return {
        "forecasts": len(f), "scored": len(evaluated), "paired": len(paired),
        "excluded": counts, "model_brier_all": fmean(evaluated) if evaluated else None,
        "model_brier_paired": fmean(paired) if paired else None,
        "baseline_brier_paired": fmean(reference) if reference else None,
        "coin_flip_brier_paired": 0.25 if paired else None,
    }

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("forecasts")
    parser.add_argument("results")
    args = parser.parse_args()
    try:
        result = score(read_rows(args.forecasts), read_rows(args.results))
    except (ValueError, OSError) as exc:
        parser.exit(2, f"Invalid input: {exc}\n")
    print(json.dumps(result, indent=2, allow_nan=False))

if __name__ == "__main__":
    main()
