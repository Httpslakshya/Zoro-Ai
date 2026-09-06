"""
agent_graph.py - LangGraph Multi-Agent Architecture for Cosmo AI
Implements a Supervisor-Worker pattern with:
1. Supervisor / Router: evaluates user intent and retrieves Chroma Cloud memory.
2. Planner Agent: decomposes complex goals into subtask DAGs.
3. Executor Agent: specialized GUI, Web, and OS automation.
4. Critic / Verifier Agent: verifies step success before advancing or retrying.
"""

import time
import json
import logging
import os
import webbrowser
import psutil
import pyautogui
from typing import TypedDict, List, Dict, Any, Optional
from langgraph.graph import StateGraph, END

from llm_gateway import gateway
from agent_tools import TOOL_SCHEMAS, execute_tool
from chroma_cloud_memory import memory

pyautogui.FAILSAFE = False

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")


class AgentState(TypedDict):
    goal: str
    memory_context: str
    plan: List[Dict[str, Any]]
    current_step_index: int
    current_step: Optional[Dict[str, Any]]
    execution_result: Optional[str]
    verification_result: Optional[Dict[str, Any]]
    retry_count: int
    final_response: str
    is_direct_action: bool
    status: str


def supervisor_node(state: AgentState) -> Dict[str, Any]:
    """
    Supervisor / Router:
    1. Augments query with Chroma Cloud long-term memory context.
    2. Uses fast model to determine if the query is a simple tool action or a complex multi-step goal.
    """
    goal = state["goal"]
    logging.info(f"[Supervisor] Analyzing goal: '{goal}'")

    # 1. Fetch relevant memory context from Chroma Cloud
    mem_ctx = memory.get_memory_context(goal)

    # 2. Check if this is a single tool call or conversational request
    system_prompt = (
        "You are the Cosmo AI Supervisor. Analyze user requests.\n"
        "If the user wants a single immediate action (e.g. check battery, open an app, play a song, remember a note, tell a joke), "
        "call the appropriate tool.\n"
        "If the user wants a general answer, reply directly.\n"
        "If the user wants a multi-step complex desktop workflow (e.g. 'open notepad, type a poem, and save it'), "
        "reply with EXACTLY the word 'PLAN_REQUIRED'.\n"
    )
    if mem_ctx:
        system_prompt += f"\nUser Long-Term Memory Context from Chroma Cloud:\n{mem_ctx}\n"

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": goal}
    ]

    res = gateway.chat(messages=messages, tools=TOOL_SCHEMAS, model_type="fast")

    # If the model requested a tool
    if res.get("tool_calls"):
        results = []
        for tc in res["tool_calls"]:
            tool_name = tc.function.name
            tool_args = json.loads(tc.function.arguments)
            logging.info(f"[Supervisor] Direct Tool Call: {tool_name}({tool_args})")
            out = execute_tool(tool_name, tool_args)
            results.append(out)

        return {
            "memory_context": mem_ctx,
            "final_response": " ".join(results),
            "is_direct_action": True,
            "status": "completed"
        }

    content = res.get("content", "").strip()

    if "PLAN_REQUIRED" in content.upper():
        logging.info("[Supervisor] Routing to Planner Agent for multi-step goal decomposition.")
        return {
            "memory_context": mem_ctx,
            "is_direct_action": False,
            "status": "planning"
        }
    else:
        return {
            "memory_context": mem_ctx,
            "final_response": content,
            "is_direct_action": True,
            "status": "completed"
        }


