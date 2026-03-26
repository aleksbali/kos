# KOS - K Operation System v0.1

![Version](https://img.shields.io/badge/version-0.1-blue)
![License](https://img.shields.io/badge/license-MIT-green)
![Python](https://img.shields.io/badge/python-3.10+-yellow)

**AI-powered Engineering Department** — autonomous multi-agent system for software development.

## 🎯 What is KOS?

KOS is a hierarchical AI agent system that automates engineering tasks:
- **1 Director** — decomposes tasks, routes to managers
- **3 Managers** — Platform, Product, QA/Security
- **9 Executors** — Backend, Frontend, DevOps, SRE, Security, etc.
- **Critic** — quality gate for all outputs

## 🏗 Architecture

```
User Request
     ↓
┌─────────────────┐
│ Engineering     │  TIER 1 - Decomposes & routes
│ Director        │
└────────┬────────┘
         │
    ┌────┴────┬────────────┐
    ↓         ↓            ↓
┌───────┐ ┌───────┐ ┌───────────┐
│Platform│ │Product│ │QA/Security│  TIER 2 - Managers
│Manager │ │Manager│ │Manager    │
└───┬───┘ └───┬───┘ └─────┬─────┘
    │         │           │
    ↓         ↓           ↓
┌───────────────────────────────┐
│ Backend, Frontend, DevOps,    │  TIER 3 - Executors
│ SRE, Security, DB, AI, etc.   │
└───────────────┬───────────────┘
                ↓
         ┌──────────┐
         │  Critic  │  Quality Gate
         └──────────┘
                ↓
            Artifact
```

## 🚀 Quick Start

### Prerequisites
- Python 3.10+
- PostgreSQL 15+
- Redis 7+
- OpenClaw (optional, for LLM integration)

### Installation

```bash
# Clone
git clone https://github.com/anthropics/kos.git
cd kos

# Install dependencies
pip install -r requirements.txt

# Setup database
psql -U postgres -f scripts/setup_db.sql

# Configure
cp config.example.json config.json
# Edit config.json with your settings

# Run
python kos_full.py
```

### Telegram Bot

```bash
# Set your bot token in telegram_bot.py
python telegram_bot.py
```

## 📁 Structure

```
kos/
├── SKILL.md              # Main orchestrator skill
├── config.json           # Configuration
├── kos_full.py          # Full integration runner
├── kos_llm.py           # LLM integration
├── telegram_bot.py      # Telegram interface
├── director/            # Engineering Director
├── managers/            # 3 Managers
│   ├── platform/
│   ├── product/
│   └── qa-security/
├── executors/           # 9 Executors
│   ├── backend-developer/
│   ├── frontend-developer/
│   ├── devops-engineer/
│   └── ...
├── services/            # Core services
│   ├── critic.py
│   ├── task_manager.py
│   ├── cost_monitor.py
│   └── db_service.py
└── scripts/             # Utility scripts
    ├── health_check.py
    ├── watchdog.py
    └── daily_report.py
```

## 🔧 Task Types

| Type | Executor | Example |
|------|----------|---------|
| `backend_feature` | Backend Developer | Create REST API endpoint |
| `frontend_feature` | Frontend Developer | Build React component |
| `devops_infrastructure` | DevOps Engineer | Docker Compose setup |
| `security_review` | Security Engineer | Code audit |
| `documentation` | Technical Writer | API documentation |

## 📊 Database Schema

- `kos_task_packets` — Task queue with status tracking
- `kos_decision_logs` — Agent decisions audit trail
- `kos_artifacts` — Generated outputs
- `kos_metrics` — Performance metrics
- `kos_agent_states` — Agent state persistence

## 🤖 Telegram Bot Commands

- `/start` — Initialize bot
- `/cancel` — Cancel current task
- `/status` — Check status

**Flow:**
1. Describe your task
2. Answer clarifying questions
3. Review the plan
4. Confirm to execute

## 📈 Roadmap

- [x] v0.1 — Core MVP with 13 agents
- [ ] v0.2 — Real LLM integration via OpenClaw
- [ ] v0.3 — GitHub integration (auto PR)
- [ ] v0.4 — Multi-project support
- [ ] v1.0 — Production hardening

## 📝 License

MIT License — see [LICENSE](LICENSE)

## 👤 Author

Built with ❤️ by [adva_kos](https://github.com/adva-kos)

---

**KOS** — Your AI Engineering Department
