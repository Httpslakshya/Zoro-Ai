# Implementation Plan - Cosmo Pro Mode & Cleanup

## Goal
1.  **Cleanup**: Remove all wake words except "Cosmo". Remove "Zoro" legacy code.
2.  **Pro Mode**: Implement visual screen interaction.
    -   Capture Screenshot.
    -   Analyze with Gemini Vision.
    -   Execute Click/Type actions.

## Changes

### 1. Cleanup `ml_fuzzy_match.py`
-   Remove "zoro" from `known_commands`.
-   Keep only `match_wake_word` focusing on Cosmo variations.

### 2. Update `gemini_module.py`
-   Add `analyze_image(prompt, image_path)` function.
-   Ensure it returns structured data (JSON or coordinate string) for automation.

### 3. Create `pro_mode.py`
-   `capture_screen()`: Returns path to temp screenshot.
-   `handle_pro_command(command)`:
    -   Calls `capture_screen()`.
    -   Calls `gemini_module.analyze_image`.
    -   Parses result (e.g., `{"action": "click", "x": 500, "y": 300}`).
    -   Executes action using `pyautogui`.

### 4. Update `main.py`
-   Remove "zoro" logic block.
-   Add `pro_mode` state toggle ("Switch to pro mode", "Switch to normal mode").
-   Route commands in Pro Mode to `pro_mode.handle_pro_command`.

## Vision Prompt Strategy
We will ask Gemini to act as a GUI agent:
"You are a GUI automation agent. User wants to: '{command}'. Here is the screen. Return a JSON object with `action` (click/type), `coordinates` [x, y] (0-1000 scale), and `text` (if typing). If unsure, return error."
