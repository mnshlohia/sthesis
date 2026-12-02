"""Guard against hallucinated figures: flag decimals/large numbers in a brief that don't appear in context.

  python scripts/check_numbers.py briefs/2026-12-02.md [data/context_2026-12-02.json]
Heuristic (rounding tolerance 1%); review flagged items manually.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from common import ROOT, TODAY


def numbers_in(obj, acc):
    if isinstance(obj, dict):
        for v in obj.values(): numbers_in(v, acc)
    elif isinstance(obj, list):
        for v in obj: numbers_in(v, acc)
    elif isinstance(obj, (int, float)) and not isinstance(obj, bool):
        acc.append(float(obj))
    elif isinstance(obj, str):
        acc.extend(float(x.replace(",", "")) for x in re.findall(r"-?\d[\d,]*\.?\d*", obj) if x.replace(",", "").replace("-", ""))
    return acc


def main(brief: str, ctx: str | None = None) -> int:
    ctx = ctx or str(ROOT / "data" / f"context_{TODAY.isoformat()}.json")
    known = numbers_in(json.loads(Path(ctx).read_text()), [])
    known += [k * 100 for k in known if abs(k) < 5]  # fractions shown as %
    text = Path(brief).read_text()
    text = re.sub(r"\d{4}-\d{2}-\d{2}", "", text)  # dates
    bad = []
    # Optional explicit sign (ASCII or Unicode minus, plus) and currency symbol before the number.
    for m in re.finditer(r"([+\-−])?\s?[₹$]?(\d[\d,]*\.\d+|\d{1,3}(?:,\d{2,3})+|\d{4,})", text):
        sign, num = m.group(1), m.group(2)
        v = float(num.replace(",", ""))
        if 1900 <= v <= 2100 or v < 1:
            continue
        if sign in ("-", "−"):
            v = -v
        tol = lambda k: max(abs(k) * 0.01, 0.05)
        if sign:  # explicit sign → must match signed (catches "−₹16,087" when context says +16087)
            ok = any(abs(v - k) <= tol(k) for k in known)
        else:
            ok = any(abs(abs(v) - abs(k)) <= tol(k) for k in known)
        if not ok:
            # allow sums of two context numbers (e.g. derived totals) only if exact-ish
            bad.append(m.group().strip())
    if bad:
        print("NOT FOUND in context (verify or remove):", sorted(set(bad)))
        return 1
    print("ok: all numbers traceable")
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
