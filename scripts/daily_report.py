#!/usr/bin/env python3
"""
KOS Daily Report Service
Generates and sends daily summary to Telegram.
Run via cron at 23:00 UTC.
"""

import json
import subprocess
from datetime import datetime, timezone

def get_daily_stats() -> dict:
    """Get daily statistics from PostgreSQL"""
    # In production, query PostgreSQL
    # For now, return stub data
    return {
        "tasks_completed": 0,
        "tasks_failed": 0,
        "total_cost_usd": 0.0,
        "avg_quality_score": 0.0,
        "stalls_detected": 0
    }

def send_telegram_message(message: str):
    """Send message via Telegram"""
    bot_token = "8446288127:AAG_NPZlOqKJ4pvVyS_ALYj8s-fVfvdpzh8"
    chat_id = "6774746692"
    
    subprocess.run([
        "curl", "-s", "-X", "POST",
        f"https://api.telegram.org/bot{bot_token}/sendMessage",
        "-d", f"chat_id={chat_id}",
        "-d", f"text={message}",
        "-d", "parse_mode=HTML"
    ], capture_output=True)

def generate_report():
    """Generate and send daily report"""
    stats = get_daily_stats()
    date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    
    report = f"""📊 <b>KOS Daily Report - {date}</b>

<b>Tasks:</b>
• Completed: {stats['tasks_completed']}
• Failed: {stats['tasks_failed']}

<b>Quality:</b>
• Avg Score: {stats['avg_quality_score']:.2f}

<b>Cost:</b>
• Total: ${stats['total_cost_usd']:.2f}

<b>Alerts:</b>
• Stalls: {stats['stalls_detected']}
"""
    
    send_telegram_message(report)
    print(f"Daily report sent for {date}")

if __name__ == "__main__":
    generate_report()
