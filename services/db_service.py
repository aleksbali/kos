#!/usr/bin/env python3
"""
KOS Database Service
PostgreSQL integration for task persistence
"""

import json
import subprocess
from datetime import datetime, timezone
from typing import Optional, List, Dict, Any

class DatabaseService:
    def __init__(self, database: str = "kos_db"):
        self.database = database
    
    def execute(self, sql: str) -> str:
        """Execute SQL via psql"""
        result = subprocess.run(
            ["su", "-", "postgres", "-c", f"psql -d {self.database} -t -c \"{sql}\""],
            capture_output=True,
            text=True,
            timeout=10
        )
        return result.stdout.strip()
    
    def insert_task(self, task_data: Dict[str, Any]) -> str:
        """Insert task into kos_task_packets"""
        sql = f"""
        INSERT INTO kos_task_packets (
            idempotency_key,
            target_agent_role,
            task_type,
            instruction,
            priority,
            status
        ) VALUES (
            '{task_data.get('idempotency_key', '')}',
            '{task_data.get('target_agent_role', '')}',
            '{task_data.get('task_type', '')}',
            '{task_data.get('instruction', '').replace("'", "''")}',
            {task_data.get('priority', 3)},
            '{task_data.get('status', 'pending')}'
        )
        ON CONFLICT (idempotency_key) DO UPDATE SET status = EXCLUDED.status
        RETURNING task_id;
        """
        result = self.execute(sql); return result.split()[0] if result else ''
    
    def update_task_status(self, task_id: str, status: str, quality_score: float = None) -> None:
        """Update task status"""
        extra = f", quality_score = {quality_score}" if quality_score else ""
        if status == "completed":
            extra += f", completed_at = NOW()"
        elif status == "running":
            extra += f", started_at = NOW()"
        
        sql = f"UPDATE kos_task_packets SET status = '{status}'{extra} WHERE task_id = '{task_id}';"
        self.execute(sql)
    
    def log_decision(self, task_id: str, agent_role: str, decision_type: str, 
                     model: str = None, tokens_in: int = 0, tokens_out: int = 0,
                     cost_usd: float = 0.0, outcome: str = None) -> None:
        """Log decision to kos_decision_logs"""
        sql = f"""
        INSERT INTO kos_decision_logs (
            task_id, agent_role, decision_type, model_used,
            tokens_in, tokens_out, cost_usd, outcome
        ) VALUES (
            '{task_id}', '{agent_role}', '{decision_type}', 
            '{model or ''}', {tokens_in}, {tokens_out}, {cost_usd}, 
            '{(outcome or '').replace("'", "''")}'
        );
        """
        self.execute(sql)
    
    def get_pending_tasks(self) -> List[Dict]:
        """Get pending tasks"""
        sql = "SELECT task_id, target_agent_role, task_type, instruction FROM kos_task_packets WHERE status = 'pending' LIMIT 10;"
        result = self.execute(sql)
        tasks = []
        for line in result.split('\n'):
            if line.strip():
                parts = line.split('|')
                if len(parts) >= 4:
                    tasks.append({
                        'task_id': parts[0].strip(),
                        'target_agent_role': parts[1].strip(),
                        'task_type': parts[2].strip(),
                        'instruction': parts[3].strip()
                    })
        return tasks
    
    def get_stats(self) -> Dict[str, int]:
        """Get task statistics"""
        sql = """
        SELECT status, COUNT(*) 
        FROM kos_task_packets 
        GROUP BY status;
        """
        result = self.execute(sql)
        stats = {}
        for line in result.split('\n'):
            if '|' in line:
                parts = line.split('|')
                status = parts[0].strip()
                count = int(parts[1].strip())
                stats[status] = count
        return stats

# Test
if __name__ == "__main__":
    db = DatabaseService()
    
    # Insert test
    task_id = db.insert_task({
        'idempotency_key': 'db-test-001',
        'target_agent_role': 'engineering_director',
        'task_type': 'test',
        'instruction': 'Database integration test',
        'status': 'pending'
    })
    print(f"Inserted task: {task_id}")
    
    # Get stats
    stats = db.get_stats()
    print(f"Stats: {json.dumps(stats)}")
