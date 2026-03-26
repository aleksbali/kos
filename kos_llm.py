#!/usr/bin/env python3
"""
KOS with Real LLM Integration
Full pipeline using OpenClaw for LLM calls
"""

import json
import sys
import hashlib
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, '/opt/kos/services')
from task_manager import TaskManager, TaskStatus
from critic import evaluate_artifact, CriticDecision
from cost_monitor import CostMonitor
from db_service import DatabaseService
from openclaw_llm import OpenClawLLM

class KOSLLM:
    def __init__(self):
        self.db = DatabaseService()
        self.llm = OpenClawLLM()
        self.task_manager = TaskManager({})
        self.cost_monitor = CostMonitor()
        self.logs_dir = Path("/opt/kos/logs")
        self.artifacts_dir = Path("/opt/kos/artifacts/engineering")
        self.skills_dir = Path("/opt/kos")
    
    def log(self, message: str):
        timestamp = datetime.now(timezone.utc).isoformat()
        log_line = f"[{timestamp}] {message}"
        print(log_line)
        with open(self.logs_dir / "kos_llm.log", "a") as f:
            f.write(log_line + "\n")
    
    def load_skill(self, role: str) -> str:
        """Load SKILL.md for a role"""
        role_paths = {
            'engineering_director': self.skills_dir / 'director' / 'SKILL.md',
            'platform_engineering_manager': self.skills_dir / 'managers' / 'platform' / 'SKILL.md',
            'product_engineering_manager': self.skills_dir / 'managers' / 'product' / 'SKILL.md',
            'qa_security_manager': self.skills_dir / 'managers' / 'qa-security' / 'SKILL.md',
            'backend_developer': self.skills_dir / 'executors' / 'backend-developer' / 'SKILL.md',
            'frontend_developer': self.skills_dir / 'executors' / 'frontend-developer' / 'SKILL.md',
        }
        
        path = role_paths.get(role, self.skills_dir / 'SKILL.md')
        if path.exists():
            return path.read_text()
        return f"You are a {role} in the KOS Engineering Department."
    
    def process_with_llm(self, instruction: str, task_type: str = "backend_feature") -> dict:
        """Process task using real LLM calls"""
        
        self.log(f"=== NEW LLM TASK: {task_type} ===")
        
        # 1. Create task in DB
        idem_key = hashlib.sha256(f"{task_type}:{instruction}:{datetime.now().date()}".encode()).hexdigest()[:32]
        task_id = self.db.insert_task({
            'idempotency_key': idem_key,
            'target_agent_role': 'engineering_director',
            'task_type': task_type,
            'instruction': instruction,
            'status': 'pending'
        }).strip().split()[0]
        
        self.log(f"Task {task_id[:8]} created")
        
        # 2. Director decomposition
        director_prompt = self.load_skill('engineering_director')
        director_response = self.llm.call_llm(
            system_prompt=director_prompt[:1000],
            user_prompt=f"Decompose this task: {instruction}\nTask type: {task_type}"
        )
        
        manager = self.route_to_manager(task_type)
        self.log(f"Director → {manager}")
        
        # Log decision
        self.db.log_decision(
            task_id=task_id,
            agent_role='engineering_director',
            decision_type='decompose',
            outcome=f'Routed to {manager}'
        )
        
        # 3. Executor generates artifact
        executor = self.get_executor_for_task(task_type)
        executor_prompt = self.load_skill(executor)
        
        self.log(f"Executor: {executor}")
        
        artifact = self.llm.call_llm(
            system_prompt=executor_prompt[:1000],
            user_prompt=f"Generate code for: {instruction}"
        )
        
        # 4. Save artifact
        artifact_dir = self.artifacts_dir / task_id[:8]
        artifact_dir.mkdir(parents=True, exist_ok=True)
        artifact_path = artifact_dir / "output.py"
        artifact_path.write_text(artifact)
        
        self.log(f"Artifact saved: {artifact_path}")
        
        # 5. Critic evaluation
        critic_result = evaluate_artifact(
            instruction=instruction,
            artifact_content=artifact,
            expected_type="code"
        )
        
        self.db.log_decision(
            task_id=task_id,
            agent_role='critic',
            decision_type='evaluate',
            outcome=f"score={critic_result.quality_score}"
        )
        
        self.log(f"Critic: {critic_result.quality_score} - {critic_result.decision.value}")
        
        # 6. Update status
        status = 'completed' if critic_result.decision == CriticDecision.PASS else 'failed'
        self.db.update_task_status(task_id, status, critic_result.quality_score)
        
        self.log(f"Task {task_id[:8]} → {status.upper()}")
        
        return {
            'task_id': task_id,
            'status': status,
            'executor': executor,
            'manager': manager,
            'quality_score': critic_result.quality_score,
            'artifact_path': str(artifact_path),
            'artifact_preview': artifact[:200] + '...' if len(artifact) > 200 else artifact
        }
    
    def route_to_manager(self, task_type: str) -> str:
        if any(x in task_type.lower() for x in ['backend', 'api', 'database', 'deploy']):
            return 'platform_engineering_manager'
        elif any(x in task_type.lower() for x in ['frontend', 'ui', 'docs']):
            return 'product_engineering_manager'
        elif any(x in task_type.lower() for x in ['review', 'security', 'audit']):
            return 'qa_security_manager'
        return 'platform_engineering_manager'
    
    def get_executor_for_task(self, task_type: str) -> str:
        if 'backend' in task_type.lower() or 'api' in task_type.lower():
            return 'backend_developer'
        elif 'frontend' in task_type.lower():
            return 'frontend_developer'
        elif 'security' in task_type.lower():
            return 'security_engineer'
        elif 'review' in task_type.lower():
            return 'senior_developer_reviewer'
        return 'backend_developer'

def main():
    kos = KOSLLM()
    
    print("\n" + "="*60)
    print("KOS LLM INTEGRATION TEST")
    print("="*60 + "\n")
    
    result = kos.process_with_llm(
        instruction="Create a REST API endpoint for managing user profiles with CRUD operations",
        task_type="backend_feature"
    )
    
    print("\n" + "="*60)
    print("RESULT:")
    print(json.dumps(result, indent=2))

if __name__ == "__main__":
    main()
