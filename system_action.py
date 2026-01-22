import webbrowser
import os
import pyautogui
import psutil
import pyjokes
from spotify_player import play_song_on_spotify
from youtube_search import search_and_play_youtube
from tts import speak
import time
from gemini_module import deep_thought


def type_and_enter(text):
    """Types text and presses enter."""
    pyautogui.write(text)
    pyautogui.press('enter')



def process_command(command):
    command = command.lower()

    # Open VS Code
    if "open code" in command or "open vs code" in command:
        speak("Opening Visual Studio Code.")
        os.system("code")
        return True

    # Screenshot
    elif "screenshot" in command:
        screenshot = pyautogui.screenshot()
        screenshot.save("screenshot.png")
        speak("Screenshot taken and saved.")
        return True

    # CPU Info
    elif "cpu" in command or "system info" in command:
        usage = psutil.cpu_percent()
        battery = psutil.sensors_battery()
        speak(f"CPU is at {usage} percent.")
        speak(f"Battery is at {battery.percent} percent.")
        return True

    # Gemini deep thought (if starts with "zoro search")
    elif command.startswith("zoro search"):
        topic = command.replace("zoro search", "", 1).strip()
        if topic:
            speak(f"Deep thinking about {topic}...")
            result = deep_thought(f"Answer briefly : {topic}")
            speak(result)
        else:
            speak("You said zoro search, but didn't mention what to search for.")
        return True

    # YouTube search (if contains "search ... on youtube")
    elif "search" in command and "youtube" in command:
        query = command.replace("search", "").replace("on youtube", "").strip()
        if query:
            speak(f"Searching {query} on YouTube.")
            search_and_play_youtube(query)
        else:
            speak("What should I search on YouTube?")
        return True

    # Gemini general search (if just says "search ...")
    # elif command.startswith("search "):
    #     topic = command.replace("search", "", 1).strip()
    #     if topic:
    #         speak(f"Deep thinking about {topic}...")
    #         result = deep_thought(f"Answer briefly: {topic}")
    #         speak(result)
    #     else:
    #         speak("You said search, but didn't mention what to search for.")
    #     return True

    # Jokes
    elif "joke" in command:
        joke = pyjokes.get_joke()
        speak(joke)
        return True

    # Open specific websites
    elif "open youtube" in command:
        speak("Opening YouTube.")
        webbrowser.open("https://www.youtube.com")
        return True
    elif "portfolio" in command:
        speak("Opening Lakshya portfolio.")
        webbrowser.open("https://lakshyadharkar.netlify.app")
        return True
    elif "open chat gpt" in command:
        speak("Opening ChatGPT.")
        webbrowser.open("https://chatgpt.com/?model=auto")
        return True
    elif "open chrome" in command:
        speak("Opening Chrome.")
        os.system("start chrome")  # Works on Windows
        return True

    # Spotify Search
    elif "play on spotify" in command or "spotify" in command:
        query = command.replace("play on spotify", "").replace("spotify", "").strip()
        if query:
            speak(f"Searching {query} on Spotify.")
            play_song_on_spotify(query)
        else:
            speak("What should I play on Spotify?")
        return True

    # Unrecognized command
    else:
        speak("Sorry, I can't do that now.")
        return False
