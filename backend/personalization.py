from __future__ import annotations

from collections import defaultdict
from typing import Any

from database import DatabaseManager
from rules_engine import get_rule_based_suggestions


RECENT_PENALTY_WINDOW = 5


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
        limit=12,
    )

    stats = db.get_helpfulness_stats()
    helpfulness_map: dict[str, dict[str, float]] = defaultdict(
        lambda: {
            'total_times_shown': 0,
            'total_selected': 0,
            'total_helpful': 0,
            'total_completed': 0,
            'avg_duration_seconds': 0,
        }
    )

    for row in stats:
        helpfulness_map[row['suggestion_name']] = {
            'total_times_shown': row['total_times_shown'] or 0,
            'total_selected': row['total_selected'] or 0,
            'total_helpful': row['total_helpful'] or 0,
            'total_completed': row['total_completed'] or 0,
            'avg_duration_seconds': row['avg_duration_seconds'] or 0,
        }

    recent_logs = db.get_all_intervention_logs()[:RECENT_PENALTY_WINDOW]
    recent_suggestions = {row['suggestion_name'] for row in recent_logs}

    personalized: list[dict[str, Any]] = []

    for suggestion in base_suggestions:
        name = suggestion['name']
        score = suggestion['score']
        hist = helpfulness_map[name]

        total_helpful = int(hist['total_helpful'])
        total_selected = int(hist['total_selected'])
        total_shown = int(hist['total_times_shown'])
        total_completed = int(hist['total_completed'])

        if total_selected > 0:
            helpful_rate = total_helpful / total_selected
            completion_rate = total_completed / total_selected
            score += round(helpful_rate * 4)
            score += round(completion_rate * 2)
            score -= max(0, total_selected - total_helpful)
        elif total_shown == 0:
            score += 1

        if name in recent_suggestions:
            score -= 1

        adjusted = dict(suggestion)
        adjusted['personalized_score'] = score
        adjusted['historical_helpful_count'] = total_helpful
        adjusted['historical_selected_count'] = total_selected
        adjusted['historical_shown_count'] = total_shown
        adjusted['historical_completed_count'] = total_completed
        personalized.append(adjusted)

    personalized.sort(
        key=lambda item: (
            item['personalized_score'],
            item['historical_helpful_count'],
            item['score'],
        ),
        reverse=True,
    )
    return personalized[:limit]
