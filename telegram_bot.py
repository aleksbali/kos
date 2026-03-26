#!/usr/bin/env python3
"""
KOS Telegram Bot with Smart Planning Flow
1. Receive task → Ask clarifying questions
2. Gather requirements → Create plan
3. Show plan → Wait for confirmation
4. After OK → Execute
"""

import json
import asyncio
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Optional
from dataclasses import dataclass, field
from enum import Enum

import aiohttp

# Config
BOT_TOKEN = "8446288127:AAG_NPZlOqKJ4pvVyS_ALYj8s-fVfvdpzh8"
ADMIN_CHAT_ID = 6774746692
API_URL = f"https://api.telegram.org/bot{BOT_TOKEN}"

# Logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s')
log = logging.getLogger("kos-bot")

class ConversationState(Enum):
    IDLE = "idle"
    GATHERING = "gathering"          # Задаём вопросы
    PLANNING = "planning"            # Формируем план
    AWAITING_CONFIRM = "awaiting"    # Ждём подтверждения
    EXECUTING = "executing"          # Выполняем

@dataclass
class UserSession:
    chat_id: int
    state: ConversationState = ConversationState.IDLE
    task_description: str = ""
    answers: Dict[str, str] = field(default_factory=dict)
    plan: str = ""
    questions_asked: int = 0
    
# In-memory sessions (for MVP)
sessions: Dict[int, UserSession] = {}

def get_session(chat_id: int) -> UserSession:
    if chat_id not in sessions:
        sessions[chat_id] = UserSession(chat_id=chat_id)
    return sessions[chat_id]

async def send_message(chat_id: int, text: str, reply_markup: dict = None) -> dict:
    """Send message to Telegram"""
    async with aiohttp.ClientSession() as session:
        payload = {
            "chat_id": chat_id,
            "text": text,
            "parse_mode": "HTML"
        }
        if reply_markup:
            payload["reply_markup"] = json.dumps(reply_markup)
        
        async with session.post(f"{API_URL}/sendMessage", json=payload) as resp:
            return await resp.json()

def generate_clarifying_questions(task: str) -> list:
    """Generate questions based on task type"""
    task_lower = task.lower()
    
    questions = []
    
    # Detect task type and ask relevant questions
    if any(w in task_lower for w in ['api', 'endpoint', 'backend', 'сервер']):
        questions = [
            "Какой HTTP метод? (GET/POST/PUT/DELETE)",
            "Нужна ли авторизация?",
            "Какие данные принимает/возвращает?"
        ]
    elif any(w in task_lower for w in ['frontend', 'ui', 'компонент', 'страница', 'интерфейс']):
        questions = [
            "Для web или mobile?",
            "Какой фреймворк? (React/Vue/plain)",
            "Есть ли макет или референс?"
        ]
    elif any(w in task_lower for w in ['review', 'проверь', 'аудит', 'security']):
        questions = [
            "Где находится код для проверки?",
            "На что обратить внимание? (безопасность/производительность/стиль)"
        ]
    elif any(w in task_lower for w in ['документация', 'docs', 'readme']):
        questions = [
            "Для кого документация? (разработчики/пользователи)",
            "Какой формат? (README/API docs/guide)"
        ]
    else:
        questions = [
            "Какой тип задачи? (код/документация/review/инфраструктура)",
            "Есть ли дополнительные требования?",
            "Какой приоритет? (высокий/средний/низкий)"
        ]
    
    return questions

def generate_plan(session: UserSession) -> str:
    """Generate execution plan based on gathered info"""
    task = session.task_description
    answers = session.answers
    
    # Determine executor
    task_lower = task.lower()
    if any(w in task_lower for w in ['api', 'backend', 'endpoint']):
        executor = "Backend Developer"
        manager = "Platform Engineering Manager"
    elif any(w in task_lower for w in ['frontend', 'ui', 'компонент']):
        executor = "Frontend Developer"
        manager = "Product Engineering Manager"
    elif any(w in task_lower for w in ['review', 'security', 'аудит']):
        executor = "Security Engineer"
        manager = "QA & Security Manager"
    else:
        executor = "Backend Developer"
        manager = "Platform Engineering Manager"
    
    plan = f"""📋 <b>План выполнения</b>

<b>Задача:</b> {task}

<b>Уточнения:</b>
"""
    for q, a in answers.items():
        plan += f"• {a}\n"
    
    plan += f"""
<b>Исполнитель:</b> {executor}
<b>Менеджер:</b> {manager}

<b>Шаги:</b>
1. Director анализирует задачу
2. {manager} планирует выполнение
3. {executor} генерирует код/документ
4. Critic проверяет качество
5. Результат отправляется вам

Подтвердить выполнение?"""
    
    return plan

