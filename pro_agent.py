import threading
import time
import pyautogui
import json
import logging
import eel
import os
import webbrowser
from gemini_module import generate_execution_plan

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

class ProAgent:
    def __init__(self, speak_func):
        self.speak = speak_func
        self.is_active = False
        self.current_goal = ""
        self.stop_flag = False

    def set_goal(self, goal):
        self.current_goal = goal
        self.stop_flag = False
        self.is_active = True
        
        # Start the Agent Loop in a separate thread so it doesn't block main voice loop
        threading.Thread(target=self._agent_loop, daemon=True).start()

    def stop(self):
        self.stop_flag = True
        self.is_active = False

    def _agent_loop(self):
        self.speak(f"Planning: {self.current_goal}")
        eel.updateStatus("Agent Planning...")
        
        # 1. Generate High-Level Plan (One-Shot)
        try:
            plan_json = generate_execution_plan(self.current_goal)
            logging.info(f"Agent Plan: {plan_json}")
            
            plan_steps = json.loads(plan_json)
            
            if not isinstance(plan_steps, list):
                raise ValueError("Plan must be a list of steps")
                
        except Exception as e:
            logging.error(f"Planning Error: {e}")
            self.speak("I couldn't generate a plan for that goal.")
            eel.updateStatus("Error")
            self.is_active = False
            return

        # 2. Execute Plan
        self.speak(f"Executing plan with {len(plan_steps)} steps.")
        eel.updateStatus("Agent Executing...")
        
        for i, step in enumerate(plan_steps):
            if self.stop_flag:
                self.speak("Agent stopped.")
                break
                
            action = step.get("action", "").upper()
            value = step.get("value", "")
            
            eel.updateStatus(f"Step {i+1}: {action} {value}")
            eel.addSysLog('agent', f"{action}: {value}")
            print(f"Executing: {action} -> {value}")
            
            try:
                self._execute_step(action, value)
            except Exception as e:
                logging.error(f"Execution Error at step {i+1}: {e}")
                eel.addSysLog('agent', f"Error: {e}")
                # Continue or break? Let's break for safety.
                self.speak("I encountered an error executing the plan.")
                break
                
            # Small delay between steps
            time.sleep(0.5)

        if not self.stop_flag:
            eel.updateStatus("Online")
            # If the last step wasn't a completion message, maybe just say done is good?
            # Or reliance on the "COMPLETED" primitive.
        
        self.is_active = False

    def _execute_step(self, action, value):
        if action == "OPEN_APP":
            # Simple start command. 
            # Note: 'start' in Windows works for known apps or paths.
            # Safety: Sanitize input needed? For now, trust LLM.
            os.system(f"start {value}")
            
        elif action == "OPEN_URL":
            webbrowser.open(value)
            
        elif action == "TYPE":
            # Pyautogui write
            pyautogui.write(str(value), interval=0.05)
            
        elif action == "PRESS":
            # Value can be string "enter" or list ["ctrl", "t"]
            if isinstance(value, list):
                pyautogui.hotkey(*value)
            else:
                pyautogui.press(value)
                
        elif action == "WAIT":
            # Value should be seconds
            try:
                time.sleep(float(value))
            except:
                time.sleep(1)
                
        elif action == "COMPLETED":
            self.speak(value)
            
        else:
            logging.warning(f"Unknown action: {action}")
