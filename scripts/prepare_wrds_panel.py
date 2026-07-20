"""Fetch a bounded mutual-fund panel into ignored local storage."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from wrds_mutual_funds import MutualFundRequest, build_cross_section, fetch_monthly_rows


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--start", default="2018-01-01")
    parser.add_argument("--end", default="2024-12-31")
    parser.add_argument("--as-of", default="2024-12-31")
    parser.add_argument("--profile", choices=["quarterly", "annual", "legacy"], default="quarterly")
    parser.add_argument("--objective", default="SCGE")
    parser.add_argument("--output", type=Path, default=Path("data/private/wrds_small_cap_growth.csv"))
    args = parser.parse_args()
    request = MutualFundRequest.create(args.start, args.end, args.profile, args.objective)
    rows = fetch_monthly_rows(request)
    panel = build_cross_section(rows, args.as_of)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    panel.to_csv(args.output, index=False)
    print(json.dumps({
        "output": str(args.output),
        "funds": int(len(panel)),
        "as_of": args.as_of,
        "profile": args.profile,
        "restricted_rows_committed": False,
    }, indent=2))


if __name__ == "__main__":
    main()
