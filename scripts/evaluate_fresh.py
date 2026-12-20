## UNSEEN TEST SET

import json
from pathlib import Path

from detection.engine import analyze
from scripts.evaluate_golden import load_companies

ROOT = Path(__file__).resolve().parent.parent
FRESH = ROOT / "tests" / "data" / "fresh_test_set.json"


def main() -> None:
    companies = load_companies()
    messages = json.loads(FRESH.read_text(encoding="utf-8"))

    scams_total = scams_caught = genuine_total = genuine_flagged = 0
    wrong = []

    print(f"{'id':<20}{'label':<9}{'score':>5}  {'verdict':<11}signals")
    print("-" * 90)

    for msg in messages:
        result = analyze(msg["text"], companies)
        flagged = result.verdict != "low"
        codes = ", ".join(s.code for s in result.signals) or "-"
        print(f"{msg['id']:<20}{msg['label']:<9}{result.score:>5}  {result.verdict:<11}{codes}")

        if msg["label"] == "scam":
            scams_total += 1
            scams_caught += flagged
            if not flagged:
                wrong.append(msg["id"])
        else:
            genuine_total += 1
            genuine_flagged += flagged
            if flagged:
                wrong.append(msg["id"])

    print("-" * 90)
    print(f"scams caught:    {scams_caught}/{scams_total}")
    print(f"genuine flagged: {genuine_flagged}/{genuine_total}")
    print(f"wrong:           {', '.join(wrong) or 'none'}")


if __name__ == "__main__":
    main()