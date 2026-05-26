from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime
from typing import Any

from database import DatabaseManager


def get_mood_summary(db: DatabaseManager) -> dict[str, Any]:
    entries = db.get_all_mood_entries()

    if not entries:
        return {
            "total_entries": 0,
            "most_common_mood": None,
            "average_stress": None,
            "average_energy": None,
            "mood_counts": {},
        }

    mood_counts = Counter(entry["mood"] for entry in entries)
    avg_stress = sum(entry["stress_level"] for entry in entries) / len(entries)
    avg_energy = sum(entry["energy_level"] for entry in entries) / len(entries)

    return {
        "total_entries": len(entries),
        "most_common_mood": mood_counts.most_common(1)[0][0],
        "average_stress": round(avg_stress, 2),
        "average_energy": round(avg_energy, 2),
        "mood_counts": dict(mood_counts),
    }


def get_time_of_day_patterns(db: DatabaseManager) -> dict[str, dict[str, int]]:
    entries = db.get_all_mood_entries()
    buckets: dict[str, list[str]] = defaultdict(list)

    for entry in entries:
        ts = datetime.fromisoformat(entry["timestamp"])
        hour = ts.hour

        if 5 <= hour < 12:
            bucket = "morning"
        elif 12 <= hour < 17:
            bucket = "afternoon"
        elif 17 <= hour < 21:
            bucket = "evening"
        else:
            bucket = "night"

        buckets[bucket].append(entry["mood"])

    result: dict[str, dict[str, int]] = {}
    for bucket, moods in buckets.items():
        result[bucket] = dict(Counter(moods))

    return result


def get_intervention_effectiveness(db: DatabaseManager) -> list[dict[str, Any]]:
    stats = db.get_helpfulness_stats()
    results: list[dict[str, Any]] = []

    for row in stats:
        total_selected = row["total_selected"] or 0
        total_helpful = row["total_helpful"] or 0

        helpful_rate = 0.0
        if total_selected > 0:
            helpful_rate = round((total_helpful / total_selected) * 100, 2)

        results.append(
            {
                "suggestion_name": row["suggestion_name"],
                "times_shown": row["total_times_shown"],
                "times_selected": total_selected,
                "times_helpful": total_helpful,
                "helpful_rate_percent": helpful_rate,
            }
        )

    results.sort(key=lambda item: item["helpful_rate_percent"], reverse=True)
    return results