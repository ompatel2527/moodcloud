from __future__ import annotations

from typing import Any


INTERVENTIONS: dict[str, dict[str, Any]] = {
    "box_breathing": {
        "label": "Box Breathing",
        "description": "Inhale, hold, exhale, hold for 4 counts each.",
        "target_moods": {"stressed", "anxious", "overwhelmed"},
    },
    "grounding_54321": {
        "label": "5-4-3-2-1 Grounding",
        "description": "Use your senses to ground yourself in the present.",
        "target_moods": {"anxious", "stressed", "distracted"},
    },
    "two_minute_walk": {
        "label": "2-Minute Walk",
        "description": "Step away briefly and reset with movement.",
        "target_moods": {"stressed", "tired", "overwhelmed", "sad"},
    },
    "task_simplify": {
        "label": "Reduce to Top 3 Tasks",
        "description": "Cut your list down to the 3 most important tasks.",
        "target_moods": {"overwhelmed", "stressed", "distracted"},
    },
    "brain_dump": {
        "label": "Brain Dump",
        "description": "Write everything on your mind for 2 minutes.",
        "target_moods": {"overwhelmed", "anxious", "distracted"},
    },
    "hydration_break": {
        "label": "Hydration Break",
        "description": "Drink water and sit still for a minute.",
        "target_moods": {"tired", "stressed", "sad"},
    },
    "stretch_reset": {
        "label": "Stretch Reset",
        "description": "Do light stretches for 2 minutes.",
        "target_moods": {"tired", "distracted", "low"},
    },
    "journal_prompt": {
        "label": "Journal Prompt",
        "description": "Write one sentence about what you're feeling and why.",
        "target_moods": {"sad", "anxious", "calm", "overwhelmed"},
    },
    "gratitude_reflection": {
        "label": "Gratitude Reflection",
        "description": "List 3 things that are okay right now.",
        "target_moods": {"sad", "low", "calm"},
    },
    "calm_mode": {
        "label": "Calm Mode",
        "description": "Open a guided breathing and grounding session.",
        "target_moods": {"stressed", "anxious", "overwhelmed", "sad"},
    },
}


def score_intervention(
    suggestion_name: str,
    mood: str,
    stress_level: int,
    energy_level: int,
) -> int:
    suggestion = INTERVENTIONS[suggestion_name]
    score = 0

    if mood in suggestion["target_moods"]:
        score += 5

    if suggestion_name in {"box_breathing", "grounding_54321", "calm_mode"} and stress_level >= 4:
        score += 3

    if suggestion_name in {"task_simplify", "brain_dump"} and mood in {"overwhelmed", "distracted"}:
        score += 3

    if suggestion_name in {"stretch_reset", "two_minute_walk", "hydration_break"} and energy_level <= 2:
        score += 3

    if suggestion_name in {"journal_prompt", "gratitude_reflection"} and mood in {"sad", "low"}:
        score += 3

    return score


def get_rule_based_suggestions(
    mood: str,
    stress_level: int,
    energy_level: int,
    limit: int = 3,
) -> list[dict[str, Any]]:
    mood = mood.strip().lower()
    scored: list[tuple[str, int]] = []

    for suggestion_name in INTERVENTIONS:
        score = score_intervention(
            suggestion_name=suggestion_name,
            mood=mood,
            stress_level=stress_level,
            energy_level=energy_level,
        )
        if score > 0:
            scored.append((suggestion_name, score))

    scored.sort(key=lambda item: item[1], reverse=True)

    results = []
    for suggestion_name, score in scored[:limit]:
        item = INTERVENTIONS[suggestion_name]
        results.append(
            {
                "name": suggestion_name,
                "label": item["label"],
                "description": item["description"],
                "score": score,
            }
        )

    return results