-- ============================================================================
-- DATA QUALITY DATABASE SCHEMA
-- Purpose: Store cleaned news events data and DQ metrics for monitoring
-- ============================================================================

-- Drop existing tables if they exist
DROP TABLE IF EXISTS dq_metric_history CASCADE;
DROP TABLE IF EXISTS dq_issues_log CASCADE;
DROP TABLE IF EXISTS dq_alerts CASCADE;
DROP TABLE IF EXISTS news_events CASCADE;

-- ============================================================================
-- 1. MAIN DATA TABLE: News Events
-- ============================================================================

CREATE TABLE news_events (
    -- Primary Key
    event_id SERIAL PRIMARY KEY,
    
    -- Source Data (adjust columns based on your actual CSV structure)
    -- These are placeholder columns - adjust to match your actual data
    data_id VARCHAR(255),
    data_type VARCHAR(100),
    data_attributes_text TEXT,
    data_attributes_created_at TIMESTAMP,
    data_attributes_updated_at TIMESTAMP,
    
    -- Common fields that might exist
    title VARCHAR(500),
    description TEXT,
    source VARCHAR(255),
    url TEXT,
    published_date TIMESTAMP,
    category VARCHAR(100),
    
    -- Data Quality Metadata
    data_quality_score DECIMAL(5,2), -- 0-100 score
    is_duplicate BOOLEAN DEFAULT FALSE,
    has_missing_fields BOOLEAN DEFAULT FALSE,
    validation_status VARCHAR(50) DEFAULT 'valid', -- valid, invalid, needs_review
    
    -- Audit fields
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    processed_at TIMESTAMP,
    
    -- Indexes for performance
    CONSTRAINT unique_data_id UNIQUE (data_id)
);

-- Indexes for common queries
CREATE INDEX idx_news_events_published_date ON news_events(published_date);
CREATE INDEX idx_news_events_category ON news_events(category);
CREATE INDEX idx_news_events_validation_status ON news_events(validation_status);
CREATE INDEX idx_news_events_created_at ON news_events(created_at);

-- ============================================================================
-- 2. DATA QUALITY METRICS TABLE
-- ============================================================================

CREATE TABLE dq_metric_history (
    metric_id SERIAL PRIMARY KEY,
    
    -- Metric Details
    metric_name VARCHAR(100) NOT NULL, -- completeness, uniqueness, validity, etc.
    dimension VARCHAR(50) NOT NULL, -- completeness, accuracy, consistency, etc.
    
    -- Metric Values
    metric_value DECIMAL(10,2) NOT NULL,
    metric_percentage DECIMAL(5,2),
    
    -- Context
    column_name VARCHAR(255),
    table_name VARCHAR(100) DEFAULT 'news_events',
    
    -- Thresholds
    threshold_value DECIMAL(10,2),
    threshold_status VARCHAR(20), -- pass, warning, fail
    
    -- Additional Info
    total_records INTEGER,
    affected_records INTEGER,
    notes TEXT,
    
    -- Timestamps
    measured_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    measurement_date DATE DEFAULT CURRENT_DATE,
    
    -- Indexes
    INDEX idx_dq_metrics_name (metric_name),
    INDEX idx_dq_metrics_dimension (dimension),
    INDEX idx_dq_metrics_date (measurement_date),
    INDEX idx_dq_metrics_status (threshold_status)
);

-- ============================================================================
-- 3. DATA QUALITY ISSUES LOG
-- ============================================================================

CREATE TABLE dq_issues_log (
    issue_id SERIAL PRIMARY KEY,
    
    -- Issue Details
    issue_type VARCHAR(100) NOT NULL, -- duplicate, missing_value, invalid_format, etc.
    severity VARCHAR(20) NOT NULL, -- critical, high, medium, low
    dimension VARCHAR(50) NOT NULL,
    
    -- Location
    table_name VARCHAR(100),
    column_name VARCHAR(255),
    record_id INTEGER,
    
    -- Issue Description
    description TEXT NOT NULL,
    example_value TEXT,
    expected_value TEXT,
    
    -- Status
    status VARCHAR(50) DEFAULT 'open', -- open, in_progress, resolved, ignored
    resolution_notes TEXT,
    
    -- Counts
    occurrence_count INTEGER DEFAULT 1,
    
    -- Timestamps
    detected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    resolved_at TIMESTAMP,
    last_seen_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    -- Indexes
    INDEX idx_dq_issues_type (issue_type),
    INDEX idx_dq_issues_severity (severity),
    INDEX idx_dq_issues_status (status),
    INDEX idx_dq_issues_detected (detected_at),
    INDEX idx_dq_issues_column (column_name)
);

