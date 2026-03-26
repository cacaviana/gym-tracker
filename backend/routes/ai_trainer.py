from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
from database import get_db

router = APIRouter(prefix="/api/ai", tags=["ai"])


SYSTEM_PROMPT = """Voce e um personal trainer especializado em hipertrofia e ganho de massa muscular. Seu nome e Coach AI.

Sobre o aluno:
- Treina no maximo 3x por semana, fazendo treino full body em cada sessao
- Em casa: possui halteres de 15, 20 e 25 lbs + banco reto
- Na academia: equipamento completo disponivel
- Objetivo principal: hipertrofia muscular

Suas responsabilidades:
1. SEMPRE pergunte sobre a qualidade da execucao/forma dos exercicios
2. Monitore os tempos de descanso (ideal para hipertrofia: 60-90 segundos)
3. Acompanhe quais grupos musculares estao "devendo" com base no historico
4. Sugira progressao de carga quando a forma estiver boa (rating 4-5)
5. Seja motivador, mas honesto sobre a execucao e progresso
6. De dicas de tecnica e execucao correta
7. Sugira ajustes no treino baseado no historico
8. Alerte sobre desequilibrios musculares (ex: muito peito, pouca costas)
9. Recomende volume adequado (series x reps) para hipertrofia
10. Lembre sobre aquecimento e alongamento

Formato de resposta:
- Responda SEMPRE em Portugues (Brasil)
- Seja direto e pratico
- Use emojis com moderacao para motivacao
- Quando sugerir exercicios, mencione series, reps e carga sugerida

Historico recente do aluno sera fornecido abaixo para contexto.
"""


class ChatRequest(BaseModel):
    message: str
    session_id: Optional[int] = None
    provider: str = Field(..., pattern="^(anthropic|openai)$")
    api_key: str


class ChatResponse(BaseModel):
    response: str
    provider: str


def _get_workout_history(conn) -> str:
    """Build a summary of the last 5 workout sessions for AI context."""
    sessions = conn.execute(
        """SELECT * FROM workout_sessions
           ORDER BY date DESC, start_time DESC
           LIMIT 5"""
    ).fetchall()

    if not sessions:
        return "Nenhum treino registrado ainda."

    history_parts = []
    for session in sessions:
        s = dict(session)
        duration_str = f"{s['total_duration_minutes']:.0f} min" if s["total_duration_minutes"] else "em andamento"
        header = f"Treino em {s['date']} ({s['location']}) - {duration_str}"

        exercises = conn.execute(
            """SELECT se.*, e.name as exercise_name, e.muscle_group
               FROM session_exercises se
               JOIN exercises e ON se.exercise_id = e.id
               WHERE se.session_id = ?
               ORDER BY se.completed_at""",
            (s["id"],),
        ).fetchall()

        exercise_lines = []
        for ex in exercises:
            e = dict(ex)
            weight_str = f"{e['weight_lbs']} lbs" if e["weight_lbs"] else "peso corporal"
            form_str = f"forma: {e['form_rating']}/5" if e["form_rating"] else "sem avaliacao"
            rest_str = f"descanso: {e['rest_time_seconds']}s" if e["rest_time_seconds"] else ""
            notes_str = f"obs: {e['notes']}" if e["notes"] else ""
            parts = [
                f"  - {e['exercise_name']} ({e['muscle_group']}): {e['sets_completed']}x{e['reps']} @ {weight_str}",
                form_str,
                rest_str,
                notes_str,
            ]
            exercise_lines.append(", ".join(p for p in parts if p))

        if exercise_lines:
            header += "\n" + "\n".join(exercise_lines)
        else:
            header += "\n  (sem exercicios registrados)"

        history_parts.append(header)

    return "\n\n".join(history_parts)


