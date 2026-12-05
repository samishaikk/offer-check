import json
from pathlib import Path

from detection.context import CompanyInfo
from detection.engine import analyze

ROOT = Path(__file__).resolve().parent.parent
GOLDEN = ROOT / "tests" / "data" / "golden_messages.json"
FIXTURE = ROOT / "apps" / "checks" / "fixtures" / "known_companies.json"


def load_companies() -> tuple[CompanyInfo, ...]:
    rows = json.loads(FIXTURE.read_text(encoding="utf-8"))
    return tuple(
        CompanyInfo(
            name=row["fields"]["name"],
            aliases=tuple(row["fields"]["aliases"]),
            domains=tuple(row["fields"]["official_domains"]),
        )
        for row in rows
    )


def load_golden() -> list[dict]:
    return json.loads(GOLDEN.read_text(encoding="utf-8"))


def main() -> None:
    companies = load_companies()
    messages = load_golden()

    scams_total = scams_caught = genuine_total = genuine_flagged = 0
    misses = []

    print(f"{'id':<14}{'label':<9}{'score':>5}  {'verdict':<11}signals")
    print("-" * 80)

    for msg in messages:
        result = analyze(msg["text"], companies)
        flagged = result.verdict != "low"
        codes = ", ".join(s.code for s in result.signals) or "-"
        print(f"{msg['id']:<14}{msg['label']:<9}{result.score:>5}  {result.verdict:<11}{codes}")

        if msg["label"] == "scam":
            scams_total += 1
            scams_caught += flagged
            if not flagged:
                misses.append(msg["id"])
        else:
            genuine_total += 1
            genuine_flagged += flagged
            if flagged:
                misses.append(msg["id"])

    print("-" * 80)
    print(f"scams caught:    {scams_caught}/{scams_total}")
    print(f"genuine flagged: {genuine_flagged}/{genuine_total}")
    print(f"wrong:           {', '.join(misses) or 'none'}")


if __name__ == "__main__":
    main()