async def handle_message(message: dict):
    """Handle incoming message"""
    chat_id = message["chat"]["id"]
    text = message.get("text", "")
    
    # Only allow admin for now
    if chat_id != ADMIN_CHAT_ID:
        await send_message(chat_id, "🚫 Бот в режиме тестирования. Доступ ограничен.")
        return
    
    session = get_session(chat_id)
    
    # Commands
    if text.startswith("/"):
        if text == "/start":
            session.state = ConversationState.IDLE
            await send_message(chat_id, 
                "👋 <b>KOS Engineering Bot</b>\n\n"
                "Я помогу с разработкой. Просто опишите задачу, и мы вместе:\n"
                "1. Уточним требования\n"
                "2. Составим план\n"
                "3. Выполним\n\n"
                "Что нужно сделать?"
            )
            return
        elif text == "/cancel":
            session.state = ConversationState.IDLE
            session.task_description = ""
            session.answers = {}
            await send_message(chat_id, "❌ Задача отменена. Начните новую.")
            return
        elif text == "/status":
            await send_message(chat_id, f"📊 Статус: {session.state.value}")
            return
    
    # State machine
    if session.state == ConversationState.IDLE:
        # New task received
        session.task_description = text
        session.answers = {}
        session.questions_asked = 0
        
        questions = generate_clarifying_questions(text)
        if questions:
            session.state = ConversationState.GATHERING
            await send_message(chat_id, 
                f"📝 Понял задачу: <i>{text}</i>\n\n"
                f"Уточню несколько моментов:\n\n"
                f"❓ {questions[0]}"
            )
            session.answers["_questions"] = json.dumps(questions)
            session.questions_asked = 1
        else:
            # No questions needed, go to planning
            session.state = ConversationState.PLANNING
            plan = generate_plan(session)
            session.plan = plan
            session.state = ConversationState.AWAITING_CONFIRM
            await send_message(chat_id, plan, {
                "inline_keyboard": [
                    [{"text": "✅ Выполнить", "callback_data": "confirm"}],
                    [{"text": "❌ Отмена", "callback_data": "cancel"}]
                ]
            })
    
    elif session.state == ConversationState.GATHERING:
        # Collecting answers
        questions = json.loads(session.answers.get("_questions", "[]"))
        current_q = session.questions_asked
        
        # Save answer
        if current_q <= len(questions):
            session.answers[f"q{current_q}"] = text
        
        # More questions?
        if session.questions_asked < len(questions):
            next_q = questions[session.questions_asked]
            session.questions_asked += 1
            await send_message(chat_id, f"❓ {next_q}")
        else:
            # All questions answered, generate plan
            session.state = ConversationState.AWAITING_CONFIRM
            plan = generate_plan(session)
            session.plan = plan
            await send_message(chat_id, plan, {
                "inline_keyboard": [
                    [{"text": "✅ Выполнить", "callback_data": "confirm"}],
                    [{"text": "❌ Отмена", "callback_data": "cancel"}]
                ]
            })
    
    elif session.state == ConversationState.AWAITING_CONFIRM:
        # Text response while awaiting confirmation
        if text.lower() in ["да", "yes", "ок", "ok", "выполнить", "подтверждаю"]:
            await execute_task(session)
        elif text.lower() in ["нет", "no", "отмена", "cancel"]:
            session.state = ConversationState.IDLE
            await send_message(chat_id, "❌ Отменено. Опишите новую задачу.")
        else:
            await send_message(chat_id, "Нажмите кнопку или напишите 'да'/'нет'")
    
    elif session.state == ConversationState.EXECUTING:
        await send_message(chat_id, "⏳ Задача выполняется... Подождите.")

async def handle_callback(callback: dict):
    """Handle button press"""
    chat_id = callback["message"]["chat"]["id"]
    data = callback["data"]
    callback_id = callback["id"]
    
    session = get_session(chat_id)
    
    # Answer callback
    async with aiohttp.ClientSession() as http:
        await http.post(f"{API_URL}/answerCallbackQuery", 
            json={"callback_query_id": callback_id})
    
    if data == "confirm":
        await execute_task(session)
    elif data == "cancel":
        session.state = ConversationState.IDLE
        session.task_description = ""
        await send_message(chat_id, "❌ Задача отменена. Опишите новую.")