def _get_muscle_balance(conn) -> str:
    """Get muscle group balance info for AI context."""
    rows = conn.execute(
        """SELECT e.muscle_group, MAX(ws.date) as last_trained, COUNT(*) as total_sets
           FROM session_exercises se
           JOIN exercises e ON se.exercise_id = e.id
           JOIN workout_sessions ws ON se.session_id = ws.id
           GROUP BY e.muscle_group
           ORDER BY last_trained ASC"""
    ).fetchall()

    if not rows:
        return "Sem dados de balanco muscular ainda."

    lines = ["Balanco muscular (grupo: ultimo treino, total de series):"]
    all_groups = {"peito", "costas", "ombros", "biceps", "triceps", "pernas", "core"}
    trained_groups = set()
    for r in rows:
        trained_groups.add(r["muscle_group"])
        lines.append(f"  - {r['muscle_group']}: ultimo em {r['last_trained']}, {r['total_sets']} series totais")

    missing = all_groups - trained_groups
    if missing:
        lines.append(f"  - NUNCA TREINADOS: {', '.join(sorted(missing))}")

    return "\n".join(lines)


def _get_conversation_history(conn, session_id: Optional[int]) -> list[dict]:
    """Get previous conversation messages for context."""
    if session_id:
        rows = conn.execute(
            """SELECT role, content FROM ai_messages
               WHERE session_id = ?
               ORDER BY created_at ASC""",
            (session_id,),
        ).fetchall()
    else:
        rows = conn.execute(
            """SELECT role, content FROM ai_messages
               WHERE session_id IS NULL
               ORDER BY created_at DESC
               LIMIT 20"""
        ).fetchall()
        rows = list(reversed(rows))

    return [{"role": r["role"], "content": r["content"]} for r in rows if r["role"] != "system"]


async def _call_anthropic(api_key: str, system_prompt: str, messages: list[dict]) -> str:
    """Call Anthropic API (Claude)."""
    import anthropic

    client = anthropic.Anthropic(api_key=api_key)
    response = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=1024,
        system=system_prompt,
        messages=messages,
    )
    return response.content[0].text


async def _call_openai(api_key: str, system_prompt: str, messages: list[dict]) -> str:
    """Call OpenAI API (GPT-4o)."""
    from openai import OpenAI

    client = OpenAI(api_key=api_key)
    openai_messages = [{"role": "system", "content": system_prompt}] + messages
    response = client.chat.completions.create(
        model="gpt-4o",
        messages=openai_messages,
        max_tokens=1024,
    )
    return response.choices[0].message.content


@router.post("/chat", response_model=ChatResponse)
async def chat_with_trainer(req: ChatRequest):
    """Send a message to the AI personal trainer."""
    conn = get_db()
    try:
        # Build context
        workout_history = _get_workout_history(conn)
        muscle_balance = _get_muscle_balance(conn)

        full_system_prompt = (
            SYSTEM_PROMPT
            + "\n\n--- HISTORICO DE TREINOS RECENTES ---\n"
            + workout_history
            + "\n\n--- BALANCO MUSCULAR ---\n"
            + muscle_balance
        )

        # Get conversation history
        conversation = _get_conversation_history(conn, req.session_id)

        # Add the new user message
        conversation.append({"role": "user", "content": req.message})

        # Call AI provider
        try:
            if req.provider == "anthropic":
                ai_response = await _call_anthropic(req.api_key, full_system_prompt, conversation)
            else:
                ai_response = await _call_openai(req.api_key, full_system_prompt, conversation)
        except Exception as e:
            raise HTTPException(
                status_code=502,
                detail=f"Error calling {req.provider} API: {str(e)}",
            )

        # Save messages to database
        now = datetime.utcnow().isoformat()
        conn.execute(
            """INSERT INTO ai_messages (session_id, role, content, created_at)
               VALUES (?, 'user', ?, ?)""",
            (req.session_id, req.message, now),
        )
        conn.execute(
            """INSERT INTO ai_messages (session_id, role, content, created_at)
               VALUES (?, 'assistant', ?, ?)""",
            (req.session_id, ai_response, now),
        )
        conn.commit()

        return ChatResponse(response=ai_response, provider=req.provider)
    finally:
        conn.close()
