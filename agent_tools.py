"""
agent_tools.py - Typed Actions and Tool Schemas for Cosmo AI
Replaces hardcoded if-elif string matching with typed tool calls,
callable by LLM Function Calling and LangGraph agents.
"""

import os
import webbrowser
import pyautogui
import psutil
import pyjokes
from typing import Dict, Any, Optional, List
from spotify_player import play_song_on_spotify
from youtube_search import search_and_play_youtube
from chroma_cloud_memory import memory

# Tool Schemas for OpenAI / Groq Function Calling
TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "open_application",
            "description": "Opens a desktop application on Windows (e.g., VS Code, Chrome, Spotify, Notepad).",
            "parameters": {
                "type": "object",
                "properties": {
                    "app_name": {
                        "type": "string",
                        "description": "Name or executable of the application (e.g. 'code', 'chrome', 'spotify', 'notepad')."
                    }
                },
                "required": ["app_name"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "media_control",
            "description": "Plays music or video on Spotify or YouTube.",
            "parameters": {
                "type": "object",
                "properties": {
                    "platform": {
                        "type": "string",
                        "enum": ["spotify", "youtube"],
                        "description": "The media platform to play on."
                    },
                    "query": {
                        "type": "string",
                        "description": "Song name, artist, or YouTube video search title."
                    }
                },
                "required": ["platform", "query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "system_status",
            "description": "Retrieves real-time system metrics such as CPU usage, RAM, and battery level.",
            "parameters": {
                "type": "object",
                "properties": {
                    "metric": {
                        "type": "string",
                        "enum": ["all", "cpu", "battery", "memory"],
                        "description": "The specific metric to inspect."
                    }
                },
                "required": ["metric"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "take_screenshot",
            "description": "Captures a full screenshot of the active desktop and saves it.",
            "parameters": {
                "type": "object",
                "properties": {
                    "filename": {
                        "type": "string",
                        "description": "Optional filename, defaults to screenshot.png."
                    }
                }
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "web_navigation",
            "description": "Opens specific websites or performs a Google search.",
            "parameters": {
                "type": "object",
                "properties": {
                    "target": {
                        "type": "string",
                        "enum": ["chatgpt", "youtube", "portfolio", "google_search", "url"],
                        "description": "Target website or action."
                    },
                    "query": {
                        "type": "string",
                        "description": "URL or search query if applicable."
                    }
                },
                "required": ["target"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "save_memory",
            "description": "Stores a user preference, note, or reminder into long-term Chroma Cloud memory.",
            "parameters": {
                "type": "object",
                "properties": {
                    "memory_type": {
                        "type": "string",
                        "enum": ["preference", "note", "reminder"],
                        "description": "Whether to store a user preference, general note, or reminder."
                    },
                    "key": {
                        "type": "string",
                        "description": "A short key or subject for the memory (e.g. 'favorite_song', 'groceries')."
                    },
                    "content": {
                        "type": "string",
                        "description": "The information to remember."
                    }
                },
                "required": ["memory_type", "key", "content"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "query_memory",
            "description": "Searches Chroma Cloud long-term memory for user preferences, previous notes, or facts.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "The search query to look up in Chroma Cloud."
                    }
                },
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "tell_joke",
            "description": "Tells a programming or general joke.",
            "parameters": {
                "type": "object",
                "properties": {}
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "git_repository_info",
            "description": "Inspects git repository or GitHub commit history, author, date, and status.",
            "parameters": {
                "type": "object",
                "properties": {
                    "action": {
                        "type": "string",
                        "enum": ["last_commit", "status", "branch"],
                        "description": "Git query: 'last_commit' for recent commit details, 'status' for repo status, 'branch' for current branch."
                    }
                },
                "required": ["action"]
            }
        }
    }
]


# Tool Execution Implementations
def execute_tool(tool_name: str, args: Dict[str, Any]) -> str:
    """Dispatches a typed tool call and returns the execution result string."""
    try:
        if tool_name == "open_application":
            app = args.get("app_name", "").lower().strip()
            # Canonicalize common shortcuts
            app_map = {
                "vs code": "code",
                "vscode": "code",
                "visual studio code": "code",
                "chrome": "start chrome",
                "google chrome": "start chrome",
                "spotify": "spotify",
                "notepad": "notepad",
                "calculator": "calc",
                "terminal": "wt",
                "cmd": "start cmd"
            }
            if app in app_map:
                os.system(app_map[app])
                return f"Opened {app} successfully."

            import shutil
            import subprocess
            if shutil.which(app):
                subprocess.Popen([app], shell=True)
                return f"Opened {app} successfully."
            else:
                res = subprocess.run(["powershell", "-NoProfile", "-Command", f"Start-Process '{app}'"],
                                     capture_output=True, text=True)
                if res.returncode != 0:
                    return f"Could not find or open application '{app}'. Please verify it is installed."
                return f"Opened {app} successfully."

        elif tool_name == "git_repository_info":
            import subprocess
            action = args.get("action", "last_commit")
            try:
                if action == "last_commit":
                    res = subprocess.run(
                        ["git", "log", "-1", "--pretty=format:Commit %h by %an (%ad): %s", "--date=relative"],
                        capture_output=True, text=True, check=True
                    )
                    out = res.stdout.strip()
                    return f"Your last git commit was: {out}" if out else "No commits found in this repository."
                elif action == "status":
                    res = subprocess.run(["git", "status", "-s"], capture_output=True, text=True, check=True)
                    out = res.stdout.strip()
                    return f"Git status:\n{out}" if out else "Git working directory is clean."
                elif action == "branch":
                    res = subprocess.run(["git", "branch", "--show-current"], capture_output=True, text=True, check=True)
                    return f"Current git branch is {res.stdout.strip()}."
                return f"Unknown git action '{action}'."
            except Exception as e:
                return f"Unable to inspect git repository: {e}"

        elif tool_name == "media_control":
            platform = args.get("platform", "").lower()
            query = args.get("query", "").strip()
            if platform == "spotify":
                success, msg = play_song_on_spotify(query)
                if success:
                    return msg
                else:
                    # Automatic resilient fallback to YouTube
                    search_and_play_youtube(query)
                    return f"Spotify unavailable ({msg}). Playing '{query}' on YouTube instead."
            elif platform == "youtube":
                search_and_play_youtube(query)
                return f"Searching and playing '{query}' on YouTube."
            return f"Unknown media platform '{platform}'."

        elif tool_name == "system_status":
            cpu = psutil.cpu_percent()
            battery = psutil.sensors_battery()
            mem = psutil.virtual_memory()

            status = [f"CPU usage is at {cpu}%."]
            if battery:
                status.append(f"Battery is at {battery.percent}% ({'charging' if battery.power_plugged else 'discharging'}).")
            status.append(f"RAM usage is at {mem.percent}%.")
            return " ".join(status)

        elif tool_name == "take_screenshot":
            filename = args.get("filename", "screenshot.png")
            pyautogui.screenshot().save(filename)
            return f"Screenshot saved to {filename}."

        elif tool_name == "web_navigation":
            target = args.get("target")
            query = args.get("query", "")
            if target == "chatgpt":
                webbrowser.open("https://chatgpt.com/?model=auto")
                return "Opened ChatGPT."
            elif target == "youtube":
                if query:
                    import urllib.parse
                    webbrowser.open(f"https://www.youtube.com/results?search_query={urllib.parse.quote(query)}")
                    return f"Searching YouTube for '{query}'."
                else:
                    webbrowser.open("https://www.youtube.com")
                    return "Opened YouTube."
            elif target == "portfolio":
                webbrowser.open("https://lakshyadharkar.netlify.app")
                return "Opened portfolio."
            elif target == "google_search" and query:
                import urllib.parse
                webbrowser.open(f"https://www.google.com/search?q={urllib.parse.quote(query)}")
                return f"Searched Google for '{query}'."
            elif target == "url" and query:
                url = query if query.startswith("http") else f"https://{query}"
                webbrowser.open(url)
                return f"Navigated to {url}."
            return "Web action executed."

        elif tool_name == "save_memory":
            mtype = args.get("memory_type", "note")
            key = args.get("key", "user_data")
            content = args.get("content", "")
            if mtype == "preference":
                memory.save_preference(key, content)
                return f"Remembered preference for '{key}' in Chroma Cloud."
            else:
                memory.save_note(f"{key}: {content}", category=mtype)
                return f"Saved {mtype} '{key}' in Chroma Cloud."

        elif tool_name == "query_memory":
            query = args.get("query", "")
            results = memory.get_memory_context(query)
            if results:
                return f"Found in Chroma Cloud memory:\n{results}"
            return f"No specific memories found in Chroma Cloud for '{query}'."

        elif tool_name == "tell_joke":
            return pyjokes.get_joke()

        else:
            return f"Unrecognized tool '{tool_name}'."

    except Exception as e:
        return f"Error executing tool '{tool_name}': {str(e)}"
