#!/bin/bash
set -e

echo "Initializing database..."
psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<-EOSQL
    -- Create extensions
    CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
    
    -- Create schema
    CREATE SCHEMA IF NOT EXISTS nsm;
    
    -- Set default privileges
    ALTER DEFAULT PRIVILEGES IN SCHEMA nsm GRANT ALL PRIVILEGES ON TABLES TO "$POSTGRES_USER";
    ALTER DEFAULT PRIVILEGES IN SCHEMA nsm GRANT ALL PRIVILEGES ON SEQUENCES TO "$POSTGRES_USER";
    
    -- Create tables if they don't exist (Alembic will handle this, but this is a safeguard)
    CREATE TABLE IF NOT EXISTS nsm.alerts (
        id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
        title VARCHAR(255) NOT NULL,
        description TEXT,
        severity VARCHAR(20) NOT NULL,
        status VARCHAR(20) NOT NULL,
        source VARCHAR(100),
        metadata JSONB,
        created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
    );
    
    CREATE TABLE IF NOT EXISTS nsm.network_logs (
        id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
        timestamp TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
        source_ip INET,
        destination_ip INET,
        source_port INTEGER,
        destination_port INTEGER,
        protocol VARCHAR(10),
        bytes_sent BIGINT,
        bytes_received BIGINT,
        duration FLOAT,
        is_threat BOOLEAN DEFAULT FALSE,
        threat_type VARCHAR(50),
        metadata JSONB
    );
    
    -- Create indexes
    CREATE INDEX IF NOT EXISTS idx_alerts_created_at ON nsm.alerts(created_at);
    CREATE INDEX IF NOT EXISTS idx_alerts_severity ON nsm.alerts(severity);
    CREATE INDEX IF NOT EXISTS idx_network_logs_timestamp ON nsm.network_logs(timestamp);
    CREATE INDEX IF NOT EXISTS idx_network_logs_source_ip ON nsm.network_logs(source_ip);
    CREATE INDEX IF NOT EXISTS idx_network_logs_destination_ip ON nsm.network_logs(destination_ip);
    
    -- Create a function to update the updated_at column
    CREATE OR REPLACE FUNCTION update_updated_at_column()
    RETURNS TRIGGER AS $$
    BEGIN
        NEW.updated_at = NOW();
        RETURN NEW;
    END;
    $$ language 'plpgsql';
    
    -- Create triggers for updated_at
    DROP TRIGGER IF EXISTS update_alerts_updated_at ON nsm.alerts;
    CREATE TRIGGER update_alerts_updated_at
    BEFORE UPDATE ON nsm.alerts
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
    
    -- Create a function to notify about new alerts
    CREATE OR REPLACE FUNCTION notify_alert()
    RETURNS TRIGGER AS $$
    BEGIN
        PERFORM pg_notify('new_alert', row_to_json(NEW)::text);
        RETURN NEW;
    END;
    $$ LANGUAGE plpgsql;
    
    -- Create trigger for alert notifications
    DROP TRIGGER IF EXISTS alert_notification ON nsm.alerts;
    CREATE TRIGGER alert_notification
    AFTER INSERT ON nsm.alerts
    FOR EACH ROW EXECUTE FUNCTION notify_alert();
    
    -- Create a view for threat statistics
    CREATE OR REPLACE VIEW nsm.threat_statistics AS
    SELECT 
        DATE_TRUNC('hour', timestamp) AS time_window,
        threat_type,
        COUNT(*) AS count,
        SUM(bytes_sent + bytes_received) AS total_bytes
    FROM nsm.network_logs
    WHERE is_threat = TRUE
    GROUP BY time_window, threat_type
    ORDER BY time_window DESC;
    
    -- Create a view for top talkers
    CREATE OR REPLACE VIEW nsm.top_talkers AS
    SELECT 
        source_ip,
        COUNT(*) AS connection_count,
        SUM(bytes_sent + bytes_received) AS total_bytes
    FROM nsm.network_logs
    GROUP BY source_ip
    ORDER BY total_bytes DESC
    LIMIT 100;
    
    -- Create a view for alert statistics
    CREATE OR REPLACE VIEW nsm.alert_statistics AS
    SELECT 
        DATE_TRUNC('hour', created_at) AS time_window,
        severity,
        COUNT(*) AS count
    FROM nsm.alerts
    GROUP BY time_window, severity
    ORDER BY time_window DESC;
    
    -- Create a materialized view for daily threat summary
    CREATE MATERIALIZED VIEW IF NOT EXISTS nsm.daily_threat_summary AS
    SELECT 
        DATE(timestamp) AS day,
        threat_type,
        COUNT(*) AS count,
        SUM(bytes_sent + bytes_received) AS total_bytes
    FROM nsm.network_logs
    WHERE is_threat = TRUE
    GROUP BY day, threat_type
    ORDER BY day DESC, count DESC
    WITH NO DATA;
    
    -- Create a function to refresh materialized views
    CREATE OR REPLACE FUNCTION refresh_materialized_views()
    RETURNS VOID AS $$
    BEGIN
        REFRESH MATERIALIZED VIEW nsm.daily_threat_summary;
    END;
    $$ LANGUAGE plpgsql;
    
    -- Grant permissions
    GRANT USAGE ON SCHEMA nsm TO "$POSTGRES_USER";
    GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA nsm TO "$POSTGRES_USER";
    GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA nsm TO "$POSTGRES_USER";
    GRANT EXECUTE ON ALL FUNCTIONS IN SCHEMA nsm TO "$POSTGRES_USER";
    
    -- Create a read-only user for reporting
    CREATE USER readonly WITH PASSWORD 'readonly';
    GRANT USAGE ON SCHEMA nsm TO readonly;
    GRANT SELECT ON ALL TABLES IN SCHEMA nsm TO readonly;
    GRANT SELECT ON ALL SEQUENCES IN SCHEMA nsm TO readonly;
    
    -- Set default permissions for future objects
    ALTER DEFAULT PRIVILEGES IN SCHEMA nsm GRANT SELECT ON TABLES TO readonly;
    
    -- Notify that initialization is complete
    NOTIFY nsm, 'Database initialization complete';
EOSQL

echo "Database initialization completed successfully"