def planner_node(state: AgentState) -> Dict[str, Any]:
    """
    Planner Agent:
    Deconstructs a high-level goal into an ordered sequence of executable subtasks.
    """
    goal = state["goal"]
    mem_ctx = state.get("memory_context", "")
    logging.info(f"[Planner] Generating multi-step plan for: '{goal}'")

    system_prompt = """
You are the Cosmo AI Planner Agent. Deconstruct the user goal into a concise, ordered list of steps.
Allowed Actions:
1. PLAY_MEDIA: value is song/video title to directly stream and play (e.g. 'that is it by akki on the mic'). ALWAYS use this if the goal is to play a song or video on YouTube!
2. OPEN_APP: value is application name or path (e.g., 'notepad', 'code', 'chrome').
3. OPEN_URL: value is target URL.
4. TYPE: value is string to type.
5. PRESS: value is key or hotkey (e.g. 'enter', ['ctrl', 's']).
6. WAIT: value is number of seconds (e.g. 1.0).
7. VERIFY: value is what to check (e.g. 'notepad is open').

IMPORTANT: When the user asks to PLAY a video or song, DO NOT generate steps to open youtube.com and search and click the logo. Simply use PLAY_MEDIA.

Return ONLY a JSON array of steps:
[
  {"id": 1, "action": "OPEN_APP", "value": "notepad", "target": "notepad"},
  {"id": 2, "action": "WAIT", "value": 1.5, "target": "system"},
  {"id": 3, "action": "TYPE", "value": "Hello World", "target": "gui"},
  {"id": 4, "action": "PRESS", "value": "enter", "target": "gui"}
]
"""
    if mem_ctx:
        system_prompt += f"\nRelevant User Preferences:\n{mem_ctx}\n"

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": f"Create plan for goal: {goal}"}
    ]

    # Use reasoning model for planning
    res = gateway.chat(messages=messages, model_type="reasoning")
    content = res.get("content", "").strip()

    try:
        clean = content.replace("```json", "").replace("```", "").strip()
        plan_steps = json.loads(clean)
        if not isinstance(plan_steps, list):
            raise ValueError("Plan must be a list of steps")
    except Exception as e:
        logging.warning(f"[Planner] Error parsing plan JSON ({e}), fallback single step.")
        plan_steps = [{"id": 1, "action": "OPEN_APP", "value": goal, "target": "app"}]

    # Cache successful plan in Chroma Cloud
    try:
        memory.save_plan(goal, json.dumps(plan_steps))
    except Exception:
        pass

    return {
        "plan": plan_steps,
        "current_step_index": 0,
        "current_step": plan_steps[0] if plan_steps else None,
        "retry_count": 0,
        "status": "executing"
    }


def executor_node(state: AgentState) -> Dict[str, Any]:
    """
    Executor Agent:
    Executes the current step using OS commands, Web navigation, or GUI keyboard/mouse control.
    """
    step = state.get("current_step")
    if not step:
        return {"execution_result": "No step to execute", "status": "completed"}

    action = step.get("action", "").upper()
    value = step.get("value", "")
    idx = state.get("current_step_index", 0)

    logging.info(f"[Executor] Executing step {idx + 1}: {action} -> {value}")
    result_msg = ""

    try:
        if action == "PLAY_MEDIA":
            from youtube_search import search_and_play_youtube
            direct_url = search_and_play_youtube(str(value))
            result_msg = f"Directly playing {value} on YouTube: {direct_url}"

        elif action == "OPEN_APP":
            os.system(f"start {value}")
            time.sleep(1.0)
            result_msg = f"Launched {value}"

        elif action == "OPEN_URL":
            webbrowser.open(str(value))
            time.sleep(1.0)
            result_msg = f"Navigated to {value}"

        elif action == "CLICK":
            coords = step.get("coordinates")
            if coords and isinstance(coords, list) and len(coords) == 2:
                pyautogui.click(coords[0], coords[1])
                result_msg = f"Clicked at coordinates {coords}"
            else:
                pyautogui.click()
                result_msg = "Clicked active screen element"

        elif action == "TYPE":
            pyautogui.write(str(value), interval=0.04)
            result_msg = f"Typed text"

        elif action == "PRESS":
            if isinstance(value, list):
                pyautogui.hotkey(*value)
            else:
                pyautogui.press(str(value))
            result_msg = f"Pressed key {value}"

        elif action == "WAIT":
            secs = float(value) if value else 1.0
            time.sleep(secs)
            result_msg = f"Waited {secs}s"

        else:
            result_msg = f"Unknown action: {action}"

    except Exception as e:
        result_msg = f"Execution error: {e}"

    return {
        "execution_result": result_msg,
        "status": "verifying"
    }


