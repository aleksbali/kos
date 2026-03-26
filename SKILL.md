# KOS — Engineering Department Orchestrator

## Description
KOS orchestrates engineering tasks by routing them to the Engineering Director, 
who decomposes them into manager-level subtasks. KOS is the entry point for all 
engineering work.

## Triggers
- User requests engineering task
- Keywords: "build", "develop", "fix", "deploy", "review", "audit", "code", "feature"
- Explicit "KOS" or "engineering" mention
- Task types: backend_feature, bug_fix, code_review, security_audit, deployment_prep

## Behavior
1. Receive engineering task from user
2. Create TaskPacket in PostgreSQL
3. Spawn Engineering Director subagent with task
4. Monitor completion
5. Report results to user

## Configuration
- Config path: /opt/kos/config.json
- Database: PostgreSQL kos_db
- Redis: localhost:6379

## Tools Required
- sessions_spawn (for Director)
- exec (for database operations)
- Read/Write (for artifacts)

## Output
Returns task result or escalation notification to user.
