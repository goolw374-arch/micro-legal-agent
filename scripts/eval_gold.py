"""Compare review JSON against gold JSON (category + severity matching)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVAL = ROOT / "data/eval"
CONTRACTS = ROOT / "data/samples/private/contracts"

CASES = [
    ("c001", EVAL / "gold_c001.json", CONTRACTS / "c001_gz_1page/review.json"),
    ("c004", EVAL / "gold_c004.json", CONTRACTS / "c004_hrb_1page/review.json"),
    ("c006", EVAL / "gold_c006.json", CONTRACTS / "c006_bj_4pages/review.json"),
    ("c008", EVAL / "gold_c008.json", CONTRACTS / "c008_km_3pages/review.corrected.json"),
    ("c010", EVAL / "gold_c010.json", CONTRACTS / "c010_xa_3person/review.corrected.json"),
]


def _match(gold: list[dict], pred: list[dict]) -> dict:
    used: set[int] = set()
    exact = 0
    severity_ok = 0
    fn: list[dict] = []

    for g in gold:
        index = None
        same_severity = False
        for i, p in enumerate(pred):
            if i in used:
                continue
            if p.get("category_id") != g["category_id"]:
                continue
            if p.get("severity") == g["severity"]:
                index = i
                same_severity = True
                break
            if index is None:
                index = i
        if index is None:
            fn.append(g)
            continue
        used.add(index)
        exact += 1
        severity_ok += int(same_severity)

    fp = [p for i, p in enumerate(pred) if i not in used]
    gold_high = [g for g in gold if g["severity"] == "high"]
    pred_high = [p for p in pred if p["severity"] == "high"]
    matched_high = 0
    used_high: set[int] = set()
    for g in gold_high:
        for i, p in enumerate(pred_high):
            if i in used_high:
                continue
            if p["category_id"] == g["category_id"]:
                used_high.add(i)
                matched_high += 1
                break

    return {
        "gold": len(gold),
        "pred": len(pred),
        "tp": exact,
        "fp": len(fp),
        "fn": len(fn),
        "precision": exact / len(pred) if pred else 0,
        "recall": exact / len(gold) if gold else 0,
        "severity_ok": severity_ok,
        "high_gold": len(gold_high),
        "high_pred": len(pred_high),
        "high_matched": matched_high,
        "fp_items": [f"{p['severity']} {p['category_id']} {p['title']}" for p in fp],
        "fn_items": [f"{g['severity']} {g['category_id']} {g['title']}" for g in fn],
    }


def main() -> int:
    totals = {"gold": 0, "pred": 0, "tp": 0, "fp": 0, "fn": 0, "severity_ok": 0, "high_gold": 0, "high_pred": 0, "high_matched": 0}
    for name, gold_path, pred_path in CASES:
        gold = json.loads(gold_path.read_text(encoding="utf-8"))["findings"]
        pred = json.loads(pred_path.read_text(encoding="utf-8"))["findings"]
        result = _match(gold, pred)
        for key in totals:
            totals[key] += result[key]
        print(
            f"{name}: gold={result['gold']} pred={result['pred']} "
            f"TP={result['tp']} FP={result['fp']} FN={result['fn']} "
            f"P={result['precision']:.0%} R={result['recall']:.0%} "
            f"high={result['high_matched']}/{result['high_gold']} "
            f"severity={result['severity_ok']}/{result['tp']}"
        )
        for item in result["fp_items"]:
            print("  FP:", item)
        for item in result["fn_items"]:
            print("  FN:", item)

    print(
        f"TOTAL: gold={totals['gold']} pred={totals['pred']} "
        f"TP={totals['tp']} FP={totals['fp']} FN={totals['fn']} "
        f"P={totals['tp']/totals['pred']:.0%} R={totals['tp']/totals['gold']:.0%} "
        f"high={totals['high_matched']}/{totals['high_gold']} "
        f"severity={totals['severity_ok']}/{totals['tp']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
