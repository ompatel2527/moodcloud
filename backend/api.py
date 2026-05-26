from __future__ import annotations

from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from analytics import get_dashboard_data, get_daily_mood_trends, get_mood_summary
from database import DatabaseManager
from personalization import get_personalized_suggestions
from schema import InterventionLog, MoodEntry


app = FastAPI(title="MoodCloud API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

db = DatabaseManager()
db.init_db()


class CheckInRequest(BaseModel):
    mood: str
    stress_level: int = Field(ge=1, le=5)
    energy_level: int = Field(ge=1, le=5)
    note: Optional[str] = None
    suggestion_limit: int = Field(default=3, ge=1, le=10)


class FeedbackRequest(BaseModel):
    intervention_log_id: int
    selected: bool = True
    helpful: Optional[bool] = None
    completed: Optional[bool] = None
    duration_seconds: Optional[int] = Field(default=None, ge=0)
    journal_prompt_text: Optional[str] = None
    copied_from_optional_note: bool = False


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/checkin")
def create_checkin(payload: CheckInRequest) -> dict:
    entry = MoodEntry(
        mood=payload.mood,
        stress_level=payload.stress_level,
        energy_level=payload.energy_level,
        note=payload.note,
    )
    mood_entry_id = db.insert_mood_entry(entry)

    suggestions = get_personalized_suggestions(
        db=db,
        mood=entry.mood,
        stress_level=entry.stress_level,
        energy_level=entry.energy_level,
        limit=payload.suggestion_limit,
    )

    enriched = []
    for suggestion in suggestions:
        log_id = db.insert_intervention_log(
            InterventionLog(
                mood_entry_id=mood_entry_id,
                suggestion_name=suggestion["name"],
                selected=False,
                helpful=None,
                completed=False,
            )
        )
        row = dict(suggestion)
        row["intervention_log_id"] = log_id
        enriched.append(row)

    return {
        "mood_entry_id": mood_entry_id,
        "mood_entry": db.get_mood_entry(mood_entry_id),
        "suggestions": enriched,
    }


@app.post("/feedback")
def submit_feedback(payload: FeedbackRequest) -> dict:
    log = db.get_intervention_log(payload.intervention_log_id)
    if not log:
        raise HTTPException(status_code=404, detail="Intervention log not found")

    db.update_intervention_log(
        payload.intervention_log_id,
        selected=payload.selected,
        helpful=payload.helpful,
        completed=payload.completed,
        duration_seconds=payload.duration_seconds,
        journal_prompt_text=payload.journal_prompt_text,
        copied_from_optional_note=payload.copied_from_optional_note,
    )
    return {
        "message": "Feedback saved",
        "intervention_log": db.get_intervention_log(payload.intervention_log_id),
    }


@app.get("/moods/recent")
def recent_moods(limit: int = 20) -> dict:
    return {"entries": db.get_recent_mood_entries(limit=limit)}


@app.get("/journal")
def journal_entries() -> dict:
    return {"entries": db.get_journal_entries()}


@app.get("/analytics/summary")
def analytics_summary() -> dict:
    return get_mood_summary(db)


@app.get("/analytics/trends")
def analytics_trends() -> dict:
    return {"daily_trends": get_daily_mood_trends(db)}


@app.get("/dashboard")
def dashboard() -> dict:
    return get_dashboard_data(db)