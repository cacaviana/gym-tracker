from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
from database import get_db

router = APIRouter(prefix="/api/sessions", tags=["sessions"])


# --------------- Request Models ---------------

class StartSessionRequest(BaseModel):
    location: str = Field(..., pattern="^(casa|academia)$")


class AddExerciseRequest(BaseModel):
    exercise_id: int
    sets_completed: int = Field(..., ge=1)
    reps: int = Field(..., ge=1)
    weight_lbs: Optional[float] = None
    rest_time_seconds: Optional[int] = None
    form_rating: Optional[int] = Field(None, ge=1, le=5)
    notes: Optional[str] = None


# --------------- Response Models ---------------

class SessionExerciseResponse(BaseModel):
    id: int
    session_id: int
    exercise_id: int
    exercise_name: Optional[str] = None
    muscle_group: Optional[str] = None
    sets_completed: Optional[int] = None
    reps: Optional[int] = None
    weight_lbs: Optional[float] = None
    rest_time_seconds: Optional[int] = None
    form_rating: Optional[int] = None
    notes: Optional[str] = None
    completed_at: Optional[str] = None


class SessionResponse(BaseModel):
    id: int
    date: str
    location: str
    start_time: str
    end_time: Optional[str] = None
    total_duration_minutes: Optional[float] = None
    notes: Optional[str] = None
    exercises: Optional[list[SessionExerciseResponse]] = None


# --------------- Routes ---------------

@router.post("", response_model=SessionResponse, status_code=201)
def start_session(req: StartSessionRequest):
    """Start a new workout session."""
    conn = get_db()
    try:
        now = datetime.utcnow().isoformat()
        today = datetime.utcnow().strftime("%Y-%m-%d")
        cursor = conn.execute(
            """INSERT INTO workout_sessions (date, location, start_time)
               VALUES (?, ?, ?)""",
            (today, req.location, now),
        )
        conn.commit()
        session_id = cursor.lastrowid
        row = conn.execute(
            "SELECT * FROM workout_sessions WHERE id = ?", (session_id,)
        ).fetchone()
        return dict(row)
    finally:
        conn.close()


@router.put("/{session_id}/finish", response_model=SessionResponse)
def finish_session(session_id: int, notes: Optional[str] = None):
    """Finish a workout session. Calculates total duration."""
    conn = get_db()
    try:
        row = conn.execute(
            "SELECT * FROM workout_sessions WHERE id = ?", (session_id,)
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Session not found")

        if row["end_time"]:
            raise HTTPException(status_code=400, detail="Session already finished")

        now = datetime.utcnow().isoformat()
        start = datetime.fromisoformat(row["start_time"])
        end = datetime.fromisoformat(now)
        duration = (end - start).total_seconds() / 60.0

        conn.execute(
            """UPDATE workout_sessions
               SET end_time = ?, total_duration_minutes = ?, notes = COALESCE(?, notes)
               WHERE id = ?""",
            (now, round(duration, 1), notes, session_id),
        )
        conn.commit()

        updated = conn.execute(
            "SELECT * FROM workout_sessions WHERE id = ?", (session_id,)
        ).fetchone()
        return dict(updated)
    finally:
        conn.close()


@router.get("", response_model=list[SessionResponse])
def list_sessions():
    """List all sessions ordered by date desc."""
    conn = get_db()
    try:
        rows = conn.execute(
            "SELECT * FROM workout_sessions ORDER BY date DESC, start_time DESC"
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


@router.get("/latest", response_model=Optional[SessionResponse])
def get_latest_session():
    """Get the latest session with its exercises."""
    conn = get_db()
    try:
        row = conn.execute(
            "SELECT * FROM workout_sessions ORDER BY date DESC, start_time DESC LIMIT 1"
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="No sessions found")

        session = dict(row)
        exercises = conn.execute(
            """SELECT se.*, e.name as exercise_name, e.muscle_group
               FROM session_exercises se
               JOIN exercises e ON se.exercise_id = e.id
               WHERE se.session_id = ?
               ORDER BY se.completed_at""",
            (session["id"],),
        ).fetchall()
        session["exercises"] = [dict(ex) for ex in exercises]
        return session
    finally:
        conn.close()


@router.get("/{session_id}", response_model=SessionResponse)
def get_session(session_id: int):
    """Get a session with its exercises."""
    conn = get_db()
    try:
        row = conn.execute(
            "SELECT * FROM workout_sessions WHERE id = ?", (session_id,)
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Session not found")

        session = dict(row)
        exercises = conn.execute(
            """SELECT se.*, e.name as exercise_name, e.muscle_group
               FROM session_exercises se
               JOIN exercises e ON se.exercise_id = e.id
               WHERE se.session_id = ?
               ORDER BY se.completed_at""",
            (session_id,),
        ).fetchall()
        session["exercises"] = [dict(ex) for ex in exercises]
        return session
    finally:
        conn.close()


@router.post("/{session_id}/exercises", response_model=SessionExerciseResponse, status_code=201)
def add_exercise_to_session(session_id: int, req: AddExerciseRequest):
    """Add an exercise entry to a session."""
    conn = get_db()
    try:
        # Verify session exists
        session = conn.execute(
            "SELECT * FROM workout_sessions WHERE id = ?", (session_id,)
        ).fetchone()
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")

        # Verify exercise exists
        exercise = conn.execute(
            "SELECT * FROM exercises WHERE id = ?", (req.exercise_id,)
        ).fetchone()
        if not exercise:
            raise HTTPException(status_code=404, detail="Exercise not found")

        now = datetime.utcnow().isoformat()
        cursor = conn.execute(
            """INSERT INTO session_exercises
               (session_id, exercise_id, sets_completed, reps, weight_lbs, rest_time_seconds, form_rating, notes, completed_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                session_id,
                req.exercise_id,
                req.sets_completed,
                req.reps,
                req.weight_lbs,
                req.rest_time_seconds,
                req.form_rating,
                req.notes,
                now,
            ),
        )
        conn.commit()

        entry_id = cursor.lastrowid
        row = conn.execute(
            """SELECT se.*, e.name as exercise_name, e.muscle_group
               FROM session_exercises se
               JOIN exercises e ON se.exercise_id = e.id
               WHERE se.id = ?""",
            (entry_id,),
        ).fetchone()
        return dict(row)
    finally:
        conn.close()
