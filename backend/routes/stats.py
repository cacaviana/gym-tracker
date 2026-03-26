from fastapi import APIRouter
from pydantic import BaseModel
from typing import Optional
from datetime import datetime, timedelta
from database import get_db

router = APIRouter(prefix="/api/stats", tags=["stats"])


class MuscleGroupFrequency(BaseModel):
    muscle_group: str
    session_count: int
    total_sets: int


class StatsResponse(BaseModel):
    total_sessions: int
    avg_duration_minutes: Optional[float] = None
    avg_rest_time_seconds: Optional[float] = None
    last_workout_date: Optional[str] = None
    muscle_group_frequency: list[MuscleGroupFrequency]
    sessions_this_week: int


class MuscleBalance(BaseModel):
    muscle_group: str
    last_trained: Optional[str] = None
    days_since_trained: Optional[int] = None
    total_sets: int
    status: str  # "em_dia", "devendo", "nunca_treinado"


class MuscleBalanceResponse(BaseModel):
    balance: list[MuscleBalance]


@router.get("", response_model=StatsResponse)
def get_stats():
    """Get overall workout statistics."""
    conn = get_db()
    try:
        # Total sessions
        total = conn.execute("SELECT COUNT(*) as cnt FROM workout_sessions").fetchone()["cnt"]

        # Average duration (only finished sessions)
        avg_dur = conn.execute(
            "SELECT AVG(total_duration_minutes) as avg_dur FROM workout_sessions WHERE total_duration_minutes IS NOT NULL"
        ).fetchone()["avg_dur"]

        # Average rest time
        avg_rest = conn.execute(
            "SELECT AVG(rest_time_seconds) as avg_rest FROM session_exercises WHERE rest_time_seconds IS NOT NULL"
        ).fetchone()["avg_rest"]

        # Last workout date
        last = conn.execute(
            "SELECT date FROM workout_sessions ORDER BY date DESC LIMIT 1"
        ).fetchone()
        last_date = last["date"] if last else None

        # Muscle group frequency
        muscle_freq_rows = conn.execute(
            """SELECT e.muscle_group,
                      COUNT(DISTINCT se.session_id) as session_count,
                      COUNT(*) as total_sets
               FROM session_exercises se
               JOIN exercises e ON se.exercise_id = e.id
               GROUP BY e.muscle_group
               ORDER BY session_count DESC"""
        ).fetchall()
        muscle_freq = [
            MuscleGroupFrequency(
                muscle_group=r["muscle_group"],
                session_count=r["session_count"],
                total_sets=r["total_sets"],
            )
            for r in muscle_freq_rows
        ]

        # Sessions this week (Monday to Sunday)
        today = datetime.utcnow().date()
        start_of_week = today - timedelta(days=today.weekday())
        sessions_week = conn.execute(
            "SELECT COUNT(*) as cnt FROM workout_sessions WHERE date >= ?",
            (start_of_week.isoformat(),),
        ).fetchone()["cnt"]

        return StatsResponse(
            total_sessions=total,
            avg_duration_minutes=round(avg_dur, 1) if avg_dur else None,
            avg_rest_time_seconds=round(avg_rest, 1) if avg_rest else None,
            last_workout_date=last_date,
            muscle_group_frequency=muscle_freq,
            sessions_this_week=sessions_week,
        )
    finally:
        conn.close()


@router.get("/muscle-balance", response_model=MuscleBalanceResponse)
def get_muscle_balance():
    """Get which muscle groups are 'owing' (trained least recently)."""
    conn = get_db()
    try:
        all_groups = ["peito", "costas", "ombros", "biceps", "triceps", "pernas", "core"]
        today = datetime.utcnow().date()

        # Get last trained date and total sets per muscle group
        rows = conn.execute(
            """SELECT e.muscle_group,
                      MAX(ws.date) as last_trained,
                      COUNT(*) as total_sets
               FROM session_exercises se
               JOIN exercises e ON se.exercise_id = e.id
               JOIN workout_sessions ws ON se.session_id = ws.id
               GROUP BY e.muscle_group"""
        ).fetchall()

        trained_map = {}
        for r in rows:
            trained_map[r["muscle_group"]] = {
                "last_trained": r["last_trained"],
                "total_sets": r["total_sets"],
            }

        balance = []
        for group in all_groups:
            if group in trained_map:
                info = trained_map[group]
                last_date = datetime.strptime(info["last_trained"], "%Y-%m-%d").date()
                days_since = (today - last_date).days

                if days_since <= 3:
                    status = "em_dia"
                elif days_since <= 7:
                    status = "devendo"
                else:
                    status = "devendo"

                balance.append(
                    MuscleBalance(
                        muscle_group=group,
                        last_trained=info["last_trained"],
                        days_since_trained=days_since,
                        total_sets=info["total_sets"],
                        status=status,
                    )
                )
            else:
                balance.append(
                    MuscleBalance(
                        muscle_group=group,
                        last_trained=None,
                        days_since_trained=None,
                        total_sets=0,
                        status="nunca_treinado",
                    )
                )

        # Sort: never trained first, then by days since trained desc
        balance.sort(
            key=lambda b: (
                0 if b.status == "nunca_treinado" else 1,
                -(b.days_since_trained or 9999),
            )
        )

        return MuscleBalanceResponse(balance=balance)
    finally:
        conn.close()
