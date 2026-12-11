"""CLI script to gather open-license traffic videos, OSM crossings, and Indian crash CSVs."""

from __future__ import annotations

import argparse

from vru_pulse.config import DB_PATH
from vru_pulse.data_fetcher import fetch_all_open_datasets, fetch_osm_corridor_infrastructure
from vru_pulse.database import DatabaseManager


def main() -> None:
    parser = argparse.ArgumentParser(description="Fetch open datasets for VRU-Pulse.")
    parser.add_argument("--osm-only", action="store_true", help="Retry OpenStreetMap Overpass audit only.")
    args = parser.parse_args()

    db = DatabaseManager(DB_PATH)
    db.init_db(reset=False)

    if args.osm_only:
        updated, errs = fetch_osm_corridor_infrastructure(db, skip_existing=True)
        total_osm = len(db.fetch_all("SELECT corridor_id FROM osm_infrastructure;"))
        print(f"OSM corridors newly fetched: {updated} (total audited: {total_osm}/6)")
        for err in errs:
            print(f"  * {err}")
        return

    report = fetch_all_open_datasets(db)
    print(f"OSM corridors updated   : {report.osm_corridors_updated}")
    print(f"CSV datasets saved      : {len(report.csv_files_saved)} -> {[p.name for p in report.csv_files_saved]}")
    print(f"Real crash rows in SQL  : {report.crash_rows_inserted}")
    print(f"Open videos downloaded  : {len(report.videos_downloaded)}")
    for v in report.videos_downloaded:
        print(f"  - {v['filename']} ({v['size_mb']} MB) | {v['license']}")
    if report.errors:
        print("Non-fatal fetch notes:")
        for err in report.errors:
            print(f"  * {err}")


if __name__ == "__main__":
    main()