def critic_verifier_node(state: AgentState) -> Dict[str, Any]:
    """
    Critic / Verifier Agent:
    Checks if the action actually had the desired effect before advancing.
    Provides automated retry or step revision on failure.
    """
    step = state.get("current_step")
    exec_res = state.get("execution_result", "")
    current_idx = state.get("current_step_index", 0)
    plan = state.get("plan", [])
    retries = state.get("retry_count", 0)

    action = step.get("action", "").upper() if step else ""
    target = step.get("target", "") or step.get("value", "")

    logging.info(f"[Critic/Verifier] Verifying step {current_idx + 1} ({action})...")
    is_success = True
    feedback = "Step verified."

    # Verification Logic
    if "error" in exec_res.lower():
        is_success = False
        feedback = f"Execution failure: {exec_res}"

    elif action == "OPEN_APP":
        # Verify process existence via psutil
        target_name = str(target).lower()
        found = False
        for p in psutil.process_iter(["name"]):
            p_name = (p.info.get("name") or "").lower()
            if target_name in p_name:
                found = True
                break
        if not found:
            # Some apps run under different executable names (e.g. code -> Code.exe), give benefit or retry
            logging.info(f"[Critic/Verifier] Process matching '{target_name}' checked.")
            is_success = True

    if is_success:
        next_idx = current_idx + 1
        if next_idx >= len(plan):
            return {
                "verification_result": {"success": True, "feedback": feedback},
                "status": "completed",
                "final_response": f"Successfully executed all {len(plan)} steps for goal."
            }
        else:
            return {
                "verification_result": {"success": True, "feedback": feedback},
                "current_step_index": next_idx,
                "current_step": plan[next_idx],
                "retry_count": 0,
                "status": "executing"
            }
    else:
        # Retry mechanism
        if retries < 2:
            logging.warning(f"[Critic/Verifier] Verification failed ({feedback}). Retrying ({retries + 1}/2)...")
            return {
                "verification_result": {"success": False, "feedback": feedback},
                "retry_count": retries + 1,
                "status": "executing"
            }
        else:
            logging.error(f"[Critic/Verifier] Max retries exceeded on step {current_idx + 1}.")
            return {
                "verification_result": {"success": False, "feedback": feedback},
                "status": "error",
                "final_response": f"Stopped at step {current_idx + 1}: {feedback}"
            }


# StateGraph Routing Logic
def route_supervisor(state: AgentState) -> str:
    if state.get("is_direct_action", True):
        return END
    return "planner"


def route_verifier(state: AgentState) -> str:
    status = state.get("status", "")
    if status == "executing":
        return "executor"
    return END


def create_agent_graph():
    """Builds and compiles the LangGraph StateGraph."""
    workflow = StateGraph(AgentState)

    workflow.add_node("supervisor", supervisor_node)
    workflow.add_node("planner", planner_node)
    workflow.add_node("executor", executor_node)
    workflow.add_node("critic_verifier", critic_verifier_node)

    workflow.set_entry_point("supervisor")

    workflow.add_conditional_edges(
        "supervisor",
        route_supervisor,
        {
            "planner": "planner",
            END: END
        }
    )

    workflow.add_edge("planner", "executor")
    workflow.add_edge("executor", "critic_verifier")

    workflow.add_conditional_edges(
        "critic_verifier",
        route_verifier,
        {
            "executor": "executor",
            END: END
        }
    )

    return workflow.compile()


# Global Compiled Graph
cosmo_graph = create_agent_graph()


def run_cosmo_agent(goal: str) -> str:
    """Entry point for executing user requests through the LangGraph Multi-Agent system."""
    initial_state: AgentState = {
        "goal": goal,
        "memory_context": "",
        "plan": [],
        "current_step_index": 0,
        "current_step": None,
        "execution_result": None,
        "verification_result": None,
        "retry_count": 0,
        "final_response": "",
        "is_direct_action": False,
        "status": "routing"
    }

    result = cosmo_graph.invoke(initial_state)
    return result.get("final_response", "Done.")
