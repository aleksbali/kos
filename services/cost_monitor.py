#!/usr/bin/env python3
"""
KOS Cost Monitor Service
Tracks token usage and costs for observability (NO LIMITS).
"""

import json
from datetime import datetime, timezone
from typing import Dict, Any, Optional
from dataclasses import dataclass

@dataclass
class UsageRecord:
    """Single LLM usage record"""
    task_id: str
    agent_role: str
    model: str
    tokens_in: int
    tokens_out: int
    cost_usd: float
    timestamp: str
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "task_id": self.task_id,
            "agent_role": self.agent_role,
            "model": self.model,
            "tokens_in": self.tokens_in,
            "tokens_out": self.tokens_out,
            "cost_usd": self.cost_usd,
            "timestamp": self.timestamp
        }

class CostMonitor:
    """
    Tracks costs for observability.
    NOTE: No budget limits enforced per project requirements.
    """
    
    # Pricing per 1M tokens (for reference)
    PRICING = {
        "claude-sonnet-4-20250514": {"input": 3.0, "output": 15.0},
        "claude-3-haiku-20240307": {"input": 0.25, "output": 1.25},
        "claude-opus-4-6": {"input": 15.0, "output": 75.0}
    }
    
    def __init__(self, redis_client=None):
        self.redis = redis_client
        self.daily_total = 0.0
        self.records: list = []
    
    def calculate_cost(self, model: str, tokens_in: int, tokens_out: int) -> float:
        """Calculate cost for a single call"""
        pricing = self.PRICING.get(model, {"input": 3.0, "output": 15.0})
        cost = (tokens_in * pricing["input"] + tokens_out * pricing["output"]) / 1_000_000
        return round(cost, 6)
    
    def record_usage(
        self,
        task_id: str,
        agent_role: str,
        model: str,
        tokens_in: int,
        tokens_out: int
    ) -> UsageRecord:
        """Record LLM usage (observability only, no limits)"""
        cost = self.calculate_cost(model, tokens_in, tokens_out)
        
        record = UsageRecord(
            task_id=task_id,
            agent_role=agent_role,
            model=model,
            tokens_in=tokens_in,
            tokens_out=tokens_out,
            cost_usd=cost,
            timestamp=datetime.now(timezone.utc).isoformat()
        )
        
        self.daily_total += cost
        self.records.append(record)
        
        # Store in Redis if available
        if self.redis:
            self.redis.incrbyfloat("kos:metrics:daily_cost", cost)
            self.redis.incr("kos:metrics:daily_calls")
        
        return record
    
    def get_daily_summary(self) -> Dict[str, Any]:
        """Get daily usage summary"""
        return {
            "total_cost_usd": self.daily_total,
            "total_calls": len(self.records),
            "records": [r.to_dict() for r in self.records[-10:]]  # Last 10
        }

# Test
if __name__ == "__main__":
    monitor = CostMonitor()
    record = monitor.record_usage(
        task_id="test-123",
        agent_role="engineering_director",
        model="claude-sonnet-4-20250514",
        tokens_in=1000,
        tokens_out=500
    )
    print(json.dumps(record.to_dict(), indent=2))
    print(f"Daily total: ${monitor.daily_total:.6f}")
