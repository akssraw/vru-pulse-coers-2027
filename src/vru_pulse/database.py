"""SQLite persistence layer and analytical SQL query helpers for VRU-Pulse."""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterable, Iterator

import pandas as pd

from .config import DB_PATH, INTERVENTION_CATALOG, SQL_SCHEMA_PATH


class DatabaseManager:
    """Manages SQLite schema initialization, writes, and analytical SQL views."""

    def __init__(self, db_path: Path | str = DB_PATH) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        """Yield a foreign-key-enabled SQLite connection with dict-like rows."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _ensure_column_migrations(self, conn: sqlite3.Connection) -> None:
        """Apply additive migrations cleanly on pre-existing SQLite databases."""
        existing_tables = {
            r["name"]
            for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table';").fetchall()
        }
        if "analysis_sessions" in existing_tables:
            cols = {r["name"] for r in conn.execute("PRAGMA table_info(analysis_sessions);").fetchall()}
            if "pilot_phase" not in cols:
                conn.execute(
                    "ALTER TABLE analysis_sessions ADD COLUMN pilot_phase TEXT NOT NULL DEFAULT 'Baseline';"
                )
            if "calibration_mode" not in cols:
                conn.execute(
                    "ALTER TABLE analysis_sessions ADD COLUMN calibration_mode TEXT NOT NULL DEFAULT 'Auto-Scale (3.5m Lane)';"
                )
        if "vru_events" in existing_tables:
            cols = {r["name"] for r in conn.execute("PRAGMA table_info(vru_events);").fetchall()}
            if "clearance_m" not in cols:
                conn.execute("ALTER TABLE vru_events ADD COLUMN clearance_m REAL;")
            if "rel_speed_kmh" not in cols:
                conn.execute("ALTER TABLE vru_events ADD COLUMN rel_speed_kmh REAL;")

    def init_db(self, reset: bool = False) -> None:
        """Create schema and analytical SQL views; optionally wipe existing DB."""
        if reset and self.db_path.exists():
            self.db_path.unlink()
        schema_sql = SQL_SCHEMA_PATH.read_text(encoding="utf-8")
        with self.connect() as conn:
            self._ensure_column_migrations(conn)
            conn.executescript(schema_sql)

    def fetch_all(self, query: str, params: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
        """Execute a parameterized SELECT query and return rows as dictionaries."""
        with self.connect() as conn:
            cursor = conn.execute(query, params)
            return [dict(row) for row in cursor.fetchall()]

    def fetch_df(self, query: str, params: tuple[Any, ...] = ()) -> pd.DataFrame:
        """Execute a parameterized SELECT query and return a pandas DataFrame."""
        with self.connect() as conn:
            return pd.read_sql_query(query, conn, params=params)

    def upsert_corridor(self, corridor: dict[str, Any]) -> None:
        """Insert or update a monitored road corridor or crossing."""
        sql = """
            INSERT INTO corridors (
                corridor_id, name, city_or_district, road_type,
                latitude, longitude, speed_limit_kmh,
                has_streetlights, has_zebra_crossing
            )
            VALUES (
                :corridor_id, :name, :city_or_district, :road_type,
                :latitude, :longitude, :speed_limit_kmh,
                :has_streetlights, :has_zebra_crossing
            )
            ON CONFLICT(corridor_id) DO UPDATE SET
                name = excluded.name,
                city_or_district = excluded.city_or_district,
                road_type = excluded.road_type,
                latitude = excluded.latitude,
                longitude = excluded.longitude,
                speed_limit_kmh = excluded.speed_limit_kmh,
                has_streetlights = excluded.has_streetlights,
                has_zebra_crossing = excluded.has_zebra_crossing;
        """
        with self.connect() as conn:
            conn.execute(sql, corridor)

    def insert_historical_crashes(self, rows: Iterable[dict[str, Any]]) -> None:
        """Insert historical crash baseline rows."""
        sql = """
            INSERT INTO historical_crashes (
                corridor_id, year, two_wheeler_fatalities,
                pedestrian_fatalities, age_18_45_fatalities,
                data_source, is_synthetic_baseline
            )
            VALUES (
                :corridor_id, :year, :two_wheeler_fatalities,
                :pedestrian_fatalities, :age_18_45_fatalities,
                :data_source, :is_synthetic_baseline
            );
        """
        with self.connect() as conn:
            conn.executemany(sql, list(rows))

    def insert_session(
        self,
        corridor_id: str,
        source_name: str,
        source_mode: str,
        lighting_condition: str,
        frames_analyzed: int,
        fps: float,
        avg_luminance: float,
        avg_glare_ratio: float,
        visibility_rating: str,
        pilot_phase: str = "Baseline",
        calibration_mode: str = "Auto-Scale (3.5m Lane)",
    ) -> int:
        """Record an analysis session and return its primary key."""
        sql = """
            INSERT INTO analysis_sessions (
                corridor_id, source_name, source_mode, lighting_condition,
                frames_analyzed, fps, avg_luminance, avg_glare_ratio,
                visibility_rating, pilot_phase, calibration_mode
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
        """
        with self.connect() as conn:
            cur = conn.execute(
                sql,
                (
                    corridor_id,
                    source_name,
                    source_mode,
                    lighting_condition,
                    frames_analyzed,
                    fps,
                    avg_luminance,
                    avg_glare_ratio,
                    visibility_rating,
                    pilot_phase,
                    calibration_mode,
                ),
            )
            return int(cur.lastrowid)

    def insert_events(self, events: Iterable[dict[str, Any]]) -> int:
        """Bulk insert detected or simulated VRU events."""
        raw_list = list(events)
        if not raw_list:
            return 0
        event_list = [
            {
                "clearance_m": None,
                "rel_speed_kmh": None,
                **ev,
            }
            for ev in raw_list
        ]
        sql = """
            INSERT INTO vru_events (
                session_id, corridor_id, frame_idx, timestamp_sec,
                lighting_condition, vru_type, conflict_type, severity_score,
                min_gap_norm, clearance_m, rel_speed_kmh, ttc_proxy_sec,
                luminance_score, glare_ratio, helmet_status,
                detector_confidence, source_mode, notes
            )
            VALUES (
                :session_id, :corridor_id, :frame_idx, :timestamp_sec,
                :lighting_condition, :vru_type, :conflict_type, :severity_score,
                :min_gap_norm, :clearance_m, :rel_speed_kmh, :ttc_proxy_sec,
                :luminance_score, :glare_ratio, :helmet_status,
                :detector_confidence, :source_mode, :notes
            );
        """
        with self.connect() as conn:
            conn.executemany(sql, event_list)
        return len(event_list)

    def record_benchmark(
        self,
        dataset_label: str,
        condition: str,
        source_type: str,
        frames_tested: int,
        detections_count: int,
        avg_latency_ms: float,
        precision_pct: float | None,
        recall_pct: float | None,
        known_failure_mode: str,
    ) -> None:
        """Store an honest Rule-02 stress-test / benchmark record."""
        sql = """
            INSERT INTO benchmark_runs (
                dataset_label, condition, source_type, frames_tested,
                detections_count, avg_latency_ms, precision_pct, recall_pct,
                known_failure_mode
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
        """
        with self.connect() as conn:
            conn.execute(
                sql,
                (
                    dataset_label,
                    condition,
                    source_type,
                    frames_tested,
                    detections_count,
                    avg_latency_ms,
                    precision_pct,
                    recall_pct,
                    known_failure_mode,
                ),
            )

    def refresh_interventions_for_corridor(self, corridor_id: str) -> int:
        """Compute SQL-driven Theme 02 intervention recommendations for a corridor."""
        summary_rows = self.fetch_all(
            "SELECT * FROM vw_corridor_risk_summary WHERE corridor_id = ?;",
            (corridor_id,),
        )
        if not summary_rows:
            return 0
        row = summary_rows[0]

        counts = self.fetch_all(
            """
            SELECT
                SUM(CASE WHEN conflict_type = 'Crossing-Conflict' THEN 1 ELSE 0 END) AS crossing_conflicts,
                SUM(CASE WHEN conflict_type = 'Close-Pass' THEN 1 ELSE 0 END) AS close_passes,
                SUM(CASE WHEN conflict_type IN ('No-Helmet-Preview', 'Triple-Riding') THEN 1 ELSE 0 END) AS rider_compliance_flags
            FROM vru_events
            WHERE corridor_id = ?;
            """,
            (corridor_id,),
        )[0]

        recommendations: list[dict[str, Any]] = []
        if row["has_streetlights"] == 0 or row["low_light_events"] >= 3 or row["avg_luminance"] < 75.0:
            recommendations.append({"corridor_id": corridor_id, **INTERVENTION_CATALOG["night_visibility"]})
        if row["has_zebra_crossing"] == 0 or (counts["crossing_conflicts"] or 0) >= 2:
            recommendations.append({"corridor_id": corridor_id, **INTERVENTION_CATALOG["safe_crossing"]})
        if row["no_helmet_count"] >= 2 or (counts["rider_compliance_flags"] or 0) >= 2 or row["hist_18_45_fatalities"] >= 2:
            recommendations.append({"corridor_id": corridor_id, **INTERVENTION_CATALOG["two_wheeler_behavior"]})
        if (counts["close_passes"] or 0) >= 2 or row["vru_risk_index"] >= 45.0:
            recommendations.append({"corridor_id": corridor_id, **INTERVENTION_CATALOG["close_pass_enforcement"]})

        with self.connect() as conn:
            conn.execute("DELETE FROM interventions WHERE corridor_id = ? AND status = 'Proposed';", (corridor_id,))
            if recommendations:
                conn.executemany(
                    """
                    INSERT INTO interventions (
                        corridor_id, target_pillar, recommended_action,
                        deployer_agency, estimated_cost_inr, expected_impact
                    )
                    VALUES (
                        :corridor_id, :target_pillar, :recommended_action,
                        :deployer_agency, :estimated_cost_inr, :expected_impact
                    );
                    """,
                    recommendations,
                )
        return len(recommendations)

    def refresh_all_interventions(self) -> int:
        """Refresh SQL-driven interventions across every registered corridor."""
        corridors = self.fetch_all("SELECT corridor_id FROM corridors;")
        total = 0
        for c in corridors:
            total += self.refresh_interventions_for_corridor(c["corridor_id"])
        return total

    def get_corridor_summary_df(self) -> pd.DataFrame:
        """Fetch the SQL composite corridor risk view."""
        return self.fetch_df("SELECT * FROM vw_corridor_risk_summary;")

    def get_lighting_breakdown_df(self) -> pd.DataFrame:
        """Fetch the lighting x VRU conflict SQL view."""
        return self.fetch_df("SELECT * FROM vw_lighting_conflict_breakdown;")

    def get_pilot_comparison_df(self) -> pd.DataFrame:
        """Fetch Baseline vs Post-Intervention pilot comparison SQL view."""
        return self.fetch_df("SELECT * FROM vw_pilot_impact_comparison;")

    @staticmethod
    def _df_to_markdown(df: pd.DataFrame) -> str:
        """Render a DataFrame as a GitHub-flavored Markdown table without extra deps."""
        if df.empty:
            return "_No rows available._"
        cols = [str(c) for c in df.columns]
        header = "| " + " | ".join(cols) + " |"
        sep = "| " + " | ".join("---" for _ in cols) + " |"
        rows = [
            "| " + " | ".join(str(val) for val in row) + " |"
            for row in df.itertuples(index=False, name=None)
        ]
        return "\n".join([header, sep, *rows])

    def export_pilot_audit_markdown(self) -> str:
        """Build a concise Markdown road-safety audit report from live SQLite tables."""
        summary = self.get_corridor_summary_df()
        interventions = self.fetch_all(
            """
            SELECT c.name, i.target_pillar, i.recommended_action,
                   i.deployer_agency, i.estimated_cost_inr, i.status
            FROM interventions i
            JOIN corridors c ON i.corridor_id = c.corridor_id
            ORDER BY i.estimated_cost_inr ASC;
            """
        )
        pilot_df = self.get_pilot_comparison_df()
        total_budget = sum(int(r["estimated_cost_inr"]) for r in interventions)

        summary_cols = [
            "corridor_id",
            "name",
            "vru_risk_index",
            "total_events",
            "near_miss_count",
            "low_light_events",
            "no_helmet_count",
        ]
        lines = [
            "# VRU-Pulse Pilot Road Safety Audit Report (Theme 02)",
            "",
            "## 1. Corridor Risk Ranking (`vw_corridor_risk_summary`)",
            self._df_to_markdown(summary[summary_cols]) if not summary.empty else "_No corridor telemetry available._",
            "",
            "## 2. Baseline vs. Post-Intervention Pilot Tracking (`vw_pilot_impact_comparison`)",
            self._df_to_markdown(pilot_df),
            "",
            f"## 3. Recommended Theme 02 Interventions (Total Est. Budget: INR {total_budget:,})",
        ]
        for item in interventions:
            lines.append(
                f"- **{item['name']}** [{item['target_pillar']} | {item['status']}] — "
                f"{item['recommended_action']} (*Deployer:* {item['deployer_agency']}, "
                f"*Est. Cost:* INR {int(item['estimated_cost_inr']):,})"
            )
        return "\n".join(lines) + "\n"

    def get_behavioral_summary(self) -> dict[str, Any]:
        """Compute live 18-45 rider & pedestrian behavioral risk indicators from SQLite."""
        agg = self.fetch_all(
            """
            SELECT
                COUNT(*) AS total_events,
                SUM(CASE WHEN conflict_type = 'No-Helmet-Preview' THEN 1 ELSE 0 END) AS no_helmet_flags,
                SUM(CASE WHEN conflict_type = 'Triple-Riding' THEN 1 ELSE 0 END) AS triple_riding_flags,
                SUM(CASE WHEN conflict_type = 'Close-Pass' THEN 1 ELSE 0 END) AS close_pass_flags,
                SUM(CASE WHEN conflict_type = 'Crossing-Conflict' THEN 1 ELSE 0 END) AS crossing_flags,
                SUM(CASE WHEN lighting_condition IN ('Dusk/Shadow', 'Night', 'Rain/Blur') THEN 1 ELSE 0 END) AS low_light_events
            FROM vru_events;
            """
        )[0]
        top_corr = self.fetch_all(
            """
            SELECT corridor_id, name, vru_risk_index, no_helmet_count, low_light_events, hist_18_45_fatalities
            FROM vw_corridor_risk_summary
            LIMIT 2;
            """
        )
        hist_18_45 = self.fetch_all(
            "SELECT COALESCE(SUM(hist_18_45_fatalities), 0) AS total_18_45 FROM vw_corridor_risk_summary;"
        )[0]["total_18_45"]
        total_ev = int(agg["total_events"] or 0)
        low_light = int(agg["low_light_events"] or 0)
        return {
            "total_events": total_ev,
            "no_helmet_flags": int(agg["no_helmet_flags"] or 0),
            "triple_riding_flags": int(agg["triple_riding_flags"] or 0),
            "close_pass_flags": int(agg["close_pass_flags"] or 0),
            "crossing_flags": int(agg["crossing_flags"] or 0),
            "low_light_pct": round((low_light / total_ev) * 100.0, 1) if total_ev else 0.0,
            "hist_18_45_fatalities": int(hist_18_45 or 0),
            "top_corridors": top_corr,
        }

    def export_behavioral_brief_markdown(self) -> str:
        """Export a ready-to-deploy Theme 02 18-45 Campus & Ward Behavioral Action Brief."""
        b = self.get_behavioral_summary()
        top_names = ", ".join(f"{c['name']} (Risk {c['vru_risk_index']}/100)" for c in b["top_corridors"]) or "Monitored Corridors"
        lines = [
            "# VRU-Pulse Theme 02: 18–45 Rider & Pedestrian Behavioral Action Brief",
            "",
            "> **CoERS 2027 Alignment:** Targets ages 18–45 (66.1% of national road deaths) with data-backed campus & ward nudges.",
            "",
            "## Live Telemetry Snapshot",
            f"- **Priority Hotspots:** {top_names}",
            f"- **No-Helmet Flags Logged:** {b['no_helmet_flags']}",
            f"- **Triple-Riding Flags Logged:** {b['triple_riding_flags']}",
            f"- **Close-Pass & Crossing Conflicts:** {b['close_pass_flags']} close-passes / {b['crossing_flags']} crossing conflicts",
            f"- **Low-Light / Night / Rain Exposure:** {b['low_light_pct']}% of logged events",
            f"- **Historical 18–45 Fatalities Across Monitored Corridors:** {b['hist_18_45_fatalities']}",
            "",
            "## Targeted Behavioral & Community Nudges (Low-Cost Deployable)",
            "1. **Gate-Level Helmet Verification & Peer Pledge (₹15,000 / campus):** Focus evening 6 PM–9 PM checks at top-ranked gates using real close-pass visuals rather than generic posters.",
            "2. **Reflective Tape & Dusk Visibility Kit:** Distribute retro-reflective strips for student two-wheelers & pedestrians along corridors with >50% low-light conflict exposure.",
            "3. **1.5m Safe-Passing & Zebra Yield Signage:** Place visual metric clearance boards (`0.41m` close-pass risk vs `1.5m` safe buffer) ahead of raised tabletop crossings.",
        ]
        return "\n".join(lines) + "\n"
