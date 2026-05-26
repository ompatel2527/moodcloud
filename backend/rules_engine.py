from __future__ import annotations

from typing import Any


INTERVENTIONS: dict[str, dict[str, Any]] = {
    'box_breathing': {
        'label': 'Box Breathing',
        'description': 'Inhale, hold, exhale, hold for 4 counts each.',
        'category': 'calming',
        'target_moods': {'stressed', 'anxious', 'overwhelmed'},
    },
    'grounding_54321': {
        'label': '5-4-3-2-1 Grounding',
        'description': 'Use your senses to ground yourself in the present.',
        'category': 'calming',
        'target_moods': {'anxious', 'stressed', 'distracted'},
    },
    'two_minute_walk': {
        'label': '2-Minute Walk',
        'description': 'Step away briefly and reset with movement.',
        'category': 'movement',
        'target_moods': {'stressed', 'tired', 'overwhelmed', 'sad'},
    },
    'task_simplify': {
        'label': 'Reduce to Top 3 Tasks',
        'description': 'Cut your list down to the 3 most important tasks.',
        'category': 'focus',
        'target_moods': {'overwhelmed', 'stressed', 'distracted'},
    },
    'brain_dump': {
        'label': 'Brain Dump',
        'description': 'Write everything on your mind for 2 minutes.',
        'category': 'reflection',
        'target_moods': {'overwhelmed', 'anxious', 'distracted'},
    },
    'hydration_break': {
        'label': 'Hydration Break',
        'description': 'Drink water and sit still for a minute.',
        'category': 'physical_reset',
        'target_moods': {'tired', 'stressed', 'sad'},
    },
    'stretch_reset': {
        'label': 'Stretch Reset',
        'description': 'Do light stretches for 2 minutes.',
        'category': 'movement',
        'target_moods': {'tired', 'distracted', 'low'},
    },
    'journal_prompt': {
        'label': 'Journal Prompt',
        'description': 'Write one sentence about what you are feeling and why.',
        'category': 'reflection',
        'target_moods': {'sad', 'anxious', 'calm', 'overwhelmed', 'low'},
    },
    'gratitude_reflection': {
        'label': 'Gratitude Reflection',
        'description': 'List 3 things that are okay right now.',
        'category': 'reflection',
        'target_moods': {'sad', 'low', 'calm'},
    },
    'calm_mode': {
        'label': 'Calm Mode',
        'description': 'Open a guided breathing and grounding session.',
        'category': 'calming',
        'target_moods': {'stressed', 'anxious', 'overwhelmed', 'sad'},
    },
    'focus_sprint': {
        'label': '5-Minute Focus Sprint',
        'description': 'Pick one tiny task and work on it for just 5 minutes.',
        'category': 'focus',
        'target_moods': {'distracted', 'low', 'overwhelmed'},
    },
    'rest_eyes': {
        'label': 'Rest Your Eyes',
        'description': 'Look away from screens and relax your eyes for 60 seconds.',
        'category': 'physical_reset',
        'target_moods': {'tired', 'distracted', 'low'},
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

    if mood in suggestion['target_moods']:
        score += 5

    if suggestion_name in {'box_breathing', 'grounding_54321', 'calm_mode'} and stress_level >= 4:
        score += 3

    if suggestion_name in {'task_simplify', 'brain_dump', 'focus_sprint'} and mood in {'overwhelmed', 'distracted'}:
        score += 3

    if suggestion_name in {'stretch_reset', 'two_minute_walk', 'hydration_break', 'rest_eyes'} and energy_level <= 2:
        score += 3

    if suggestion_name in {'journal_prompt', 'gratitude_reflection'} and mood in {'sad', 'low'}:
        score += 3

    if suggestion_name == 'focus_sprint' and energy_level >= 3 and stress_level <= 4:
        score += 1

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
                'name': suggestion_name,
                'label': item['label'],
                'description': item['description'],
                'category': item['category'],
                'score': score,
            }
        )

    return results
