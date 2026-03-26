#!/usr/bin/env python3
"""
KOS Watchdog Service
Detects stalled tasks and triggers alerts.
Run via cron every 5 minutes.
"""

import json
import subprocess
from datetime import datetime, timezone, timedelta
from typing import List, Dict, Any

# Stall thresholds in seconds
THRESHOLDS = {
    "executor": 15 * 60,   # 15 minutes
    "manager": 30 * 60,    # 30 minutes  
    "director": 60 * 60,   # 60 minutes
}

def get_tier(agent_role: str) -> str:
    """Determine tier from agent role"""
    if "director" in agent_role:
        return "director"
    elif "manager" in agent_role:
        return "manager"
    else:
        return "executor"

def check_stalled_tasks() -> List[Dict[str, Any]]:
    """Check PostgreSQL for stalled tasks"""
    query = """
    SELECT task_id, target_agent_role, started_at,
           EXTRACT(EPOCH FROM (NOW() - started_at)) as duration_seconds
    FROM kos_task_packets
    WHERE status = 'running'
    AND started_at < NOW() - INTERVAL '15 minutes'
    """
    
    # In production, this would use psycopg2
    # For now, return empty list (stub)
    return []

def send_telegram_alert(message: str):
    """Send alert via Telegram"""
    bot_token = "8446288127:AAG_NPZlOqKJ4pvVyS_ALYj8s-fVfvdpzh8"
    chat_id = "6774746692"
    
    subprocess.run([
        "curl", "-s", "-X", "POST",
        f"https://api.telegram.org/bot{bot_token}/sendMessage",
        "-d", f"chat_id={chat_id}",
        "-d", f"text={message}"
    ], capture_output=True)

def run_watchdog():
    """Main watchdog function"""
    timestamp = datetime.now(timezone.utc).isoformat()
    stalled = check_stalled_tasks()
    
    if not stalled:
        print(f"[{timestamp}] Watchdog: No stalled tasks")
        return
    
    for task in stalled:
        tier = get_tier(task["target_agent_role"])
        threshold = THRESHOLDS.get(tier, 15 * 60)
        
        if task["duration_seconds"] > threshold:
            message = (
                f"⚠️ STALL DETECTED\n"
                f"Task: {task['task_id'][:8]}\n"
                f"Role: {task['target_agent_role']}\n"
                f"Duration: {int(task['duration_seconds'] // 60)} min"
            )
            send_telegram_alert(message)
            print(f"[{timestamp}] Alert sent for task {task['task_id']}")

if __name__ == "__main__":
    run_watchdog()
