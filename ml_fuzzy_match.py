from difflib import get_close_matches

WAKE_WORD_VARIATIONS = [
    "cosmo", "cosmos", "cozmo", "kosmo", "cause mo", "cosma", "osmo", "gismo", "custom"
]

def extract_wake_word(user_input: str):
    """
    Checks if user_input contains the wake word ('Cosmo' or close variant).
    Returns (True, remaining_command) if matched, else (False, user_input).
    Supports:
    - 'Cosmo' -> (True, '')
    - 'Cosmo open youtube' -> (True, 'open youtube')
    - 'Hey Cosmo play some music' -> (True, 'play some music')
    """
    if not user_input:
        return False, ""

    text = user_input.strip().lower()
    words = text.split()

    for i, word in enumerate(words):
        matches = get_close_matches(word, WAKE_WORD_VARIATIONS, n=1, cutoff=0.7)
        if matches:
            remaining = " ".join(words[i+1:]).strip()
            return True, remaining

    return False, text

PRO_MODE_VARIATIONS = [
    "pro mode", "promode", "pro mod", "pro model", "agent mode",
    "true mood", "pause move", "proboard", "lets move", "let's move",
    "go smooth", "bro mode", "raw mode"
]

def is_pro_mode_trigger(user_input: str) -> bool:
    """Checks if the user command is requesting Pro Mode or an acoustic variant."""
    if not user_input:
        return False
    text = user_input.strip().lower().rstrip(".!?,")
    
    # Exact or substring check
    if any(var in text for var in ["pro mode", "promode", "agent mode", "pro mod"]):
        return True
    
    # Known acoustic mis-transcriptions
    if text in PRO_MODE_VARIATIONS:
        return True
        
    # Fuzzy match on the whole command or phrases
    matches = get_close_matches(text, PRO_MODE_VARIATIONS, n=1, cutoff=0.75)
    return bool(matches)

def is_exit_pro_mode(user_input: str) -> bool:
    """Checks if the user wants to leave Pro Mode."""
    if not user_input:
        return False
    text = user_input.strip().lower()
    return any(p in text for p in ["exit pro mode", "stop pro mode", "normal mode", "standard mode", "disable pro mode"])

def match_wake_word(user_input: str):
    """Legacy helper for backward compatibility."""
    found, _ = extract_wake_word(user_input)
    return found
