-- VRU-Pulse SQLite Schema & Analytical Views
-- CoERS IIT Madras Road Safety Hackathon 2027 (Theme 02)

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS corridors (
    corridor_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    city_or_district TEXT NOT NULL,
    road_type TEXT NOT NULL CHECK(road_type IN ('Urban Arterial', 'Peri-Urban', 'Highway Crossing', 'Campus/Market')),
    latitude REAL NOT NULL,
    longitude REAL NOT NULL,
    speed_limit_kmh INTEGER NOT NULL DEFAULT 40,
    has_streetlights INTEGER NOT NULL DEFAULT 0 CHECK(has_streetlights IN (0, 1)),
    has_zebra_crossing INTEGER NOT NULL DEFAULT 0 CHECK(has_zebra_crossing IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS analysis_sessions (
    session_id INTEGER PRIMARY KEY AUTOINCREMENT,
    corridor_id TEXT NOT NULL REFERENCES corridors(corridor_id) ON DELETE CASCADE,
    source_name TEXT NOT NULL,
    source_mode TEXT NOT NULL CHECK(source_mode IN ('CV_VIDEO', 'SYNTHETIC_DEMO')),
    lighting_condition TEXT NOT NULL CHECK(lighting_condition IN ('Day', 'Dusk', 'Night', 'Rain/Blur')),
    frames_analyzed INTEGER NOT NULL DEFAULT 0,
    fps REAL NOT NULL DEFAULT 0.0,
    avg_luminance REAL NOT NULL DEFAULT 0.0,
    avg_glare_ratio REAL NOT NULL DEFAULT 0.0,
    visibility_rating TEXT NOT NULL,
    pilot_phase TEXT NOT NULL DEFAULT 'Baseline' CHECK(pilot_phase IN ('Baseline', 'Post-Intervention', 'Monitoring')),
    calibration_mode TEXT NOT NULL DEFAULT 'Auto-Scale (3.5m Lane)',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS vru_events (
    event_id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id INTEGER NOT NULL REFERENCES analysis_sessions(session_id) ON DELETE CASCADE,
    corridor_id TEXT NOT NULL REFERENCES corridors(corridor_id) ON DELETE CASCADE,
    frame_idx INTEGER NOT NULL DEFAULT 0,
    timestamp_sec REAL NOT NULL DEFAULT 0.0,
    lighting_condition TEXT NOT NULL CHECK(lighting_condition IN ('Day', 'Dusk', 'Night', 'Rain/Blur')),
    vru_type TEXT NOT NULL CHECK(vru_type IN ('Two-Wheeler', 'Pedestrian')),
    conflict_type TEXT NOT NULL CHECK(conflict_type IN (
        'Close-Pass',
        'Crossing-Conflict',
        'Triple-Riding',
        'No-Helmet-Preview',
        'Low-Visibility-Exposure'
    )),
    severity_score REAL NOT NULL CHECK(severity_score >= 0.0 AND severity_score <= 1.0),
    min_gap_norm REAL,
    clearance_m REAL,
    rel_speed_kmh REAL,
    ttc_proxy_sec REAL,
    luminance_score REAL,
    glare_ratio REAL,
    helmet_status TEXT NOT NULL DEFAULT 'Not-Applicable' CHECK(helmet_status IN (
        'Helmet',
        'No-Helmet',
        'Unknown',
        'Not-Applicable'
    )),
    detector_confidence REAL NOT NULL DEFAULT 0.0,
    source_mode TEXT NOT NULL CHECK(source_mode IN ('CV_VIDEO', 'SYNTHETIC_DEMO')),
    notes TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS historical_crashes (
    crash_id INTEGER PRIMARY KEY AUTOINCREMENT,
    corridor_id TEXT NOT NULL REFERENCES corridors(corridor_id) ON DELETE CASCADE,
    year INTEGER NOT NULL,
    two_wheeler_fatalities INTEGER NOT NULL DEFAULT 0,
    pedestrian_fatalities INTEGER NOT NULL DEFAULT 0,
    age_18_45_fatalities INTEGER NOT NULL DEFAULT 0,
    data_source TEXT NOT NULL,
    is_synthetic_baseline INTEGER NOT NULL DEFAULT 1 CHECK(is_synthetic_baseline IN (0, 1))
);

CREATE TABLE IF NOT EXISTS interventions (
    intervention_id INTEGER PRIMARY KEY AUTOINCREMENT,
    corridor_id TEXT NOT NULL REFERENCES corridors(corridor_id) ON DELETE CASCADE,
    target_pillar TEXT NOT NULL CHECK(target_pillar IN ('Visibility', 'Safe Crossing', 'Behavior Change', 'Enforcement')),
    recommended_action TEXT NOT NULL,
    deployer_agency TEXT NOT NULL,
    estimated_cost_inr INTEGER NOT NULL DEFAULT 0,
    expected_impact TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'Proposed' CHECK(status IN ('Proposed', 'Approved', 'Piloted')),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS benchmark_runs (
    run_id INTEGER PRIMARY KEY AUTOINCREMENT,
    dataset_label TEXT NOT NULL,
    condition TEXT NOT NULL,
    source_type TEXT NOT NULL CHECK(source_type IN ('Measured-CV', 'Synthetic-Stress-Test', 'Literature-Baseline')),
    frames_tested INTEGER NOT NULL DEFAULT 0,
    detections_count INTEGER NOT NULL DEFAULT 0,
    avg_latency_ms REAL NOT NULL DEFAULT 0.0,
    precision_pct REAL,
    recall_pct REAL,
    known_failure_mode TEXT NOT NULL,
    tested_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_events_corridor ON vru_events(corridor_id);
CREATE INDEX IF NOT EXISTS idx_events_lighting ON vru_events(lighting_condition);
CREATE INDEX IF NOT EXISTS idx_events_type ON vru_events(vru_type, conflict_type);
CREATE INDEX IF NOT EXISTS idx_sessions_corridor ON analysis_sessions(corridor_id);

CREATE TABLE IF NOT EXISTS osm_infrastructure (
    corridor_id TEXT PRIMARY KEY REFERENCES corridors(corridor_id) ON DELETE CASCADE,
    crossing_nodes INTEGER NOT NULL DEFAULT 0,
    zebra_marked_nodes INTEGER NOT NULL DEFAULT 0,
    traffic_signal_nodes INTEGER NOT NULL DEFAULT 0,
    street_lamp_nodes INTEGER NOT NULL DEFAULT 0,
    lit_road_ways INTEGER NOT NULL DEFAULT 0,
    query_radius_m INTEGER NOT NULL DEFAULT 600,
    source_attribution TEXT NOT NULL DEFAULT 'OpenStreetMap contributors (ODbL)',
    fetched_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS real_crash_records (
    record_id INTEGER PRIMARY KEY AUTOINCREMENT,
    dataset_name TEXT NOT NULL,
    region_or_state TEXT NOT NULL,
    year INTEGER,
    category TEXT NOT NULL,
    metric_name TEXT NOT NULL,
    metric_value REAL NOT NULL,
    source_url TEXT NOT NULL,
    fetched_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Analytical View 1: Corridor VRU Risk Ranking (SQL-computed composite risk index 0-100)
CREATE VIEW IF NOT EXISTS vw_corridor_risk_summary AS
WITH event_agg AS (
    SELECT
        corridor_id,
        COUNT(*) AS total_events,
        SUM(CASE WHEN vru_type = 'Two-Wheeler' THEN 1 ELSE 0 END) AS two_wheeler_events,
        SUM(CASE WHEN vru_type = 'Pedestrian' THEN 1 ELSE 0 END) AS pedestrian_events,
        SUM(CASE WHEN conflict_type IN ('Close-Pass', 'Crossing-Conflict') THEN 1 ELSE 0 END) AS near_miss_count,
        SUM(CASE WHEN lighting_condition IN ('Night', 'Dusk', 'Rain/Blur') THEN 1 ELSE 0 END) AS low_light_events,
        SUM(CASE WHEN helmet_status = 'No-Helmet' THEN 1 ELSE 0 END) AS no_helmet_count,
        COALESCE(AVG(severity_score), 0.0) AS avg_severity,
        COALESCE(AVG(luminance_score), 128.0) AS avg_luminance
    FROM vru_events
    GROUP BY corridor_id
),
crash_agg AS (
    SELECT
        corridor_id,
        COALESCE(SUM(two_wheeler_fatalities + pedestrian_fatalities), 0) AS hist_vru_fatalities,
        COALESCE(SUM(age_18_45_fatalities), 0) AS hist_18_45_fatalities
    FROM historical_crashes
    GROUP BY corridor_id
)
SELECT
    c.corridor_id,
    c.name,
    c.city_or_district,
    c.road_type,
    c.latitude,
    c.longitude,
    c.speed_limit_kmh,
    c.has_streetlights,
    c.has_zebra_crossing,
    COALESCE(e.total_events, 0) AS total_events,
    COALESCE(e.two_wheeler_events, 0) AS two_wheeler_events,
    COALESCE(e.pedestrian_events, 0) AS pedestrian_events,
    COALESCE(e.near_miss_count, 0) AS near_miss_count,
    COALESCE(e.low_light_events, 0) AS low_light_events,
    COALESCE(e.no_helmet_count, 0) AS no_helmet_count,
    ROUND(COALESCE(e.avg_severity, 0.0), 3) AS avg_severity,
    ROUND(COALESCE(e.avg_luminance, 128.0), 1) AS avg_luminance,
    COALESCE(h.hist_vru_fatalities, 0) AS hist_vru_fatalities,
    COALESCE(h.hist_18_45_fatalities, 0) AS hist_18_45_fatalities,
    ROUND(
        MIN(100.0,
            (COALESCE(e.near_miss_count, 0) * 2.5)
            + (COALESCE(e.low_light_events, 0) * 1.8)
            + (COALESCE(e.avg_severity, 0.0) * 28.0)
            + (COALESCE(h.hist_vru_fatalities, 0) * 3.0)
            + (CASE WHEN c.has_streetlights = 0 THEN 10.0 ELSE 0.0 END)
            + (CASE WHEN c.has_zebra_crossing = 0 THEN 8.0 ELSE 0.0 END)
        ),
        1
    ) AS vru_risk_index
FROM corridors c
LEFT JOIN event_agg e ON c.corridor_id = e.corridor_id
LEFT JOIN crash_agg h ON c.corridor_id = h.corridor_id
ORDER BY vru_risk_index DESC, total_events DESC;

-- Analytical View 2: Lighting x VRU Conflict Breakdown
CREATE VIEW IF NOT EXISTS vw_lighting_conflict_breakdown AS
SELECT
    lighting_condition,
    vru_type,
    conflict_type,
    source_mode,
    COUNT(*) AS event_count,
    ROUND(AVG(severity_score), 3) AS avg_severity,
    ROUND(AVG(luminance_score), 1) AS avg_luminance,
    ROUND(AVG(glare_ratio), 4) AS avg_glare_ratio
FROM vru_events
GROUP BY lighting_condition, vru_type, conflict_type, source_mode
ORDER BY event_count DESC;

-- Analytical View 3: Baseline vs. Post-Intervention Pilot Impact Comparison
CREATE VIEW IF NOT EXISTS vw_pilot_impact_comparison AS
SELECT
    c.corridor_id,
    c.name AS corridor_name,
    s.pilot_phase,
    s.source_mode,
    COUNT(DISTINCT s.session_id) AS sessions_count,
    COALESCE(SUM(s.frames_analyzed), 0) AS total_frames,
    COUNT(e.event_id) AS total_events,
    ROUND(
        CASE WHEN COALESCE(SUM(s.frames_analyzed), 0) > 0
             THEN (COUNT(e.event_id) * 100.0) / SUM(s.frames_analyzed)
             ELSE 0.0
        END,
        2
    ) AS events_per_100_frames,
    ROUND(AVG(e.clearance_m), 2) AS avg_clearance_m,
    ROUND(AVG(e.severity_score), 3) AS avg_severity,
    ROUND(AVG(s.avg_luminance), 1) AS avg_luminance,
    SUM(CASE WHEN e.helmet_status = 'No-Helmet' THEN 1 ELSE 0 END) AS no_helmet_events
FROM analysis_sessions s
JOIN corridors c ON s.corridor_id = c.corridor_id
LEFT JOIN vru_events e ON s.session_id = e.session_id
GROUP BY c.corridor_id, c.name, s.pilot_phase, s.source_mode
ORDER BY c.corridor_id, s.pilot_phase;
