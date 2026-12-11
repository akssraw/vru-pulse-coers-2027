"""Initialize or reset the VRU-Pulse SQLite database with sample corridors."""

from __future__ import annotations

import argparse

from vru_pulse.config import DB_PATH
from vru_pulse.database import DatabaseManager
from vru_pulse.seed_data import seed_initial_database


def main() -> None:
    parser = argparse.ArgumentParser(description="Initialize VRU-Pulse SQLite database.")
    parser.add_argument("--db-path", default=str(DB_PATH), help="Path to SQLite DB file.")
    parser.add_argument("--no-reset", action="store_true", help="Keep existing DB tables/rows if present.")
    args = parser.parse_args()

    db = DatabaseManager(args.db_path)
    seed_initial_database(db, reset=not args.no_reset)
    summary = db.get_corridor_summary_df()
    print(f"Database initialized at: {db.db_path}")
    print(summary[["corridor_id", "name", "total_events", "low_light_events", "vru_risk_index"]].to_string(index=False))


if __name__ == "__main__":
    main()
