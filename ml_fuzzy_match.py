from difflib import get_close_matches

# Add more commands here later as needed
known_commands = ["zoro", "screenshot", "cpu", "joke", "translate", "stop", "lets study"]

WAKE_WORD_VARIATIONS = [
    "cosmo", "cosmos", "cozmo", "kosmo", "cause mo", "cosma", "osmo", "gismo", "smoke", "custom"
]

def fuzzy_match(user_input):
    match = get_close_matches(user_input, known_commands, n=1, cutoff=0.7)
    return match[0] if match else None

def match_wake_word(user_input):
    """Checks if the user input loosely matches 'cosmo'."""
    # Split input to check first word if phrase
    first_word = user_input.split()[0] if user_input else ""
    match = get_close_matches(first_word, WAKE_WORD_VARIATIONS, n=1, cutoff=0.6)
    return match[0] if match else None
