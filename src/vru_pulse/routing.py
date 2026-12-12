"""Vision-backed VRU Safe-Route & Evening Blind-Spot Shield (Direction A).

Contrasts fastest vehicle routing (what standard maps mark 'Green / Fast')
against real video-verified two-wheeler close-pass, glare, and unlit
crossing hazards logged in SQLite.
"""

from __future__ import annotations

import json
import math
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import pandas as pd
import requests

from vru_pulse.config import DATA_DIR

ROUTES_CACHE_PATH = DATA_DIR / "routes_cache.json"
ROUTING_CALIBRATION_PATH = DATA_DIR / "routing_calibration.json"
OSRM_BASE = "https://router.project-osrm.org/route/v1"


def load_routing_calibration(
    cal_path: Path = ROUTING_CALIBRATION_PATH,
) -> dict[str, Any]:
    """Load empirically derived Safe-Route multipliers (with safe defaults)."""
    defaults: dict[str, Any] = {
        "dark_visibility_multiplier": 1.361,
        "pedestrian_no_zebra_multiplier": 1.25,
        "evening_surge_multiplier": 1.237,
        "source": "Default heuristic fallback",
    }
    if cal_path.exists():
        try:
            loaded = json.loads(cal_path.read_text(encoding="utf-8"))
            defaults.update(loaded)
        except Exception:
            pass
    return defaults


@dataclass(frozen=True)
class TripPreset:
    preset_id: str
    label: str
    city: str
    origin: tuple[float, float]
    destination: tuple[float, float]
    bypass_via: tuple[float, float] | None = None
    hazard_radius_m: float = 800.0
    notes: str = ""


CORRIDOR_TRIP_PRESETS: dict[str, TripPreset] = {
    "bhubaneswar_nh16": TripPreset(
        preset_id="bhubaneswar_nh16",
        label="Bhubaneswar · Vani Vihar → Hanspal (NH-16 Rasulgarh)",
        city="Bhubaneswar, Odisha",
        origin=(20.2895, 85.8445),
        destination=(20.3030, 85.8810),
        bypass_via=(20.3025, 85.8535),
        hazard_radius_m=800.0,
        notes="Bypass via Mancheswar inner corridor avoids NH-16 Rasulgarh night pinch-point.",
    ),
    "bengaluru_silkboard": TripPreset(
        preset_id="bengaluru_silkboard",
        label="Bengaluru · HSR → BTM Layout (Silk Board ORR)",
        city="Bengaluru, Karnataka",
        origin=(12.9270, 77.6150),
        destination=(12.9080, 77.6370),
        bypass_via=None,
        hazard_radius_m=750.0,
        notes="Compares direct Silk Board junction flyover pass vs. peripheral street route.",
    ),
    "chennai_taramani": TripPreset(
        preset_id="chennai_taramani",
        label="Chennai · Adyar → Velachery (IITM Gate / Taramani)",
        city="Chennai, Tamil Nadu",
        origin=(13.0065, 80.2520),
        destination=(12.9760, 80.2210),
        bypass_via=None,
        hazard_radius_m=900.0,
        notes="Compares Taramani Link corridor vs. alternate Sardar Patel / Velachery corridor.",
    ),
    "odisha_pipili": TripPreset(
        preset_id="odisha_pipili",
        label="Odisha Rural · Uttara → Pipili Crossing (Single Highway)",
        city="Puri District, Odisha",
        origin=(20.1290, 85.8350),
        destination=(20.0950, 85.8290),
        bypass_via=None,
        hazard_radius_m=800.0,
        notes="Single-highway corridor demonstrating 300m Hands-Free Blind-Spot Caution Mode.",
    ),
}


@dataclass
class HazardHit:
    corridor_id: str
    name: str
    min_distance_m: float
    vru_risk_index: float
    near_miss_count: int
    low_light_events: int
    no_helmet_count: int
    has_streetlights: int
    has_zebra_crossing: int
    cv_events: int
    warning_text: str


