"""Fetch publicly available, open-license road safety datasets, OSM infrastructure, and traffic videos.

Uses only official public REST APIs (OpenStreetMap Overpass API, Wikimedia Commons MediaWiki API,
GitHub public REST API) and unauthenticated open repositories, logging every license and source URL.
"""

from __future__ import annotations

import json
import re
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd
import requests

from .config import DATA_DIR, VIDEOS_DIR
from .database import DatabaseManager

RAW_DATA_DIR = DATA_DIR / "raw"
CREDITS_MD_PATH = DATA_DIR / "DATA_CREDITS.md"
USER_AGENT = "VRUPulseResearchBot/0.1 (https://github.com/vru-pulse; academic-hackathon-prototype) python-requests/2.x"

OVERPASS_MIRRORS = [
    "https://overpass-api.de/api/interpreter",
    "https://lz4.overpass-api.de/api/interpreter",
]
WIKIMEDIA_API_URL = "https://commons.wikimedia.org/w/api.php"

PUBLIC_GITHUB_CSVS = [
    {
        "name": "tn_road_accidents_2020_2021",
        "url": "https://raw.githubusercontent.com/T-Mohamed-Shafeek/Data-Analysis-on-Tamil-Nadu-Road-Accidents/main/updated_dataset.csv",
        "repo": "https://github.com/T-Mohamed-Shafeek/Data-Analysis-on-Tamil-Nadu-Road-Accidents",
        "license": "Public GitHub Repository (Tamil Nadu Police 2020-2021 Road Accident Data)",
    },
    {
        "name": "indian_roads_accident_sample",
        "url": "https://raw.githubusercontent.com/safwan207/Indian-Car-Accident-Analysis/main/indian_roads_dataset.csv",
        "repo": "https://github.com/safwan207/Indian-Car-Accident-Analysis",
        "license": "Public GitHub Repository (Indian Road Accident Dataset)",
    },
]

OPEN_GITHUB_VIDEOS = [
    {
        "filename": "intel_person_bicycle_car.mp4",
        "url": "https://github.com/intel-iot-devkit/sample-videos/raw/master/person-bicycle-car-detection.mp4",
        "source_url": "https://github.com/intel-iot-devkit/sample-videos",
        "license": "Apache-2.0 / Intel IoT DevKit Sample Videos",
        "author": "Intel IoT DevKit",
        "type": "Pedestrian, Two-Wheeler/Bicycle & Car Test Video (.mp4)",
    },
    {
        "filename": "intel_people_crossing.mp4",
        "url": "https://github.com/intel-iot-devkit/sample-videos/raw/master/people-detection.mp4",
        "source_url": "https://github.com/intel-iot-devkit/sample-videos",
        "license": "Apache-2.0 / Intel IoT DevKit Sample Videos",
        "author": "Intel IoT DevKit",
        "type": "Pedestrian Detection Test Video (.mp4)",
    },
    {
        "filename": "intel_road_vehicles.mp4",
        "url": "https://github.com/intel-iot-devkit/sample-videos/raw/master/car-detection.mp4",
        "source_url": "https://github.com/intel-iot-devkit/sample-videos",
        "license": "Apache-2.0 / Intel IoT DevKit Sample Videos",
        "author": "Intel IoT DevKit",
        "type": "Vehicle Traffic Test Video (.mp4)",
    },
]


@dataclass
class FetchReport:
    """Summary of all downloaded datasets, OSM audits, and open-license videos."""

    osm_corridors_updated: int
    csv_files_saved: list[Path]
    crash_rows_inserted: int
    videos_downloaded: list[dict[str, Any]]
    errors: list[str]


def _http_get(
    url: str,
    params: dict[str, Any] | None = None,
    timeout: int = 30,
    stream: bool = False,
) -> requests.Response:
    headers = {"User-Agent": USER_AGENT}
    resp = requests.get(url, params=params, headers=headers, timeout=timeout, stream=stream)
    resp.raise_for_status()
    return resp


