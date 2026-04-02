from __future__ import annotations

from analytics import (
    get_intervention_effectiveness,
    get_mood_summary,
    get_time_of_day_patterns,
)
from database import DatabaseManager
from personalization import get_personalized_suggestions
from schema import InterventionLog, MoodEntry


VALID_MOODS = {
    "stressed",
    "anxious",
    "tired",
    "overwhelmed",
    "calm",
    "motivated",
    "sad",
    "distracted",
    "low",
}


def prompt_non_empty_mood() -> str:
    while True:
        mood = input(
            "\nHow are you feeling right now?\n"
            "(stressed, anxious, tired, overwhelmed, calm, motivated, sad, distracted, low): "
        ).strip().lower()

        if mood in VALID_MOODS:
            return mood

        print("Invalid mood. Please choose one of the listed moods.")


def prompt_int_in_range(prompt_text: str, min_value: int = 1, max_value: int = 5) -> int:
    while True:
        raw = input(prompt_text).strip()
        try:
            value = int(raw)
            if min_value <= value <= max_value:
                return value
            print(f"Please enter a number between {min_value} and {max_value}.")
        except ValueError:
            print("Please enter a valid integer.")


def prompt_optional_note() -> tuple[str | None, bool]:
    note = input("Optional note (press Enter to skip): ").strip()
    if not note:
        return None, False

    copy_to_journal = prompt_yes_no(
        "Would you like to copy this note into a journal prompt entry? (y/n): "
    )
    return note, copy_to_journal


def prompt_journal_text(optional_note: str | None, copy_from_optional_note: bool) -> tuple[str | None, bool]:
    if copy_from_optional_note and optional_note:
        print("Journal prompt will be copied from your optional note.")
        return optional_note, True

    wants_journal_entry = prompt_yes_no(
        "Would you like to add a journal prompt entry for this check-in? (y/n): "
    )
    if not wants_journal_entry:
        return None, False

    journal_text = input("Write your journal prompt entry: ").strip()
    while not journal_text:
        print("Journal prompt entry cannot be empty.")
        journal_text = input("Write your journal prompt entry: ").strip()

    return journal_text, False


def print_suggestions(suggestions: list[dict]) -> None:
    print("\nTop suggestions for you right now:")
    for idx, suggestion in enumerate(suggestions, start=1):
        print(
            f"{idx}. {suggestion['label']} - {suggestion['description']} "
            f"(score: {suggestion['personalized_score']})"
        )


def prompt_suggestion_choice(max_choice: int) -> int:
    while True:
        raw = input(f"Select one suggestion (1-{max_choice}): ").strip()
        try:
            choice = int(raw)
            if 1 <= choice <= max_choice:
                return choice
            print(f"Please select a number between 1 and {max_choice}.")
        except ValueError:
            print("Please enter a valid integer.")


def prompt_yes_no(prompt_text: str) -> bool:
    while True:
        raw = input(prompt_text).strip().lower()
        if raw in {"y", "yes"}:
            return True
        if raw in {"n", "no"}:
            return False
        print("Please enter y/n.")


def run_check_in_flow(db: DatabaseManager) -> None:
    print("\n=== Welcome to MoodCloud ===")

    mood = prompt_non_empty_mood()
    stress_level = prompt_int_in_range("Stress level (1-5): ")
    energy_level = prompt_int_in_range("Energy level (1-5): ")
    note, copy_note_to_journal = prompt_optional_note()
    journal_text, copied_from_optional_note = prompt_journal_text(
        note,
        copy_note_to_journal,
    )

    mood_entry = MoodEntry(
        mood=mood,
        stress_level=stress_level,
        energy_level=energy_level,
        note=note,
    )
    mood_entry_id = db.insert_mood_entry(mood_entry)

    suggestions = get_personalized_suggestions(
        db=db,
        mood=mood,
        stress_level=stress_level,
        energy_level=energy_level,
        limit=3,
    )

    if not suggestions:
        print("\nNo suggestions available right now.")
        return

    for suggestion in suggestions:
        db.insert_intervention_log(
            InterventionLog(
                mood_entry_id=mood_entry_id,
                suggestion_name=suggestion["name"],
                selected=False,
                helpful=None,
                completed=False,
                duration_seconds=None,
                journal_prompt_text=None,
                copied_from_optional_note=False,
            )
        )

    print_suggestions(suggestions)

    choice = prompt_suggestion_choice(len(suggestions))
    selected_suggestion = suggestions[choice - 1]

    completed = prompt_yes_no(
        f"Did you complete '{selected_suggestion['label']}'? (y/n): "
    )
    helpful = prompt_yes_no(
        f"Did '{selected_suggestion['label']}' help you? (y/n): "
    )

    duration_seconds = None
    if completed:
        duration_minutes = prompt_int_in_range(
            "About how many minutes did you spend on it? (1-60): ",
            min_value=1,
            max_value=60,
        )
        duration_seconds = duration_minutes * 60

    selected_journal_text = None
    selected_copied_from_optional_note = False
    if selected_suggestion["name"] == "journal_prompt":
        if journal_text:
            selected_journal_text = journal_text
            selected_copied_from_optional_note = copied_from_optional_note
        else:
            selected_journal_text, selected_copied_from_optional_note = prompt_journal_text(
                note,
                False,
            )

    db.insert_intervention_log(
        InterventionLog(
            mood_entry_id=mood_entry_id,
            suggestion_name=selected_suggestion["name"],
            selected=True,
            helpful=helpful,
            completed=completed,
            duration_seconds=duration_seconds,
            journal_prompt_text=selected_journal_text,
            copied_from_optional_note=selected_copied_from_optional_note,
        )
    )

    print("\nCheck-in saved successfully.")

    print("\n=== QUICK SUMMARY ===")
    summary = get_mood_summary(db)
    print(summary)

    print("\n=== TIME OF DAY PATTERNS ===")
    print(get_time_of_day_patterns(db))

    print("\n=== INTERVENTION EFFECTIVENESS ===")
    for stat in get_intervention_effectiveness(db):
        print(stat)

    print("\n=== JOURNAL ENTRIES ===")
    journal_entries = db.get_journal_entries()
    if not journal_entries:
        print("No journal entries saved yet.")
    else:
        for entry in journal_entries:
            source = "copied from optional note" if entry["copied_from_optional_note"] else "written directly"
            print(
                {
                    "timestamp": entry["timestamp"],
                    "mood": entry["mood"],
                    "journal_prompt_text": entry["journal_prompt_text"],
                    "source": source,
                    "optional_note": entry["optional_note"],
                }
            )


def main() -> None:
    db = DatabaseManager()
    db.init_db()
    run_check_in_flow(db)


if __name__ == "__main__":
    main()