#!/usr/bin/env python3
"""
KOS Critic Service
Evaluates artifact quality and returns structured scores.
"""

import json
from typing import Dict, Any, Optional
from dataclasses import dataclass
from enum import Enum

class CriticDecision(Enum):
    PASS = "PASS"          # quality_score >= 0.75
    RETRY = "RETRY"        # 0.50 <= quality_score < 0.75
    FAIL = "FAIL"          # quality_score < 0.50

@dataclass
class CriticResult:
    quality_score: float
    completeness: float
    decision: CriticDecision
    accuracy_concerns: list
    improvement_suggestions: list
    retry_guidance: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "quality_score": self.quality_score,
            "completeness": self.completeness,
            "decision": self.decision.value,
            "accuracy_concerns": self.accuracy_concerns,
            "improvement_suggestions": self.improvement_suggestions,
            "retry_guidance": self.retry_guidance
        }

def evaluate_artifact(
    instruction: str,
    artifact_content: str,
    expected_type: str,
    max_content_length: int = 5000
) -> CriticResult:
    """
    Evaluate artifact quality.
    In full implementation, this calls LLM.
    For now, returns stub for testing.
    """
    # Truncate large artifacts
    content = artifact_content[:max_content_length]
    
    # Basic validation checks
    has_content = len(content.strip()) > 0
    has_structure = any(marker in content for marker in ['#', 'def ', 'class ', '{', 'function'])
    
    # Calculate basic score
    if not has_content:
        return CriticResult(
            quality_score=0.0,
            completeness=0.0,
            decision=CriticDecision.FAIL,
            accuracy_concerns=["Empty artifact"],
            improvement_suggestions=["Provide actual content"],
            retry_guidance="Artifact was empty. Please generate content."
        )
    
    # Stub scores for testing (real implementation uses LLM)
    quality_score = 0.8 if has_structure else 0.6
    completeness = 0.85 if len(content) > 100 else 0.5
    
    # Decision based on score
    if quality_score >= 0.75:
        decision = CriticDecision.PASS
    elif quality_score >= 0.50:
        decision = CriticDecision.RETRY
    else:
        decision = CriticDecision.FAIL
    
    return CriticResult(
        quality_score=quality_score,
        completeness=completeness,
        decision=decision,
        accuracy_concerns=[],
        improvement_suggestions=[],
        retry_guidance=None if decision == CriticDecision.PASS else "Improve structure and completeness"
    )

# Test
if __name__ == "__main__":
    result = evaluate_artifact(
        instruction="Create a hello world function",
        artifact_content="def hello():\n    return 'Hello, World!'",
        expected_type="code"
    )
    print(json.dumps(result.to_dict(), indent=2))