def _query_overpass_with_mirrors(query: str) -> list[dict[str, Any]]:
    last_exc: Exception | None = None
    for endpoint in OVERPASS_MIRRORS:
        try:
            resp = requests.post(
                endpoint,
                data={"data": query},
                headers={"User-Agent": USER_AGENT},
                timeout=12,
            )
            resp.raise_for_status()
            return resp.json().get("elements", [])
        except Exception as exc:
            last_exc = exc
            time.sleep(0.5)
    raise RuntimeError(f"All Overpass mirrors failed: {last_exc}")


def fetch_osm_corridor_infrastructure(
    db: DatabaseManager,
    radius_m: int = 500,
    skip_existing: bool = True,
) -> tuple[int, list[str]]:
    """Query OpenStreetMap Overpass API for real crossings & streetlights around monitored corridors."""
    RAW_DATA_DIR.mkdir(parents=True, exist_ok=True)
    corridors = db.fetch_all("SELECT corridor_id, name, latitude, longitude FROM corridors;")
    existing_ids = {
        r["corridor_id"] for r in db.fetch_all("SELECT corridor_id FROM osm_infrastructure;")
    }
    updated = 0
    errors: list[str] = []
    audit_rows: list[dict[str, Any]] = []

    for corr in corridors:
        if skip_existing and corr["corridor_id"] in existing_ids:
            continue
        lat = float(corr["latitude"])
        lon = float(corr["longitude"])
        query = f"""
        [out:json][timeout:10];
        (
          node(around:{radius_m},{lat},{lon})["highway"~"^(crossing|traffic_signals|street_lamp)$"];
          way(around:{radius_m},{lat},{lon})["highway"]["lit"="yes"];
        );
        out tags;
        """
        try:
            elements = _query_overpass_with_mirrors(query)

            crossing_nodes = 0
            zebra_marked = 0
            signal_nodes = 0
            lamp_nodes = 0
            lit_ways = 0

            for el in elements:
                tags = el.get("tags", {})
                if el.get("type") == "node":
                    hw = tags.get("highway")
                    if hw == "crossing":
                        crossing_nodes += 1
                        if tags.get("crossing") in {"marked", "zebra", "traffic_signals", "uncontrolled"}:
                            zebra_marked += 1
                    elif hw == "traffic_signals":
                        signal_nodes += 1
                    elif hw == "street_lamp":
                        lamp_nodes += 1
                elif el.get("type") == "way" and tags.get("lit") == "yes":
                    lit_ways += 1

            has_lights = 1 if (lamp_nodes > 0 or lit_ways > 0) else 0
            has_zebra = 1 if zebra_marked > 0 else 0

            with db.connect() as conn:
                conn.execute(
                    """
                    INSERT INTO osm_infrastructure (
                        corridor_id, crossing_nodes, zebra_marked_nodes,
                        traffic_signal_nodes, street_lamp_nodes, lit_road_ways,
                        query_radius_m
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(corridor_id) DO UPDATE SET
                        crossing_nodes = excluded.crossing_nodes,
                        zebra_marked_nodes = excluded.zebra_marked_nodes,
                        traffic_signal_nodes = excluded.traffic_signal_nodes,
                        street_lamp_nodes = excluded.street_lamp_nodes,
                        lit_road_ways = excluded.lit_road_ways,
                        fetched_at = CURRENT_TIMESTAMP;
                    """,
                    (
                        corr["corridor_id"],
                        crossing_nodes,
                        zebra_marked,
                        signal_nodes,
                        lamp_nodes,
                        lit_ways,
                        radius_m,
                    ),
                )
                # Only upgrade flags when OSM explicitly confirms lit ways or marked crossings;
                # unmapped OSM streetlamps in India do not imply darkness.
                if has_lights:
                    conn.execute(
                        "UPDATE corridors SET has_streetlights = 1 WHERE corridor_id = ?;",
                        (corr["corridor_id"],),
                    )
                if has_zebra:
                    conn.execute(
                        "UPDATE corridors SET has_zebra_crossing = 1 WHERE corridor_id = ?;",
                        (corr["corridor_id"],),
                    )

            audit_rows.append(
                {
                    "corridor_id": corr["corridor_id"],
                    "name": corr["name"],
                    "crossing_nodes": crossing_nodes,
                    "zebra_marked_nodes": zebra_marked,
                    "traffic_signal_nodes": signal_nodes,
                    "street_lamp_nodes": lamp_nodes,
                    "lit_road_ways": lit_ways,
                }
            )
            updated += 1
            time.sleep(1.5)
        except Exception as exc:
            errors.append(f"OSM Overpass error for {corr['corridor_id']}: {exc}")

    if audit_rows:
        all_osm = db.fetch_all("SELECT * FROM osm_infrastructure ORDER BY corridor_id;")
        pd.DataFrame(all_osm).to_csv(RAW_DATA_DIR / "osm_corridor_audit.csv", index=False)
    return updated, errors


