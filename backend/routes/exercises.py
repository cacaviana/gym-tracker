from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from typing import Optional
from database import get_db

router = APIRouter(prefix="/api/exercises", tags=["exercises"])


class ExerciseResponse(BaseModel):
    id: int
    name: str
    muscle_group: str
    equipment: Optional[str] = None
    location: str
    description: Optional[str] = None
    image_url: Optional[str] = None


@router.get("", response_model=list[ExerciseResponse])
def list_exercises(location: Optional[str] = Query(None, regex="^(casa|academia)$")):
    """List exercises, optionally filtered by location."""
    conn = get_db()
    try:
        if location:
            # Return exercises for that location plus 'ambos'
            rows = conn.execute(
                "SELECT * FROM exercises WHERE location = ? OR location = 'ambos' ORDER BY muscle_group, name",
                (location,),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM exercises ORDER BY muscle_group, name"
            ).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


@router.get("/{exercise_id}", response_model=ExerciseResponse)
def get_exercise(exercise_id: int):
    """Get a single exercise by ID."""
    conn = get_db()
    try:
        row = conn.execute(
            "SELECT * FROM exercises WHERE id = ?", (exercise_id,)
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Exercise not found")
        return dict(row)
    finally:
        conn.close()
