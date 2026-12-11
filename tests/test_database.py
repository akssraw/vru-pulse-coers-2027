"""Unit tests for SQLite schema, SQL risk views, and intervention generation."""

from __future__ import annotations

from vru_pulse.database import DatabaseManager
from vru_pulse.seed_data import seed_initial_database


def test_seed_creates_corridors_views_and_interventions(tmp_path) -> None:
    db_file = tmp_path / "test_vru.db"
    db = DatabaseManager(db_file)
    seed_initial_database(db, reset=True)

    summary_df = db.get_corridor_summary_df()
    assert len(summary_df) == 6
    assert summary_df["vru_risk_index"].between(0.0, 100.0).all()
    assert summary_df["total_events"].sum() > 0

    # Unlit crossing with missing zebra crossing should rank higher than well-lit campuses
    top_corridor = summary_df.iloc[0]
    assert top_corridor["vru_risk_index"] > 40.0

    interventions = db.fetch_all("SELECT * FROM interventions;")
    assert len(interventions) >= 4


def test_lighting_breakdown_view_aggregates_correctly(tmp_path) -> None:
    db = DatabaseManager(tmp_path / "test_lighting.db")
    seed_initial_database(db, reset=True)
    breakdown_df = db.get_lighting_breakdown_df()
    assert not breakdown_df.empty
    assert set(breakdown_df["source_mode"].unique()).issubset({"SYNTHETIC_DEMO", "CV_VIDEO"})
