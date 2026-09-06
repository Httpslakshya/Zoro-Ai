"""
pro_agent.py - Cosmo Pro Agent Powered by LangGraph Multi-Agent Architecture
Coordinates Supervisor, Planner, Specialized Executors, and Verifier loop with Eel UI integration.
"""

import threading
import logging
from agent_graph import run_cosmo_agent

# Try importing eel if available in UI mode
try:
    import eel
except ImportError:
    eel = None

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")


class ProAgent:
    def __init__(self, speak_func):
        self.speak = speak_func
        self.is_active = False
        self.current_goal = ""
        self.stop_flag = False

    def set_goal(self, goal: str):
        self.current_goal = goal
        self.stop_flag = False
        self.is_active = True
        
        # Run in separate thread to prevent blocking main UI/voice loop
        threading.Thread(target=self._agent_loop, daemon=True).start()

    def stop(self):
        self.stop_flag = True
        self.is_active = False

    def _agent_loop(self):
        self.speak(f"Processing goal: {self.current_goal}")
        if eel:
            try:
                eel.updateStatus("Agent Active...")
                eel.addSysLog("agent", f"Goal: {self.current_goal}")
            except Exception:
                pass

        try:
            # Delegate to LangGraph Multi-Agent Graph (Supervisor -> Planner -> Executor -> Verifier)
            response = run_cosmo_agent(self.current_goal)
            self.speak(response)

            if eel:
                try:
                    eel.updateStatus("Online")
                    eel.addSysLog("agent", f"Result: {response}")
                except Exception:
                    pass

        except Exception as e:
            logging.error(f"[ProAgent] Error: {e}")
            self.speak("I encountered an issue while processing the goal.")
            if eel:
                try:
                    eel.updateStatus("Error")
                except Exception:
                    pass

        self.is_active = False
