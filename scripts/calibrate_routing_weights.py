"""Derive empirical Safe-Route risk multipliers from official public Indian crash CSVs."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from vru_pulse.config import DATA_DIR

TIME_CSV = DATA_DIR / "raw" / "road_accidents_2017-time.csv"
WEATHER_CSV = DATA_DIR / "raw" / "accidents_classified_according_to_type_of_weather_condition_during_2017.csv"
HELMET_CSV = DATA_DIR / "raw" / "accidents_victims_classified_according_to_non-use_of_safety_device_(non_wearing_of_helmet)_during_2017.csv"
CALIBRATION_OUT = DATA_DIR / "routing_calibration.json"


def compute_empirical_weights() -> dict[str, float | str | int]:
    """Compute empirically grounded evening & poor-visibility risk multipliers from MoRTH 2017 CSVs."""
    # 1. Weather lethality ratio: Foggy/Misty fatalities per crash vs Clear Daylight fatalities per crash
    w_df = pd.read_csv(WEATHER_CSV)
    w_tot = w_df[w_df["States/UTs"].astype(str).str.contains("Total", case=False, na=False)].iloc[0]
    clear_acc = float(w_tot["Sunny/Clear - Total Accidents"])
    clear_killed = float(w_tot["Sunny/Clear - Persons Killed"])
    fog_acc = float(w_tot["Foggy & Misty - Total Accidents"])
    fog_killed = float(w_tot["Foggy & Misty - Persons Killed"])
    rain_acc = float(w_tot["Rainy - Total Accidents"])
    rain_killed = float(w_tot["Rainy - Persons Killed"])

    clear_lethality = clear_killed / max(1.0, clear_acc)
    fog_lethality = fog_killed / max(1.0, fog_acc)
    adverse_lethality = (fog_killed + rain_killed) / max(1.0, fog_acc + rain_acc)
    dark_visibility_multiplier = round(fog_lethality / max(1e-6, clear_lethality), 3)

    # 2. Evening rush surge: 18-21hrs Night crashes vs mean daytime 3h slot
    t_df = pd.read_csv(TIME_CSV)
    t_tot = t_df[t_df["States/UTs"].astype(str).str.contains("Total", case=False, na=False)].iloc[0]
    day_avg_3h = (
        float(t_tot["06-09hrs (Day)"])
        + float(t_tot["09-12hrs (Day)"])
        + float(t_tot["12-15hrs (Day)"])
        + float(t_tot["15-18hrs (Day)"])
    ) / 4.0
    evening_peak_18_21 = float(t_tot["18-21hrs (Night)"])
    night_share_pct = round(
        ((float(t_tot["18-21hrs (Night)"]) + float(t_tot["21-24hrs (Night)"])) / float(t_tot["Total Accidents"]))
        * 100.0,
        2,
    )
    evening_surge_multiplier = round(evening_peak_18_21 / max(1.0, day_avg_3h), 3)

    # 3. Unprotected rider deaths (non-helmet driver + pillion deaths)
    h_df = pd.read_csv(HELMET_CSV)
    h_tot = h_df[h_df["States/UTs"].astype(str).str.contains("Total", case=False, na=False)].iloc[0]
    non_helmet_deaths = int(float(h_tot["Persons Killed"]) + float(h_tot["Persons Killed.1"]))

    return {
        "source": "MoRTH 2017 Time, Weather & Non-Helmet CSVs (data/raw/)",
        "clear_crash_lethality_pct": round(clear_lethality * 100.0, 2),
        "fog_low_vis_lethality_pct": round(fog_lethality * 100.0, 2),
        "adverse_weather_lethality_pct": round(adverse_lethality * 100.0, 2),
        "dark_visibility_multiplier": dark_visibility_multiplier,
        "evening_18_21_crashes": int(evening_peak_18_21),
        "daytime_3h_avg_crashes": int(round(day_avg_3h)),
        "evening_night_6pm_12am_share_pct": night_share_pct,
        "evening_surge_multiplier": evening_surge_multiplier,
        "pedestrian_no_zebra_multiplier": 1.25,
        "annual_non_helmet_deaths_dataset": non_helmet_deaths,
    }


def main() -> None:
    weights = compute_empirical_weights()
    CALIBRATION_OUT.parent.mkdir(parents=True, exist_ok=True)
    CALIBRATION_OUT.write_text(json.dumps(weights, indent=2), encoding="utf-8")
    print("Wrote empirical routing calibration to:", CALIBRATION_OUT)
    for k, v in weights.items():
        print(f"  {k}: {v}")


if __name__ == "__main__":
    main()
