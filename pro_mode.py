import pyautogui
import time
import json
import os
from gemini_module import analyze_image

TEMP_SCREENSHOT = "pro_mode_view.png"

def capture_screen():
    screenshot = pyautogui.screenshot()
    screenshot.save(TEMP_SCREENSHOT)
    return TEMP_SCREENSHOT

def execute_action(action_data):
    """
    Executes action based on JSON data.
    Expected format: {"action": "click"|"type", "coordinates": [x, y], "text": "optional"}
    """
    try:
        if action_data.get("action") == "click":
            coords = action_data.get("coordinates")
            if coords:
                # Coordinates from Gemini are often 0-1000 scaled. 
                # We need to map them to actual screen resolution.
                screen_width, screen_height = pyautogui.size()
                
                # Check if coordinates are normalized (0-1000) or absolute
                # Gemini usually handles spatial understanding reasonably well, but let's assume 
                # we ask for specific normalized coordinates in the prompt.
                
                # For now, let's assume Gemini returns [y, x] in 0-1000 scale to be safe or 
                # we ask it specifically for 2D bbox center.
                
                # Let's try a simpler approach first: Click purely based on Gemini's guess.
                # If Gemini returns [x, y] in 0-1000 scale:
                target_x = int(coords[0] * screen_width / 1000)
                target_y = int(coords[1] * screen_height / 1000)
                
                pyautogui.moveTo(target_x, target_y, duration=0.5)
                pyautogui.click()
                print(f"Clicked at {target_x}, {target_y}")
                return "Clicked completed."
        
        elif action_data.get("action") == "type":
            text = action_data.get("text")
            if text:
                pyautogui.write(text, interval=0.05)
                pyautogui.press('enter')
                return f"Typed: {text}"
                
    except Exception as e:
        return f"Failed to execute action: {e}"
        
    return "No valid action found."

def handle_pro_command(command):
    print(f"Pro Mode: Processing '{command}'...")
    
    # 1. Capture Screen
    img_path = capture_screen()
    
    # 2. Construct Prompt
    # We ask for JSON specifically
    prompt = f"""
    You are an AI GUI agent controlling a computer. 
    The user command is: "{command}"
    
    Analyze the screenshot. Find the UI element relevant to the command.
    Return a JSON object with the following structure:
    {{
      "action": "click" or "type",
      "coordinates": [x, y],  // x and y should be 0-1000 scaled integers based on the image size. [0,0] is top-left.
      "text": "text to type if action is type"
    }}
    
    Important:
    - If the user wants to click something (like a video, button, icon), provide center coordinates of that element.
    - If the user wants to type/message, first find the input field, click it (so return "click" action first? No, handle one step).
    - Actually, for typing, usually we need to click first. But if the command is "message xyz", assume focus is there or just type.
    - If the user asks to "play xyz", look for that text on screen and click it.
    
    ONLY RETURN JSON. No markdown formatting.
    """
    
    # 3. Get Analysis
    result = analyze_image(prompt, img_path)
    print(f"Gemini Vision Result: {result}")
    
    # 4. Parse JSON
    try:
        # Clean up code blocks if present
        clean_result = result.replace("```json", "").replace("```", "").strip()
        action_data = json.loads(clean_result)
        
        # 5. Execute
        msg = execute_action(action_data)
        return msg
        
    except json.JSONDecodeError:
        return f"Error parsing AI response: {result}"
    except Exception as e:
        return f"Pro mode error: {e}"
