-- KOS Database Setup
CREATE DATABASE kos_db;
\c kos_db

CREATE TABLE kos_task_packets (
    task_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    idempotency_key VARCHAR(64) UNIQUE,
    target_agent_role VARCHAR(64) NOT NULL,
    task_type VARCHAR(64) NOT NULL,
    instruction TEXT NOT NULL,
    priority INTEGER DEFAULT 3,
    status VARCHAR(32) DEFAULT 'pending',
    quality_score FLOAT,
    retry_count INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT NOW(),
    started_at TIMESTAMP,
    completed_at TIMESTAMP
);

CREATE TABLE kos_decision_logs (
    log_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    task_id UUID REFERENCES kos_task_packets(task_id),
    agent_role VARCHAR(64) NOT NULL,
    decision_type VARCHAR(32) NOT NULL,
    model_used VARCHAR(64),
    tokens_in INTEGER DEFAULT 0,
    tokens_out INTEGER DEFAULT 0,
    cost_usd FLOAT DEFAULT 0,
    outcome TEXT,
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE kos_artifacts (
    artifact_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    task_id UUID REFERENCES kos_task_packets(task_id),
    artifact_type VARCHAR(32),
    content TEXT,
    file_path VARCHAR(512),
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE kos_metrics (
    metric_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    metric_name VARCHAR(64) NOT NULL,
    metric_value FLOAT NOT NULL,
    labels JSONB,
    recorded_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE kos_agent_states (
    agent_role VARCHAR(64) PRIMARY KEY,
    state JSONB,
    updated_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX idx_tasks_status ON kos_task_packets(status);
CREATE INDEX idx_tasks_created ON kos_task_packets(created_at);
CREATE INDEX idx_decisions_task ON kos_decision_logs(task_id);
