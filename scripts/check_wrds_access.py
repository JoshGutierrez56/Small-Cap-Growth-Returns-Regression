"""Metadata-only entitlement and schema probe for CRSP mutual funds."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from wrds_mutual_funds import PROFILES, REQUIRED_TABLES, connect_wrds


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    result = {
        "connection_attempted": False,
        "candidate_libraries": PROFILES,
        "required_tables": list(REQUIRED_TABLES),
        "note": "CRSP stock access alone is insufficient; a mutual-fund library is required",
    }
    if args.live:
        db = connect_wrds()
        try:
            libraries = set(db.list_libraries())
            availability = {}
            for profile, library in PROFILES.items():
                tables = set(db.list_tables(library=library)) if library in libraries else set()
                availability[profile] = {
                    "library": library,
                    "library_available": library in libraries,
                    "tables": {table: table in tables for table in REQUIRED_TABLES},
                }
            result.update({"connection_attempted": True, "connection_succeeded": True, "availability": availability})
        finally:
            db.close()
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