async def execute_task(session: UserSession):
    """Execute the task through KOS pipeline"""
    import sys
    sys.path.insert(0, '/opt/kos/services')
    
    session.state = ConversationState.EXECUTING
    await send_message(session.chat_id, "⚙️ <b>Выполняю задачу...</b>\n\nDirector → Manager → Executor → Critic")
    
    try:
        from db_service import DatabaseService
        from openclaw_llm import OpenClawLLM
        from critic import evaluate_artifact, CriticDecision
        
        db = DatabaseService()
        llm = OpenClawLLM()
        
        # Determine task type
        task = session.task_description
        task_lower = task.lower()
        
        if any(w in task_lower for w in ['api', 'backend', 'endpoint']):
            task_type = "backend_feature"
            system_prompt = "You are a backend developer. Generate clean FastAPI/Python code."
        elif any(w in task_lower for w in ['frontend', 'ui']):
            task_type = "frontend_feature"
            system_prompt = "You are a frontend developer. Generate React/TypeScript code."
        elif any(w in task_lower for w in ['review', 'security']):
            task_type = "security_review"
            system_prompt = "You are a security engineer. Perform thorough code review."
        else:
            task_type = "backend_feature"
            system_prompt = "You are a software engineer. Generate clean code."
        
        # Build full prompt with context
        context = "\n".join([f"- {v}" for k, v in session.answers.items() if not k.startswith("_")])
        full_prompt = f"Task: {task}\n\nContext:\n{context}\n\nGenerate production-ready code."
        
        # Generate artifact
        artifact = llm.call_llm(system_prompt=system_prompt, user_prompt=full_prompt)
        
        # Evaluate
        result = evaluate_artifact(
            instruction=task,
            artifact_content=artifact,
            expected_type="code"
        )
        
        # Save to DB
        import hashlib
        idem_key = hashlib.sha256(f"{task}:{datetime.now().date()}".encode()).hexdigest()[:32]
        task_id = db.insert_task({
            'idempotency_key': idem_key,
            'target_agent_role': 'engineering_director',
            'task_type': task_type,
            'instruction': task,
            'status': 'completed' if result.decision == CriticDecision.PASS else 'failed'
        }).strip().split()[0]
        
        # Send result
        status_emoji = "✅" if result.decision == CriticDecision.PASS else "⚠️"
        
        await send_message(session.chat_id,
            f"{status_emoji} <b>Задача выполнена!</b>\n\n"
            f"<b>ID:</b> {task_id[:8]}\n"
            f"<b>Качество:</b> {result.quality_score}\n"
            f"<b>Статус:</b> {result.decision.value}\n\n"
            f"<b>Результат:</b>\n<pre>{artifact[:2000]}</pre>"
        )
        
        if len(artifact) > 2000:
            # Save full artifact
            artifact_path = Path(f"/opt/kos/artifacts/engineering/{task_id[:8]}/output.py")
            artifact_path.parent.mkdir(parents=True, exist_ok=True)
            artifact_path.write_text(artifact)
            await send_message(session.chat_id, 
                f"📁 Полный код сохранён: {artifact_path}")
        
    except Exception as e:
        log.error(f"Execution error: {e}")
        await send_message(session.chat_id, f"❌ Ошибка: {str(e)[:200]}")
    
    finally:
        session.state = ConversationState.IDLE
        session.task_description = ""
        session.answers = {}
        await send_message(session.chat_id, "\n💡 Готов к новой задаче!")

async def poll_updates():
    """Long polling for updates"""
    offset = 0
    log.info("KOS Bot started polling...")
    
    async with aiohttp.ClientSession() as session:
        while True:
            try:
                async with session.get(
                    f"{API_URL}/getUpdates",
                    params={"offset": offset, "timeout": 30}
                ) as resp:
                    data = await resp.json()
                
                if data.get("ok") and data.get("result"):
                    for update in data["result"]:
                        offset = update["update_id"] + 1
                        
                        if "message" in update:
                            await handle_message(update["message"])
                        elif "callback_query" in update:
                            await handle_callback(update["callback_query"])
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                log.error(f"Poll error: {e}")
                await asyncio.sleep(5)

def main():
    asyncio.run(poll_updates())

if __name__ == "__main__":
    main()
