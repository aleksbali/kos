#!/usr/bin/env python3
"""
KOS Health Check Service
Checks all system components and reports status.
"""

import json
import subprocess
import sys
from datetime import datetime, timezone

def check_postgresql() -> bool:
    """Check PostgreSQL connection"""
    try:
        result = subprocess.run(
            ["su", "-", "postgres", "-c", "psql -d kos_db -c 'SELECT 1'"],
            capture_output=True,
            timeout=5
        )
        return result.returncode == 0
    except:
        return False

def check_redis() -> bool:
    """Check Redis connection"""
    try:
        result = subprocess.run(
            ["redis-cli", "-a", "bfce101dabefe82cd32dafcba2c0d0d3afb69f5b1e5109fccbfd51d3c30681d0", "ping"],
            capture_output=True,
            timeout=5
        )
        return b"PONG" in result.stdout
    except:
        return False

def check_openclaw() -> bool:
    """Check OpenClaw status"""
    try:
        result = subprocess.run(
            ["systemctl", "is-active", "openclaw-user3"],
            capture_output=True,
            timeout=5
        )
        return b"active" in result.stdout
    except:
        return False

def run_health_check() -> dict:
    """Run all health checks"""
    timestamp = datetime.now(timezone.utc).isoformat()
    
    checks = {
        "timestamp": timestamp,
        "postgresql": check_postgresql(),
        "redis": check_redis(),
        "openclaw": check_openclaw(),
    }
    
    checks["overall"] = all([
        checks["postgresql"],
        checks["redis"],
        checks["openclaw"]
    ])
    
    return checks

if __name__ == "__main__":
    result = run_health_check()
    print(json.dumps(result, indent=2))
    sys.exit(0 if result["overall"] else 1)
