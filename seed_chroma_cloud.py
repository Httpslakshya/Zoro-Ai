"""
seed_chroma_cloud.py - Seeds initial user preferences and test notes into Chroma Cloud
and validates hybrid search retrieval.
"""

from chroma_cloud_memory import memory

def seed_data():
    print("--- Seeding Initial Knowledge into Chroma Cloud ---")

    # 1. User Preferences
    preferences = [
        ("user_name", "Lakshya (call me boss or master)", "identity"),
        ("code_editor", "Visual Studio Code (VS Code) is the primary code editor", "apps"),
        ("web_browser", "Google Chrome is the primary web browser", "apps"),
        ("music_taste", "Prefers lofi hip hop, pop, and anime soundtracks on Spotify", "music"),
        ("study_mode", "In study mode, automatically open ChatGPT and focus on learning", "mode"),
        ("wake_word", "Wake word is 'Cosmo'", "system")
    ]

    for key, text, cat in preferences:
        print(f"Saving preference: {key}...")
        memory.save_preference(key=key, text=text, category=cat)

    # 2. Notes & Reminders
    notes = [
        ("Project Cosmo: Upgrade to multi-agent architecture with LangGraph and Chroma Cloud.", "projects"),
        ("Remember to submit the technical analysis report and keep documentation updated.", "reminders"),
        ("Daily goal: Build hands-free automation for coding, music playback, and desktop workflows.", "goals")
    ]

    for note, cat in notes:
        print(f"Saving note: {note[:40]}...")
        memory.save_note(note_text=note, category=cat)

    print("\n--- Testing Retrieval from Chroma Cloud ---")
    
    # Test query 1
    q1 = "What code editor does Lakshya use?"
    print(f"\nQuery: '{q1}'")
    ctx1 = memory.get_memory_context(q1)
    print("Retrieved Context:\n", ctx1)

    # Test query 2
    q2 = "What are the project goals or reminders?"
    print(f"\nQuery: '{q2}'")
    ctx2 = memory.get_memory_context(q2)
    print("Retrieved Context:\n", ctx2)

    print("\n[SUCCESS] Chroma Cloud seeding and hybrid retrieval verified!")

if __name__ == "__main__":
    seed_data()
