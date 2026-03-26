#!/usr/bin/env python3
"""
KOS Task Manager Service
Manages TaskPacket lifecycle in PostgreSQL.
"""

import json
import uuid
import hashlib
from datetime import datetime, timezone
from typing import Dict, Any, Optional, List
from dataclasses import dataclass, field, asdict
from enum import Enum

class TaskStatus(Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    STALLED = "stalled"

@dataclass
class TaskPacket:
    """KOS TaskPacket - core task unit"""
    task_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    parent_task_id: Optional[str] = None
    idempotency_key: str = ""
    
    # Routing
    source_agent_role: Optional[str] = None
    target_agent_role: str = ""
    target_department: str = "engineering"
    priority: int = 3  # 1=critical, 3=normal, 5=low
    
    # Content
    task_type: str = ""
    instruction: str = ""
    context_refs: List[Dict] = field(default_factory=list)
    
    # Economy (monitoring only, no limits)
    token_budget: int = 0
    token_used: int = 0
    cost_usd: float = 0.0
    
    # Lifecycle
    status: TaskStatus = TaskStatus.PENDING
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
    deadline: Optional[str] = None
    
    # Output
    expected_artifact_type: Optional[str] = None
    artifact_id: Optional[str] = None
    quality_score: Optional[float] = None
    
    # Retry
    retry_count: int = 0
    
    # OpenClaw integration
    openclaw_session_id: Optional[str] = None
    openclaw_subagent_id: Optional[str] = None
    
    def generate_idempotency_key(self) -> str:
        """Generate idempotency key from task content"""
        content = f"{self.task_type}:{self.instruction}:{self.created_at[:10]}"
        return hashlib.sha256(content.encode()).hexdigest()[:32]
    
    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        d['status'] = self.status.value
        return d
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'TaskPacket':
        data['status'] = TaskStatus(data.get('status', 'pending'))
        return cls(**data)

class TaskManager:
    """Manages TaskPacket lifecycle"""
    
    def __init__(self, db_config: Dict[str, Any]):
        self.db_config = db_config
    
    def create_task(
        self,
        target_agent_role: str,
        task_type: str,
        instruction: str,
        priority: int = 3,
        parent_task_id: Optional[str] = None,
        source_agent_role: Optional[str] = None
    ) -> TaskPacket:
        """Create a new TaskPacket"""
        task = TaskPacket(
            target_agent_role=target_agent_role,
            task_type=task_type,
            instruction=instruction,
            priority=priority,
            parent_task_id=parent_task_id,
            source_agent_role=source_agent_role
        )
        task.idempotency_key = task.generate_idempotency_key()
        return task
    
    def start_task(self, task: TaskPacket) -> TaskPacket:
        """Mark task as running"""
        task.status = TaskStatus.RUNNING
        task.started_at = datetime.now(timezone.utc).isoformat()
        return task
    
    def complete_task(
        self, 
        task: TaskPacket, 
        artifact_id: Optional[str] = None,
        quality_score: Optional[float] = None
    ) -> TaskPacket:
        """Mark task as completed"""
        task.status = TaskStatus.COMPLETED
        task.completed_at = datetime.now(timezone.utc).isoformat()
        task.artifact_id = artifact_id
        task.quality_score = quality_score
        return task
    
    def fail_task(self, task: TaskPacket, increment_retry: bool = True) -> TaskPacket:
        """Mark task as failed"""
        task.status = TaskStatus.FAILED
        if increment_retry:
            task.retry_count += 1
        return task
    
    def should_retry(self, task: TaskPacket, max_retries: int = 2) -> bool:
        """Check if task should be retried"""
        return task.retry_count < max_retries

# Test
if __name__ == "__main__":
    manager = TaskManager({})
    task = manager.create_task(
        target_agent_role="backend_developer",
        task_type="backend_feature",
        instruction="Add POST /api/products endpoint"
    )
    print(json.dumps(task.to_dict(), indent=2))
