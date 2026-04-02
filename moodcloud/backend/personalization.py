from __future__ import annotations

from collections import defaultdict
from typing import Any

from database import DatabaseManager
from rules_engine import get_rule_based_suggestions


def get_personalized_suggestions(
    db: DatabaseManager,
    mood: str,
    stress_level: int,
    energy_level: int,
    limit: int = 3,
) -> list[dict[str, Any]]:
    base_suggestions = get_rule_based_suggestions(
        mood=mood,
        stress_level=stress_level,
        energy_level=energy_level,
        limit=10,
    )

    stats = db.get_helpfulness_stats()
    helpfulness_map: dict[str, dict[str, int]] = defaultdict(
        lambda: {"total_times_shown": 0, "total_selected": 0, "total_helpful": 0}
    )

    for row in stats:
        helpfulness_map[row["suggestion_name"]] = {
            "total_times_shown": row["total_times_shown"] or 0,
            "total_selected": row["total_selected"] or 0,
            "total_helpful": row["total_helpful"] or 0,
        }

    personalized: list[dict[str, Any]] = []

    for suggestion in base_suggestions:
        name = suggestion["name"]
        score = suggestion["score"]

        hist = helpfulness_map[name]
        total_helpful = hist["total_helpful"]
        total_selected = hist["total_selected"]

        if total_selected > 0:
            score += total_helpful * 2
            score -= max(0, total_selected - total_helpful)

        adjusted = dict(suggestion)
        adjusted["personalized_score"] = score
        adjusted["historical_helpful_count"] = total_helpful
        adjusted["historical_selected_count"] = total_selected
        personalized.append(adjusted)

    personalized.sort(key=lambda item: item["personalized_score"], reverse=True)
    return personalized[:limit]