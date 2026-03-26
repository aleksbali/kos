#!/usr/bin/env python3
"""
KOS Runner - Entry point for KOS Engineering tasks
Integrates with OpenClaw for LLM calls
"""

import json
import sys
import subprocess
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, '/opt/kos/services')
from task_manager import TaskManager, TaskPacket, TaskStatus
from critic import evaluate_artifact, CriticDecision
from cost_monitor import CostMonitor

class KOSRunner:
    def __init__(self):
        self.task_manager = TaskManager({})
        self.cost_monitor = CostMonitor()
        self.logs_dir = Path("/opt/kos/logs")
        self.logs_dir.mkdir(exist_ok=True)
    
    def log(self, message: str):
        timestamp = datetime.now(timezone.utc).isoformat()
        log_line = f"[{timestamp}] {message}"
        print(log_line)
        with open(self.logs_dir / "kos_runner.log", "a") as f:
            f.write(log_line + "\n")
    
    def process_task(self, instruction: str, task_type: str = "engineering") -> dict:
        """Process an engineering task through KOS pipeline"""
        
        # 1. Create task
        task = self.task_manager.create_task(
            target_agent_role="engineering_director",
            task_type=task_type,
            instruction=instruction
        )
        self.log(f"Created task {task.task_id[:8]} - {task_type}")
        
        # 2. Start task
        task = self.task_manager.start_task(task)
        self.log(f"Started task {task.task_id[:8]}")
        
        # 3. Route to appropriate manager based on task type
        manager = self.route_to_manager(task_type)
        self.log(f"Routed to {manager}")
        
        # 4. Simulate executor work (in full impl, this spawns OpenClaw subagent)
        artifact = self.simulate_executor_work(instruction, task_type)
        
        # 5. Critic evaluation
        critic_result = evaluate_artifact(
            instruction=instruction,
            artifact_content=artifact,
            expected_type="code" if "code" in task_type or "feature" in task_type else "document"
        )
        self.log(f"Critic score: {critic_result.quality_score} - {critic_result.decision.value}")
        
        # 6. Complete or retry
        if critic_result.decision == CriticDecision.PASS:
            task = self.task_manager.complete_task(
                task, 
                quality_score=critic_result.quality_score
            )
            self.log(f"Task {task.task_id[:8]} COMPLETED")
        elif critic_result.decision == CriticDecision.RETRY:
            if self.task_manager.should_retry(task):
                task = self.task_manager.fail_task(task)
                self.log(f"Task {task.task_id[:8]} needs RETRY ({task.retry_count}/2)")
            else:
                task.status = TaskStatus.FAILED
                self.log(f"Task {task.task_id[:8]} FAILED after max retries")
        else:
            task.status = TaskStatus.FAILED
            self.log(f"Task {task.task_id[:8]} FAILED - quality too low")
        
        return {
            "task_id": task.task_id,
            "status": task.status.value,
            "quality_score": critic_result.quality_score,
            "decision": critic_result.decision.value,
            "manager": manager
        }
    
    def route_to_manager(self, task_type: str) -> str:
        """Route task to appropriate manager"""
        platform_types = ["backend", "infrastructure", "devops", "database", "deploy"]
        product_types = ["frontend", "ai", "documentation", "ui"]
        qa_types = ["review", "security", "audit", "test"]
        
        task_lower = task_type.lower()
        
        for t in platform_types:
            if t in task_lower:
                return "platform_engineering_manager"
        
        for t in product_types:
            if t in task_lower:
                return "product_engineering_manager"
        
        for t in qa_types:
            if t in task_lower:
                return "qa_security_manager"
        
        return "platform_engineering_manager"  # default
    
    def simulate_executor_work(self, instruction: str, task_type: str) -> str:
        """Simulate executor output (placeholder for real LLM call)"""
        # In full implementation, this calls OpenClaw sessions_spawn
        return f'''
# Generated code for: {instruction}

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional

router = APIRouter()

class RequestModel(BaseModel):
    data: str
    
@router.post("/api/endpoint")
async def handler(request: RequestModel):
    """Auto-generated endpoint"""
    return {{"status": "success", "data": request.data}}
'''

def main():
    runner = KOSRunner()
    
    # Test task
    result = runner.process_task(
        instruction="Add POST /api/products endpoint with validation",
        task_type="backend_feature"
    )
    
    print("\n" + "="*50)
    print("RESULT:")
    print(json.dumps(result, indent=2))

if __name__ == "__main__":
    main()