def _discover_github_csv_urls(owner_repo: str) -> list[dict[str, str]]:
    """Inspect a public GitHub repo tree via GitHub REST API for CSV files."""
    for branch in ("main", "master"):
        api_url = f"https://api.github.com/repos/{owner_repo}/git/trees/{branch}?recursive=1"
        try:
            resp = _http_get(api_url, timeout=20)
            tree = resp.json().get("tree", [])
            found = []
            for item in tree:
                rel_path = str(item.get("path", ""))
                if item.get("type") == "blob" and rel_path.lower().endswith(".csv"):
                    raw_url = f"https://raw.githubusercontent.com/{owner_repo}/{branch}/{rel_path}"
                    found.append(
                        {
                            "name": Path(rel_path).stem.lower().replace(" ", "_"),
                            "url": raw_url,
                            "repo": f"https://github.com/{owner_repo}",
                            "license": "Public GitHub Repository",
                        }
                    )
            if found:
                return found
        except Exception:
            continue
    return []


def _extract_rows_from_csv(
    csv_path: Path,
    dataset_name: str,
    source_url: str,
) -> list[tuple[str, str, int | None, str, str, float, str]]:
    """Parse relevant Indian road crash / helmet / visibility metrics from a local CSV."""
    rows: list[tuple[str, str, int | None, str, str, float, str]] = []
    df = pd.read_csv(csv_path)
    cols_lower = {c.lower().strip(): c for c in df.columns}

    if "district" in cols_lower and "death_by_twowheelers_2021" in cols_lower:
        dist_col = cols_lower["district"]
        tw_col = cols_lower["death_by_twowheelers_2021"]
        top_tn = df[[dist_col, tw_col]].dropna().sort_values(by=tw_col, ascending=False).head(12)
        for _, r in top_tn.iterrows():
            rows.append(
                (
                    dataset_name,
                    f"{r[dist_col]}, Tamil Nadu",
                    2021,
                    "Two-Wheeler Fatalities",
                    "death_by_twowheelers_2021",
                    float(r[tw_col]),
                    source_url,
                )
            )
    elif "state" in cols_lower and "visibility" in cols_lower and "casualties" in cols_lower:
        grouped = (
            df.groupby(["state", "visibility"], dropna=True)["casualties"]
            .sum()
            .reset_index()
            .sort_values(by="casualties", ascending=False)
            .head(16)
        )
        for _, r in grouped.iterrows():
            rows.append(
                (
                    dataset_name,
                    str(r["state"]),
                    2023,
                    f"Visibility: {r['visibility']}",
                    "casualties",
                    float(r["casualties"]),
                    source_url,
                )
            )
    elif "non-use_of_safety_device" in dataset_name and "states/uts" in cols_lower and "persons killed" in cols_lower:
        st_col = cols_lower["states/uts"]
        pk_cols = [c for c in df.columns if c.startswith("Persons Killed")]
        sub = df[~df[st_col].astype(str).str.lower().isin({"total", "all india"})].copy()
        sub["_total_killed"] = sub[pk_cols].apply(pd.to_numeric, errors="coerce").fillna(0).sum(axis=1)
        for _, r in sub.sort_values(by="_total_killed", ascending=False).head(12).iterrows():
            rows.append(
                (
                    dataset_name,
                    str(r[st_col]),
                    2017,
                    "Non-Wearing of Helmet",
                    "non_helmet_persons_killed",
                    float(r["_total_killed"]),
                    source_url,
                )
            )
    elif any(k in cols_lower for k in ("state/ut", "states/uts", "state")):
        state_col = cols_lower.get("state/ut") or cols_lower.get("states/uts") or cols_lower.get("state")
        num_cols = df.select_dtypes(include="number").columns.tolist()
        if state_col and num_cols:
            target_num = num_cols[-1]
            grouped = df.groupby(state_col)[target_num].sum(numeric_only=True).head(12)
            for region, val in grouped.items():
                rows.append(
                    (
                        dataset_name,
                        str(region),
                        None,
                        "State-Level Crash Metric",
                        str(target_num),
                        float(val),
                        source_url,
                    )
                )
    return rows


