"""Seed realistic Indian corridor archetypes and clearly labeled illustrative demo baselines."""

from __future__ import annotations

from .database import DatabaseManager
from .simulator import run_synthetic_scenario

SAMPLE_CORRIDORS = [
    {
        "corridor_id": "CORR_OD_NH16",
        "name": "NH-16 Rasulgarh - Palasuni Crossing",
        "city_or_district": "Bhubaneswar, Odisha",
        "road_type": "Highway Crossing",
        "latitude": 20.2917,
        "longitude": 85.8622,
        "speed_limit_kmh": 50,
        "has_streetlights": 0,
        "has_zebra_crossing": 0,
    },
    {
        "corridor_id": "CORR_TN_TARAMANI",
        "name": "Taramani Link Rd - IITM Gate Corridor",
        "city_or_district": "Chennai, Tamil Nadu",
        "road_type": "Campus/Market",
        "latitude": 12.9896,
        "longitude": 80.2337,
        "speed_limit_kmh": 40,
        "has_streetlights": 1,
        "has_zebra_crossing": 1,
    },
    {
        "corridor_id": "CORR_OD_PURI_MKT",
        "name": "Pipili Rural Market Junction (NH-316)",
        "city_or_district": "Puri District, Odisha",
        "road_type": "Peri-Urban",
        "latitude": 20.1128,
        "longitude": 85.8318,
        "speed_limit_kmh": 40,
        "has_streetlights": 0,
        "has_zebra_crossing": 0,
    },
    {
        "corridor_id": "CORR_KA_SILKBOARD",
        "name": "Outer Ring Rd - Silk Board Approach",
        "city_or_district": "Bengaluru, Karnataka",
        "road_type": "Urban Arterial",
        "latitude": 12.9177,
        "longitude": 77.6238,
        "speed_limit_kmh": 50,
        "has_streetlights": 1,
        "has_zebra_crossing": 0,
    },
    {
        "corridor_id": "CORR_MH_UNIVCHOWK",
        "name": "Ganeshkhind Rd - University Chowk",
        "city_or_district": "Pune, Maharashtra",
        "road_type": "Campus/Market",
        "latitude": 18.5389,
        "longitude": 73.8290,
        "speed_limit_kmh": 40,
        "has_streetlights": 1,
        "has_zebra_crossing": 1,
    },
    {
        "corridor_id": "CORR_UP_SITAPUR",
        "name": "Sitapur Rd Peri-Urban Crossing",
        "city_or_district": "Lucknow, Uttar Pradesh",
        "road_type": "Peri-Urban",
        "latitude": 26.9124,
        "longitude": 80.9372,
        "speed_limit_kmh": 50,
        "has_streetlights": 0,
        "has_zebra_crossing": 0,
    },
]

# Illustrative baseline values structured proportionally to MoRTH 2024 Theme-02 figures
# (46.2% two-wheeler, 20.6% pedestrian, 66.1% ages 18-45) for demonstration only.
ILLUSTRATIVE_CRASH_BASELINES = [
    {
        "corridor_id": "CORR_OD_NH16",
        "year": 2024,
        "two_wheeler_fatalities": 6,
        "pedestrian_fatalities": 4,
        "age_18_45_fatalities": 7,
        "data_source": "Illustrative Demo Baseline (aligned to MoRTH/CoERS 2024 proportions)",
        "is_synthetic_baseline": 1,
    },
    {
        "corridor_id": "CORR_TN_TARAMANI",
        "year": 2024,
        "two_wheeler_fatalities": 3,
        "pedestrian_fatalities": 2,
        "age_18_45_fatalities": 4,
        "data_source": "Illustrative Demo Baseline (aligned to MoRTH/CoERS 2024 proportions)",
        "is_synthetic_baseline": 1,
    },
    {
        "corridor_id": "CORR_OD_PURI_MKT",
        "year": 2024,
        "two_wheeler_fatalities": 5,
        "pedestrian_fatalities": 4,
        "age_18_45_fatalities": 6,
        "data_source": "Illustrative Demo Baseline (aligned to MoRTH/CoERS 2024 proportions)",
        "is_synthetic_baseline": 1,
    },
    {
        "corridor_id": "CORR_KA_SILKBOARD",
        "year": 2024,
        "two_wheeler_fatalities": 4,
        "pedestrian_fatalities": 2,
        "age_18_45_fatalities": 5,
        "data_source": "Illustrative Demo Baseline (aligned to MoRTH/CoERS 2024 proportions)",
        "is_synthetic_baseline": 1,
    },
    {
        "corridor_id": "CORR_MH_UNIVCHOWK",
        "year": 2024,
        "two_wheeler_fatalities": 3,
        "pedestrian_fatalities": 1,
        "age_18_45_fatalities": 3,
        "data_source": "Illustrative Demo Baseline (aligned to MoRTH/CoERS 2024 proportions)",
        "is_synthetic_baseline": 1,
    },
    {
        "corridor_id": "CORR_UP_SITAPUR",
        "year": 2024,
        "two_wheeler_fatalities": 5,
        "pedestrian_fatalities": 3,
        "age_18_45_fatalities": 5,
        "data_source": "Illustrative Demo Baseline (aligned to MoRTH/CoERS 2024 proportions)",
        "is_synthetic_baseline": 1,
    },
]


def seed_initial_database(db: DatabaseManager, reset: bool = True) -> None:
    """Initialize schema, corridors, illustrative crash baselines, and starter simulations."""
    db.init_db(reset=reset)
    for corridor in SAMPLE_CORRIDORS:
        db.upsert_corridor(corridor)
    db.insert_historical_crashes(ILLUSTRATIVE_CRASH_BASELINES)

    run_synthetic_scenario(db, "CORR_OD_NH16", "Night Unlit Market Crossing", event_count=14, seed=101)
    run_synthetic_scenario(db, "CORR_OD_PURI_MKT", "Night Unlit Market Crossing", event_count=12, seed=102)
    run_synthetic_scenario(db, "CORR_TN_TARAMANI", "Day Campus Rush", event_count=10, seed=103)
    run_synthetic_scenario(db, "CORR_KA_SILKBOARD", "Day Campus Rush", event_count=9, seed=104)
    run_synthetic_scenario(db, "CORR_UP_SITAPUR", "Rainy Highway Shoulder", event_count=11, seed=105)
    run_synthetic_scenario(db, "CORR_MH_UNIVCHOWK", "Day Campus Rush", event_count=7, seed=106)
    db.refresh_all_interventions()