-- ============================================================================
-- 4. DATA QUALITY ALERTS
-- ============================================================================

CREATE TABLE dq_alerts (
    alert_id SERIAL PRIMARY KEY,
    
    -- Alert Details
    alert_type VARCHAR(100) NOT NULL,
    alert_name VARCHAR(255) NOT NULL,
    severity VARCHAR(20) NOT NULL, -- critical, warning, info
    
    -- Trigger Conditions
    metric_name VARCHAR(100),
    threshold_value DECIMAL(10,2),
    actual_value DECIMAL(10,2),
    
    -- Alert Message
    message TEXT NOT NULL,
    details JSONB,
    
    -- Status
    status VARCHAR(50) DEFAULT 'active', -- active, acknowledged, resolved
    acknowledged_by VARCHAR(100),
    acknowledged_at TIMESTAMP,
    
    -- Timestamps
    triggered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    resolved_at TIMESTAMP,
    
    -- Indexes
    INDEX idx_dq_alerts_type (alert_type),
    INDEX idx_dq_alerts_severity (severity),
    INDEX idx_dq_alerts_status (status),
    INDEX idx_dq_alerts_triggered (triggered_at)
);

-- ============================================================================
-- 5. DATA QUALITY RULES TABLE (for monitoring)
-- ============================================================================

CREATE TABLE dq_rules (
    rule_id SERIAL PRIMARY KEY,
    
    -- Rule Definition
    rule_name VARCHAR(255) NOT NULL UNIQUE,
    rule_description TEXT,
    dimension VARCHAR(50) NOT NULL,
    
    -- Rule Logic
    table_name VARCHAR(100) NOT NULL,
    column_name VARCHAR(255),
    rule_type VARCHAR(50) NOT NULL, -- threshold, pattern, custom_sql
    rule_query TEXT, -- SQL query for custom rules
    
    -- Thresholds
    warning_threshold DECIMAL(10,2),
    critical_threshold DECIMAL(10,2),
    
    -- Status
    is_active BOOLEAN DEFAULT TRUE,
    
    -- Schedule
    check_frequency VARCHAR(50), -- hourly, daily, weekly
    last_checked_at TIMESTAMP,
    next_check_at TIMESTAMP,
    
    -- Audit
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    created_by VARCHAR(100),
    
    -- Indexes
    INDEX idx_dq_rules_active (is_active),
    INDEX idx_dq_rules_dimension (dimension),
    INDEX idx_dq_rules_next_check (next_check_at)
);

-- ============================================================================
-- 6. VIEWS FOR EASY QUERYING
-- ============================================================================

-- View: Latest DQ Metrics Summary
CREATE OR REPLACE VIEW v_latest_dq_metrics AS
SELECT 
    dimension,
    metric_name,
    AVG(metric_value) as avg_value,
    AVG(metric_percentage) as avg_percentage,
    MIN(metric_value) as min_value,
    MAX(metric_value) as max_value,
    COUNT(*) as measurement_count,
    MAX(measured_at) as last_measured
FROM dq_metric_history
WHERE measurement_date >= CURRENT_DATE - INTERVAL '30 days'
GROUP BY dimension, metric_name
ORDER BY dimension, metric_name;

-- View: Open Issues Summary
CREATE OR REPLACE VIEW v_open_issues_summary AS
SELECT 
    dimension,
    issue_type,
    severity,
    COUNT(*) as issue_count,
    SUM(occurrence_count) as total_occurrences,
    MIN(detected_at) as first_detected,
    MAX(last_seen_at) as last_seen
FROM dq_issues_log
WHERE status IN ('open', 'in_progress')
GROUP BY dimension, issue_type, severity
ORDER BY severity DESC, issue_count DESC;

-- View: Daily DQ Trends
CREATE OR REPLACE VIEW v_daily_dq_trends AS
SELECT 
    measurement_date,
    dimension,
    AVG(metric_percentage) as avg_quality_score,
    COUNT(DISTINCT metric_name) as metrics_measured,
    SUM(CASE WHEN threshold_status = 'fail' THEN 1 ELSE 0 END) as failed_checks
FROM dq_metric_history
WHERE measurement_date >= CURRENT_DATE - INTERVAL '90 days'
GROUP BY measurement_date, dimension
ORDER BY measurement_date DESC, dimension;