def ingest_local_raw_csvs(db: DatabaseManager) -> int:
    """Parse already-downloaded CSV files inside data/raw/ into SQLite without network calls."""
    RAW_DATA_DIR.mkdir(parents=True, exist_ok=True)
    credits_json = DATA_DIR / "credits.json"
    source_map: dict[str, str] = {}
    if credits_json.exists():
        meta = json.loads(credits_json.read_text(encoding="utf-8"))
        for c in meta.get("csv_datasets", []):
            source_map[c["title"]] = c["source"]

    rows_to_insert: list[tuple[str, str, int | None, str, str, float, str]] = []
    for csv_file in sorted(RAW_DATA_DIR.glob("*.csv")):
        if csv_file.name == "osm_corridor_audit.csv":
            continue
        ds_name = csv_file.stem
        rows_to_insert.extend(
            _extract_rows_from_csv(csv_file, ds_name, source_map.get(ds_name, str(csv_file)))
        )

    if rows_to_insert:
        with db.connect() as conn:
            conn.execute("DELETE FROM real_crash_records;")
            conn.executemany(
                """
                INSERT INTO real_crash_records (
                    dataset_name, region_or_state, year, category,
                    metric_name, metric_value, source_url
                )
                VALUES (?, ?, ?, ?, ?, ?, ?);
                """,
                rows_to_insert,
            )
    return len(rows_to_insert)


def fetch_public_crash_csvs(db: DatabaseManager) -> tuple[list[Path], int, list[str], list[dict[str, str]]]:
    """Download public Indian road-accident CSV datasets and ingest aggregate stats into SQLite."""
    RAW_DATA_DIR.mkdir(parents=True, exist_ok=True)
    candidates = list(PUBLIC_GITHUB_CSVS)
    seen_urls = {c["url"] for c in candidates}
    for extra_repo in [
        "ChinmoyRaj123/Analysis-of-Road-Accidents-in-India",
        "T-Mohamed-Shafeek/Data-Analysis-on-Tamil-Nadu-Road-Accidents",
    ]:
        for item in _discover_github_csv_urls(extra_repo):
            if item["url"] not in seen_urls and not item["name"].endswith("_original"):
                candidates.append(item)
                seen_urls.add(item["url"])

    saved_paths: list[Path] = []
    errors: list[str] = []
    credits: list[dict[str, str]] = []
    rows_to_insert: list[tuple[str, str, int | None, str, str, float, str]] = []

    for entry in candidates:
        out_path = RAW_DATA_DIR / f"{entry['name']}.csv"
        try:
            resp = _http_get(entry["url"], timeout=25)
            out_path.write_bytes(resp.content)
            saved_paths.append(out_path)
            credits.append(
                {
                    "title": entry["name"],
                    "source": entry["url"],
                    "license": entry["license"],
                    "type": "Tabular Road Accident Dataset (CSV)",
                }
            )
            rows_to_insert.extend(_extract_rows_from_csv(out_path, entry["name"], entry["url"]))
        except Exception as exc:
            errors.append(f"CSV fetch failed for {entry['url']}: {exc}")

    if rows_to_insert:
        with db.connect() as conn:
            conn.execute("DELETE FROM real_crash_records;")
            conn.executemany(
                """
                INSERT INTO real_crash_records (
                    dataset_name, region_or_state, year, category,
                    metric_name, metric_value, source_url
                )
                VALUES (?, ?, ?, ?, ?, ?, ?);
                """,
                rows_to_insert,
            )

    return saved_paths, len(rows_to_insert), errors, credits


