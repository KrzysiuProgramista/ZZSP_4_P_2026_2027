PRAGMA foreign_keys = ON;

-- Create a reusable analytical view without overwriting the existing suspicious_sources view.
-- Note: SQLite views cannot take runtime parameters directly; update the UTC window
-- in the CTE or filter on timestamp when querying the view.
CREATE VIEW IF NOT EXISTS source_activity_report AS
WITH filtered_events AS (
    -- Grain: 1 row = 1 network event within the selected UTC time range
    SELECT
        event_id,
        timestamp,
        src_ip,
        dst_port,
        event_type,
        action
    FROM network_events
    WHERE timestamp >= '2026-09-18T10:00:00'
      AND timestamp <= '2026-09-18T10:30:00'
),
ip_summary AS (
    -- Grain: 1 row = 1 unique source IP address (src_ip) in the selected window
    SELECT
        src_ip,
        COUNT(*) AS total_events,
        SUM(CASE WHEN event_type = 'AUTH_FAILURE' THEN 1 ELSE 0 END) AS auth_failure_count,
        SUM(CASE WHEN action = 'BLOCK' THEN 1 ELSE 0 END) AS block_count,
        COUNT(DISTINCT dst_port) AS distinct_dst_ports
    FROM filtered_events
    GROUP BY src_ip
)
SELECT
    src_ip,
    total_events,
    auth_failure_count,
    block_count,
    distinct_dst_ports,
    -- Classify sources using justified thresholds aligned with sample brute-force and scan activity
    CASE
        WHEN auth_failure_count >= 5
          OR block_count >= 15
          OR distinct_dst_ports >= 15 THEN 'INVESTIGATE'
        WHEN auth_failure_count BETWEEN 1 AND 4
          OR block_count BETWEEN 6 AND 14
          OR distinct_dst_ports BETWEEN 8 AND 14 THEN 'WATCH'
        ELSE 'NORMAL'
    END AS risk_level
FROM ip_summary;

-- Compare sets: return source IPs from the report that are absent from the allowlist
-- Grain: 1 row = 1 source IP present in source_activity_report but not in allowlist
WITH allowlist(src_ip) AS (
    VALUES
        ('10.0.0.14'),
        ('10.0.0.15'),
        ('10.0.0.20'),
        ('10.0.0.25'),
        ('10.0.1.10')
)
SELECT src_ip
FROM source_activity_report
EXCEPT
SELECT src_ip
FROM allowlist
ORDER BY src_ip;

-- Sample output (window: 2026-09-18T10:00:00 to 2026-09-18T10:30:00):
-- src_ip         | total_events | auth_failure_count | block_count | distinct_dst_ports | risk_level
-- ---------------+--------------+--------------------+-------------+--------------------+------------
-- 203.0.113.23   | 10           | 10                 | 10          | 1                  | INVESTIGATE
-- 198.51.100.66  | 26           | 0                  | 26          | 26                 | INVESTIGATE
-- 10.0.0.15      | 42           | 0                  | 10          | 7                  | WATCH
-- 10.0.0.20      | 43           | 0                  | 7           | 7                  | WATCH
-- 10.0.0.14      | 27           | 0                  | 4           | 7                  | NORMAL
-- 198.51.100.8   | 27           | 0                  | 3           | 7                  | NORMAL
--
-- Classification rules explanation:
-- * INVESTIGATE: auth_failure_count >= 5, block_count >= 15, or distinct_dst_ports >= 15
--   (captures concentrated authentication failures such as 203.0.113.23 and broad port scans/blocks such as 198.51.100.66).
-- * WATCH: auth_failure_count between 1 and 4, block_count between 6 and 14, or distinct_dst_ports between 8 and 14
--   (captures moderate blocks or elevated port spread without crossing critical thresholds).
-- * NORMAL: all remaining sources below the WATCH and INVESTIGATE thresholds.