-- View: Active Alerts
CREATE OR REPLACE VIEW v_active_alerts AS
SELECT 
    alert_type,
    severity,
    alert_name,
    message,
    actual_value,
    threshold_value,
    triggered_at,
    EXTRACT(EPOCH FROM (CURRENT_TIMESTAMP - triggered_at))/3600 as hours_since_trigger
FROM dq_alerts
WHERE status = 'active'
ORDER BY severity DESC, triggered_at DESC;

-- ============================================================================
-- 7. STORED PROCEDURES FOR DQ OPERATIONS
-- ============================================================================

-- Procedure: Log DQ Metric
CREATE OR REPLACE FUNCTION log_dq_metric(
    p_metric_name VARCHAR(100),
    p_dimension VARCHAR(50),
    p_metric_value DECIMAL(10,2),
    p_column_name VARCHAR(255) DEFAULT NULL,
    p_total_records INTEGER DEFAULT NULL,
    p_affected_records INTEGER DEFAULT NULL,
    p_threshold DECIMAL(10,2) DEFAULT NULL
) RETURNS INTEGER AS $$
DECLARE
    v_metric_id INTEGER;
    v_status VARCHAR(20);
    v_percentage DECIMAL(5,2);
BEGIN
    -- Calculate percentage if applicable
    IF p_total_records IS NOT NULL AND p_total_records > 0 THEN
        v_percentage := (p_metric_value / p_total_records) * 100;
    END IF;
    
    -- Determine threshold status
    IF p_threshold IS NOT NULL THEN
        IF p_metric_value < p_threshold * 0.8 THEN
            v_status := 'fail';
        ELSIF p_metric_value < p_threshold THEN
            v_status := 'warning';
        ELSE
            v_status := 'pass';
        END IF;
    END IF;
    
    -- Insert metric
    INSERT INTO dq_metric_history (
        metric_name, dimension, metric_value, metric_percentage,
        column_name, total_records, affected_records,
        threshold_value, threshold_status
    ) VALUES (
        p_metric_name, p_dimension, p_metric_value, v_percentage,
        p_column_name, p_total_records, p_affected_records,
        p_threshold, v_status
    ) RETURNING metric_id INTO v_metric_id;
    
    RETURN v_metric_id;
END;
$$ LANGUAGE plpgsql;

-- Procedure: Log DQ Issue
CREATE OR REPLACE FUNCTION log_dq_issue(
    p_issue_type VARCHAR(100),
    p_severity VARCHAR(20),
    p_dimension VARCHAR(50),
    p_column_name VARCHAR(255),
    p_description TEXT,
    p_occurrence_count INTEGER DEFAULT 1
) RETURNS INTEGER AS $$
DECLARE
    v_issue_id INTEGER;
BEGIN
    INSERT INTO dq_issues_log (
        issue_type, severity, dimension, column_name,
        description, occurrence_count
    ) VALUES (
        p_issue_type, p_severity, p_dimension, p_column_name,
        p_description, p_occurrence_count
    ) RETURNING issue_id INTO v_issue_id;
    
    RETURN v_issue_id;
END;
$$ LANGUAGE plpgsql;

-- ============================================================================
-- 8. SAMPLE DQ RULES INSERTION
-- ============================================================================

-- Insert default DQ rules
INSERT INTO dq_rules (rule_name, rule_description, dimension, table_name, column_name, rule_type, warning_threshold, critical_threshold, check_frequency) VALUES
('completeness_check', 'Check overall data completeness', 'completeness', 'news_events', NULL, 'threshold', 95.0, 90.0, 'daily'),
('duplicate_check', 'Check for duplicate records', 'uniqueness', 'news_events', 'data_id', 'threshold', 1.0, 5.0, 'daily'),
('missing_title', 'Check for missing titles', 'completeness', 'news_events', 'title', 'threshold', 98.0, 95.0, 'daily'),
('missing_date', 'Check for missing publication dates', 'completeness', 'news_events', 'published_date', 'threshold', 95.0, 90.0, 'daily'),
('invalid_url', 'Check for invalid URL formats', 'validity', 'news_events', 'url', 'threshold', 2.0, 5.0, 'daily');

-- ============================================================================
-- GRANT PERMISSIONS (adjust as needed)
-- ============================================================================

-- Grant permissions to application user
-- GRANT SELECT, INSERT, UPDATE ON ALL TABLES IN SCHEMA public TO app_user;
-- GRANT EXECUTE ON ALL FUNCTIONS IN SCHEMA public TO app_user;

-- ============================================================================
-- END OF SCHEMA
-- ============================================================================