def _sanitize_filename(name: str) -> str:
    clean = re.sub(r"[^A-Za-z0-9._-]+", "_", name)
    return clean.removeprefix("File_")


def _download_stream(url: str, dest: Path, max_bytes: int = 35 * 1024 * 1024) -> int:
    dest.parent.mkdir(parents=True, exist_ok=True)
    resp = _http_get(url, timeout=60, stream=True)
    content_len = int(resp.headers.get("Content-Length", "0") or "0")
    if content_len > max_bytes:
        raise ValueError(f"File exceeds {max_bytes // (1024 * 1024)} MB cap ({content_len} bytes)")

    downloaded = 0
    with dest.open("wb") as fh:
        for chunk in resp.iter_content(chunk_size=65536):
            if not chunk:
                continue
            downloaded += len(chunk)
            if downloaded > max_bytes:
                fh.close()
                dest.unlink(missing_ok=True)
                raise ValueError("Stream exceeded safety size cap.")
            fh.write(chunk)
    return downloaded


def fetch_open_traffic_videos(max_videos: int = 4) -> tuple[list[dict[str, Any]], list[str]]:
    """Download open-license traffic/pedestrian/two-wheeler test videos from GitHub & Wikimedia."""
    VIDEOS_DIR.mkdir(parents=True, exist_ok=True)
    downloaded: list[dict[str, Any]] = []
    errors: list[str] = []

    # 1. Reliable Apache-2.0 / Open GitHub road & pedestrian computer-vision clips
    for item in OPEN_GITHUB_VIDEOS:
        if len(downloaded) >= max_videos:
            break
        dest = VIDEOS_DIR / item["filename"]
        try:
            if not dest.exists():
                _download_stream(item["url"], dest, max_bytes=40 * 1024 * 1024)
            downloaded.append(
                {
                    "filename": dest.name,
                    "path": str(dest),
                    "source_url": item["source_url"],
                    "direct_url": item["url"],
                    "license": item["license"],
                    "author": item["author"],
                    "size_mb": round(dest.stat().st_size / (1024 * 1024), 2),
                    "type": item["type"],
                }
            )
        except Exception as exc:
            errors.append(f"GitHub video download failed ({item['filename']}): {exc}")

    # 2. Optional Wikimedia Commons Indian Street clip (polite single request)
    if len(downloaded) < max_videos:
        try:
            time.sleep(1.5)
            resp = _http_get(
                WIKIMEDIA_API_URL,
                params={
                    "action": "query",
                    "format": "json",
                    "titles": "File:Street in Mumbai (video) 01.webm",
                    "prop": "imageinfo",
                    "iiprop": "url|size|mime|extmetadata",
                },
                timeout=25,
            )
            pages = resp.json().get("query", {}).get("pages", {})
            for page in pages.values():
                info_list = page.get("imageinfo", [])
                if not info_list:
                    continue
                info = info_list[0]
                media_url = str(info.get("url", ""))
                size = int(info.get("size", 0) or 0)
                if not media_url or size <= 0 or size > 30 * 1024 * 1024:
                    continue
                meta = info.get("extmetadata", {})
                lic = str(meta.get("LicenseShortName", {}).get("value", "CC-BY-SA"))
                artist = re.sub(r"<[^>]+>", "", str(meta.get("Artist", {}).get("value", "Wikimedia Contributor"))).strip()
                dest = VIDEOS_DIR / _sanitize_filename("Street_in_Mumbai_01.webm")
                if not dest.exists():
                    time.sleep(2.0)
                    _download_stream(media_url, dest)
                downloaded.append(
                    {
                        "filename": dest.name,
                        "path": str(dest),
                        "source_url": str(info.get("descriptionurl", media_url)),
                        "direct_url": media_url,
                        "license": lic,
                        "author": artist or "Wikimedia Commons Contributor",
                        "size_mb": round(dest.stat().st_size / (1024 * 1024), 2),
                        "type": "Indian Urban Street Traffic Video (Wikimedia Commons)",
                    }
                )
        except Exception as exc:
            errors.append(f"Wikimedia optional clip skipped (rate-limited or unavailable): {exc}")

    return downloaded, errors


