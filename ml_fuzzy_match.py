from difflib import get_close_matches

# Add more commands here later as needed
known_commands = ["zoro", "screenshot", "cpu", "joke", "translate", "stop"]

def fuzzy_match(user_input):
    match = get_close_matches(user_input, known_commands, n=1, cutoff=0.7)
    return match[0] if match else None