@dataclass
class RouteEvaluation:
    route_index: int
    label: str
    distance_km: float
    eta_min: float
    coordinates_latlon: list[tuple[float, float]]
    vru_safety_score: float
    risk_band: str
    is_fastest: bool
    is_recommended_safe: bool
    looks_fast_but_deadly: bool
    data_source: str
    hazard_hits: list[HazardHit] = field(default_factory=list)
    copilot_alerts: list[str] = field(default_factory=list)


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance between two WGS84 points in meters."""
    r = 6_371_000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2.0) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2.0) ** 2
    return 2.0 * r * math.atan2(math.sqrt(a), math.sqrt(max(0.0, 1.0 - a)))


def min_distance_to_route_m(coords_latlon: list[tuple[float, float]], target_lat: float, target_lon: float) -> float:
    """Return shortest point-to-polyline distance (meters), subdividing sparse segments."""
    if not coords_latlon:
        return 1e9
    best = 1e9
    for i, (lat_a, lon_a) in enumerate(coords_latlon):
        best = min(best, haversine_m(lat_a, lon_a, target_lat, target_lon))
        if i + 1 < len(coords_latlon):
            lat_b, lon_b = coords_latlon[i + 1]
            # Check midpoint for sparse OpenStreetMap straight segments
            best = min(best, haversine_m((lat_a + lat_b) * 0.5, (lon_a + lon_b) * 0.5, target_lat, target_lon))
    return round(best, 1)


def _load_routes_cache(cache_path: Path = ROUTES_CACHE_PATH) -> dict[str, Any]:
    if not cache_path.exists():
        return {}
    try:
        return json.loads(cache_path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _save_routes_cache(data: dict[str, Any], cache_path: Path = ROUTES_CACHE_PATH) -> None:
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    cache_path.write_text(json.dumps(data, indent=2), encoding="utf-8")


def _query_osrm_once(
    waypoints_latlon: list[tuple[float, float]],
    profile: str = "driving",
    alternatives: bool = True,
    timeout: int = 10,
) -> list[dict[str, Any]]:
    coord_str = ";".join(f"{lon:.6f},{lat:.6f}" for lat, lon in waypoints_latlon)
    alt_str = "true" if alternatives else "false"
    url = f"{OSRM_BASE}/{profile}/{coord_str}?alternatives={alt_str}&overview=full&geometries=geojson"
    resp = requests.get(url, timeout=timeout)
    resp.raise_for_status()
    payload = resp.json()
    routes_out: list[dict[str, Any]] = []
    for rt in payload.get("routes", []):
        coords_latlon = [(float(lat), float(lon)) for lon, lat in rt["geometry"]["coordinates"]]
        routes_out.append(
            {
                "distance_km": round(float(rt["distance"]) / 1000.0, 2),
                "eta_min": round(float(rt["duration"]) / 60.0, 1),
                "coordinates_latlon": coords_latlon,
            }
        )
    return routes_out


def fetch_candidate_routes(
    origin: tuple[float, float],
    destination: tuple[float, float],
    bypass_via: tuple[float, float] | None = None,
    user_type: str = "Two-Wheeler Rider",
    cache_key: str | None = None,
    cache_path: Path = ROUTES_CACHE_PATH,
    allow_network: bool = True,
) -> tuple[list[dict[str, Any]], str]:
    """Fetch real OpenStreetMap candidate routes via OSRM, caching cleanly for offline reliability."""
    profile = "foot" if user_type == "Pedestrian" else "driving"
    # Note: public OSRM demo server sometimes redirects foot to driving/car profile reliably; fall back to driving if empty
    eff_key = f"{cache_key}_{profile}" if cache_key else None
    cache = _load_routes_cache(cache_path)

    if allow_network:
        try:
            routes = _query_osrm_once([origin, destination], profile=profile, alternatives=True)
            if not routes and profile != "driving":
                routes = _query_osrm_once([origin, destination], profile="driving", alternatives=True)
            if bypass_via is not None:
                bypass_routes = _query_osrm_once([origin, bypass_via, destination], profile=profile, alternatives=False)
                if not bypass_routes and profile != "driving":
                    bypass_routes = _query_osrm_once([origin, bypass_via, destination], profile="driving", alternatives=False)
                if bypass_routes:
                    routes.append(bypass_routes[0])
            if routes:
                if eff_key:
                    cache[eff_key] = routes
                    _save_routes_cache(cache, cache_path)
                return routes, "OSRM Live (OpenStreetMap)"
        except Exception:
            pass

    if eff_key and eff_key in cache:
        return cache[eff_key], "Cached Real OSM Geometry"
    if cache_key and f"{cache_key}_driving" in cache:
        return cache[f"{cache_key}_driving"], "Cached Real OSM Geometry"

    # Minimal deterministic geometric fallback if both network and cache are unavailable
    dist_km = round(haversine_m(origin[0], origin[1], destination[0], destination[1]) / 1000.0, 2)
    speed_kmh = 5.0 if user_type == "Pedestrian" else 32.0
    eta = round(max(1.5, (dist_km / speed_kmh) * 60.0), 1)
    fallback = [
        {
            "distance_km": dist_km,
            "eta_min": eta,
            "coordinates_latlon": [origin, destination],
        }
    ]
    return fallback, "Offline Direct Fallback"


def score_route_against_corridors(
    route_coords: list[tuple[float, float]],
    corridors_df: pd.DataFrame,
    time_window: str = "Evening / Night (6 PM – 11 PM)",
    user_type: str = "Two-Wheeler Rider",
    hazard_radius_m: float = 800.0,
    cv_counts_by_corridor: dict[str, int] | None = None,
) -> tuple[float, list[HazardHit], list[str]]:
    """Compute VRU Safety Score (0-100) along a road polyline using video + infrastructure telemetry."""
    is_dark = "Night" in time_window or "Evening" in time_window
    is_ped = user_type == "Pedestrian"
    cv_map = cv_counts_by_corridor or {}
    cal = load_routing_calibration()
    dark_weight = float(cal.get("dark_visibility_multiplier", 1.361))
    ped_weight = float(cal.get("pedestrian_no_zebra_multiplier", 1.25))

    hits: list[HazardHit] = []
    penalty = 0.0

    for _, row in corridors_df.iterrows():
        cid = str(row["corridor_id"])
        dist_m = min_distance_to_route_m(route_coords, float(row["latitude"]), float(row["longitude"]))
        if dist_m > hazard_radius_m:
            continue

        risk_idx = float(row.get("vru_risk_index", 0.0))
        has_lights = int(row.get("has_streetlights", 1))
        has_zebra = int(row.get("has_zebra_crossing", 1))
        low_light = int(row.get("low_light_events", 0))
        near_misses = int(row.get("near_miss_count", 0))
        no_helmet = int(row.get("no_helmet_count", 0))
        cv_cnt = int(cv_map.get(cid, 0))

        # Proximity falloff: direct passage (<250m) hits 1.0x penalty; edge of corridor hits ~0.55x
        prox_factor = 1.0 if dist_m <= 250.0 else max(0.45, 1.0 - (dist_m - 250.0) / (hazard_radius_m * 1.4))
        dark_mult = dark_weight if (is_dark and (has_lights == 0 or low_light >= 5)) else 1.0
        ped_mult = ped_weight if (is_ped and has_zebra == 0) else 1.0

        corr_penalty = (risk_idx * 0.58) * prox_factor * dark_mult * ped_mult
        penalty += corr_penalty

        reasons: list[str] = []
        if has_lights == 0 or low_light >= 5:
            reasons.append("blinding glare / unlit road" if is_dark else "poor streetlighting")
        if near_misses >= 5:
            reasons.append(f"{near_misses} near-misses")
        if has_zebra == 0:
            reasons.append("no zebra crossing")
        if cv_cnt > 0:
            reasons.append(f"{cv_cnt} CV video events")
        reason_str = ", ".join(reasons) if reasons else f"risk index {risk_idx:.0f}/100"
        hits.append(
            HazardHit(
                corridor_id=cid,
                name=str(row["name"]),
                min_distance_m=dist_m,
                vru_risk_index=risk_idx,
                near_miss_count=near_misses,
                low_light_events=low_light,
                no_helmet_count=no_helmet,
                has_streetlights=has_lights,
                has_zebra_crossing=has_zebra,
                cv_events=cv_cnt,
                warning_text=f"Passes {int(dist_m)}m from {row['name']} ({reason_str}).",
            )
        )

    safety_score = round(max(5.0, min(98.0, 96.0 - penalty)), 1)
    alerts: list[str] = []
    for hit in sorted(hits, key=lambda h: h.min_distance_m):
        action = (
            "Cross only under lit span & wait for full traffic gap"
            if is_ped
            else "Slow below 25 km/h 300m ahead, keep left & watch blind-spot cut-ins"
        )
        alerts.append(
            f"300m before {hit.name}: {hit.near_miss_count} close-passes/conflicts logged "
            f"({hit.no_helmet_count} unhelmeted). {action}."
        )
    if not alerts:
        alerts.append("Clear corridor: zero high-risk video near-miss zones intersected along this path.")

    return safety_score, hits, alerts


def _risk_band(safety_score: float) -> str:
    if safety_score >= 72.0:
        return "Safe Corridor"
    if safety_score >= 48.0:
        return "Moderate Caution"
    return "High Dusk/Night Risk"


def evaluate_trip_safety(
    origin: tuple[float, float],
    destination: tuple[float, float],
    corridors_df: pd.DataFrame,
    time_window: str = "Evening / Night (6 PM – 11 PM)",
    user_type: str = "Two-Wheeler Rider",
    bypass_via: tuple[float, float] | None = None,
    hazard_radius_m: float = 800.0,
    cache_key: str | None = None,
    cache_path: Path = ROUTES_CACHE_PATH,
    cv_counts_by_corridor: dict[str, int] | None = None,
    allow_network: bool = True,
) -> list[RouteEvaluation]:
    """Fetch candidate roads and rank them by VRU survival safety vs standard fastest ETA."""
    raw_routes, data_source = fetch_candidate_routes(
        origin=origin,
        destination=destination,
        bypass_via=bypass_via,
        user_type=user_type,
        cache_key=cache_key,
        cache_path=cache_path,
        allow_network=allow_network,
    )

    is_dark = "Night" in time_window or "Evening" in time_window
    evals: list[RouteEvaluation] = []
    for idx, rt in enumerate(raw_routes):
        safety, hits, alerts = score_route_against_corridors(
            route_coords=rt["coordinates_latlon"],
            corridors_df=corridors_df,
            time_window=time_window,
            user_type=user_type,
            hazard_radius_m=hazard_radius_m,
            cv_counts_by_corridor=cv_counts_by_corridor,
        )
        evals.append(
            RouteEvaluation(
                route_index=idx,
                label=f"Route {idx + 1}",
                distance_km=float(rt["distance_km"]),
                eta_min=float(rt["eta_min"]),
                coordinates_latlon=rt["coordinates_latlon"],
                vru_safety_score=safety,
                risk_band=_risk_band(safety),
                is_fastest=False,
                is_recommended_safe=False,
                looks_fast_but_deadly=False,
                data_source=data_source,
                hazard_hits=hits,
                copilot_alerts=alerts,
            )
        )

    if not evals:
        return evals

    fastest = min(evals, key=lambda r: (r.eta_min, r.distance_km))
    safest = max(evals, key=lambda r: (r.vru_safety_score, -r.eta_min))
    fastest.is_fastest = True
    safest.is_recommended_safe = True

    for r in evals:
        if r.is_fastest and is_dark and r.vru_safety_score < 65.0:
            r.looks_fast_but_deadly = True
        if r.is_recommended_safe and r.is_fastest:
            r.label = (
                "Single Highway · Caution Mode"
                if r.vru_safety_score < 65.0
                else "Fastest & VRU-Safe Route"
            )
        elif r.is_recommended_safe:
            r.label = "VRU-Pulse Safe Route"
        elif r.is_fastest:
            r.label = "Standard Maps Fastest Route"

    return evals


def refresh_routes_cache() -> dict[str, Any]:
    """Pre-fetch real OpenStreetMap routes for all showcase presets into data/routes_cache.json."""
    cache = _load_routes_cache()
    for pid, preset in CORRIDOR_TRIP_PRESETS.items():
        for user_type in ("Two-Wheeler Rider", "Pedestrian"):
            routes, src = fetch_candidate_routes(
                origin=preset.origin,
                destination=preset.destination,
                bypass_via=preset.bypass_via,
                user_type=user_type,
                cache_key=pid,
                allow_network=True,
            )
            print(f"Cached [{pid} | {user_type}] ({src}): {len(routes)} routes")
    return cache