def write_credits_manifest(
    csv_credits: list[dict[str, str]],
    video_credits: list[dict[str, Any]],
    osm_count: int,
) -> Path:
    """Write Rule-01 attribution file documenting all open datasets, APIs, and licenses."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    credits_json = {
        "osm_corridors_audited": osm_count,
        "csv_datasets": csv_credits,
        "videos": video_credits,
    }
    (DATA_DIR / "credits.json").write_text(json.dumps(credits_json, indent=2), encoding="utf-8")

    lines = [
        "# Open Data & Media Attribution Manifest (CoERS Rule 01)",
        "",
        "All external assets below were gathered from publicly accessible open APIs and public repositories without bypassing credentials or paywalls.",
        "",
        "## 1. OpenStreetMap Infrastructure (Overpass API)",
        f"- **Corridors Audited:** {osm_count} Indian corridor coordinates (`600m` radius).",
        "- **Tags Queried:** `highway=crossing`, `highway=traffic_signals`, `highway=street_lamp`, `lit=yes`.",
        "- **Attribution:** © OpenStreetMap contributors (ODbL) via Overpass API.",
        "",
        "## 2. Public Road Accident Tabular Datasets (CSV)",
    ]
    if csv_credits:
        for c in csv_credits:
            lines.append(f"- **{c['title']}** — {c['license']} ([Source]({c['source']}))")
    else:
        lines.append("- None downloaded yet.")

    lines.extend(["", "## 3. Open-License Traffic Videos (`data/videos/`)"])
    if video_credits:
        for v in video_credits:
            lines.append(
                f"- **`{v['filename']}`** ({v['size_mb']} MB) — Author: {v['author']} | License: {v['license']} ([Source]({v['source_url']}))"
            )
    else:
        lines.append("- None downloaded yet.")

    lines.extend(
        [
            "",
            "## 4. Optional Gated Indian Datasets (Manual Download Only)",
            "These well-known research datasets require portal registration/login and were **not** auto-scraped:",
            "- **Indian Driving Dataset (IDD)** — IIIT Hyderabad: `https://idd.insaan.iiit.ac.in/`",
            "- **OGD Platform India (MoRTH Road Accidents)** — Government of India: `https://data.gov.in/`",
            "- **Kaggle Indian Helmet Detection Datasets** — `https://www.kaggle.com/`",
        ]
    )

    CREDITS_MD_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return CREDITS_MD_PATH


def fetch_all_open_datasets(db: DatabaseManager) -> FetchReport:
    """Run all open-data fetchers (OSM, public crash CSVs, open videos) and log credits."""
    osm_count, osm_errors = fetch_osm_corridor_infrastructure(db)
    csv_paths, crash_rows, csv_errors, csv_credits = fetch_public_crash_csvs(db)
    videos, video_errors = fetch_open_traffic_videos()
    write_credits_manifest(csv_credits, videos, osm_count)
    db.refresh_all_interventions()

    return FetchReport(
        osm_corridors_updated=osm_count,
        csv_files_saved=csv_paths,
        crash_rows_inserted=crash_rows,
        videos_downloaded=videos,
        errors=osm_errors + csv_errors + video_errors,
    )
