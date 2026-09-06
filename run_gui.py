"""
run_gui.py - Cosmo AI Desktop GUI & Voice System
Runs the Sci-Fi Cyberpunk HUD (Eel) alongside the main voice loop.
Uses the exact same synchronous, rock-solid voice pipeline as main.py (Single voice, zero audio echo).
"""

import os
import sys
import time
import io
import logging
import pyttsx3
import speech_recognition as sr
import pygame
import webbrowser
import eel
from dotenv import load_dotenv

load_dotenv()

# Filter noise logs
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("chromadb").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)
logging.getLogger("urllib3").setLevel(logging.WARNING)

from llm_gateway import gateway
from agent_graph import run_cosmo_agent
from ml_fuzzy_match import extract_wake_word, is_pro_mode_trigger, is_exit_pro_mode
from system_action import type_and_enter

# Initialize Audio and TTS
pygame.mixer.init()
engine = pyttsx3.init()
try:
    voices = engine.getProperty('voices')
    if voices:
        engine.setProperty('voice', voices[0].id)
except Exception:
    pass

HELLO_AUDIO = r"voice\whats your order.mp3"
ROGER_AUDIO = r"voice\roger.mp3"

study_mode = False
pro_mode = False
is_awake = False
last_interaction_time = 0
SESSION_TIMEOUT = 25
is_gui_running = False


def play_audio(file_path):
    """Plays audio file and waits until finished before recording or speaking."""
    if os.path.exists(file_path):
        try:
            pygame.mixer.music.load(file_path)
            pygame.mixer.music.play()
            while pygame.mixer.music.get_busy():
                pygame.time.Clock().tick(10)
        except Exception:
            pass


def speak(text: str):
    """Speaks with pyttsx3 (Single Voice) and updates the Sci-Fi GUI."""
    print(f"🤖 Cosmo: {text}")

    # Update GUI status and terminal log
    if is_gui_running:
        try:
            eel.showResponse(text)
            eel.updateStatus("Speaking...")
        except Exception:
            pass

    # Speak synchronously through pyttsx3 so microphone never records output voice
    try:
        engine.say(text)
        engine.runAndWait()
    except Exception as e:
        print(f"[TTS Error] {e}")

    # Reset GUI status
    if is_gui_running:
        try:
            eel.updateStatus("ALERT MODE" if pro_mode else "Online")
        except Exception:
            pass


def listen():
    """Captures microphone audio using exact same logic as main.py."""
    recognizer = sr.Recognizer()
    recognizer.dynamic_energy_threshold = True

    with sr.Microphone() as source:
        print("\n🎤 Listening...")
        if is_gui_running:
            try:
                eel.updateStatus("Listening...")
            except Exception:
                pass

        recognizer.adjust_for_ambient_noise(source, duration=0.6)
        audio = recognizer.listen(source, timeout=8, phrase_time_limit=12)

    # 1. Primary STT: Ultra-fast Groq Whisper Turbo (<250ms)
    try:
        wav_bytes = audio.get_wav_data()
        buffer = io.BytesIO(wav_bytes)
        buffer.name = "audio.wav"
        text = gateway.transcribe_audio(buffer)
        if text:
            clean = text.strip()
            if clean.lower() not in ["thank you.", "thank you", "you", "bye.", "okay.", "so"]:
                print(f"🗣️ User: {clean}")
                return clean.lower()
    except Exception:
        pass

    # 2. Fallback STT: Google Speech Recognition
    try:
        command = recognizer.recognize_google(audio, language='en-in')
        print(f"🗣️ User (Google): {command}")
        return command.lower()
    except Exception:
        return ""


@eel.expose
def receive_text_input(text: str):
    """Handles text commands typed directly into the GUI command input."""
    global is_awake, last_interaction_time, pro_mode, study_mode
    clean_text = text.strip()
    if not clean_text:
        return

    print(f"[GUI Input] {clean_text}")
    is_awake = True
    last_interaction_time = time.time()

    # Check for Pro Mode
    if is_pro_mode_trigger(clean_text):
        pro_mode = True
        play_audio(ROGER_AUDIO)
        try:
            eel.setMode('pro')
            eel.updateStatus("ALERT MODE ACTIVE")
        except Exception:
            pass
        speak("Pro Agent Mode activated. What is your multi-step goal?")
        return

    # Check for Exit Pro Mode
    if is_exit_pro_mode(clean_text):
        pro_mode = False
        play_audio(ROGER_AUDIO)
        try:
            eel.setMode('normal')
            eel.updateStatus("Online")
        except Exception:
            pass
        speak("Exited Pro mode. Back to standard mode.")
        return

    # Process through Agent Graph
    try:
        if is_gui_running:
            eel.updateStatus("Agent Working...")
            eel.addSysLog('agent', f"Goal: {clean_text}")

        response = run_cosmo_agent(clean_text)
        speak(response)
    except Exception as e:
        print(f"[Agent Error] {e}")
        speak("I encountered an issue executing that command.")


def main():
    global is_gui_running, is_awake, last_interaction_time, pro_mode, study_mode

    # Initialize Eel GUI
    gui_dir = os.path.join(os.path.dirname(__file__), "gui")
    eel.init(gui_dir)

    print("🚀 Cosmo Sci-Fi Desktop GUI Starting...")
    try:
        # Non-blocking GUI start (Eel runs server in background thread, voice runs on main thread)
        eel.start("index.html", size=(1280, 800), port=8000, block=False)
        is_gui_running = True
        time.sleep(1.0)
    except Exception as e:
        print(f"GUI launch notice: {e}")

    speak("Cosmo Multi-Agent System Online. Say 'Cosmo' to start.")

    try:
        while True:
            try:
                command = listen()
            except sr.WaitTimeoutError:
                command = ""
            except Exception:
                command = ""

            now = time.time()

            # Session timeout check
            if is_awake and (now - last_interaction_time > SESSION_TIMEOUT):
                is_awake = False
                speak("Going to sleep. Say 'Cosmo' whenever you need me.")

            if not command:
                continue

            has_wake_word, remaining_command = extract_wake_word(command)

            if not is_awake:
                if has_wake_word:
                    is_awake = True
                    last_interaction_time = time.time()

                    if not remaining_command:
                        play_audio(HELLO_AUDIO)
                        speak("Hello boss, how can I help you?")
                        continue
                    else:
                        command_to_process = remaining_command
                else:
                    continue
            else:
                last_interaction_time = time.time()
                command_to_process = remaining_command if has_wake_word else command

            # Mirror spoken command to GUI terminal log
            if is_gui_running:
                try:
                    eel.addSysLog('user', command_to_process)
                except Exception:
                    pass

            # Exit / Sleep
            if command_to_process in ["stop", "exit", "sleep", "go to sleep", "be quiet", "shut up", "bye"]:
                play_audio(ROGER_AUDIO)
                is_awake = False
                pro_mode = False
                if is_gui_running:
                    try:
                        eel.setMode('normal')
                    except Exception:
                        pass
                speak("Going to sleep. Have a great day!")
                continue

            # Pro Mode Trigger
            if is_pro_mode_trigger(command_to_process):
                pro_mode = True
                play_audio(ROGER_AUDIO)
                if is_gui_running:
                    try:
                        eel.setMode('pro')
                        eel.updateStatus("ALERT MODE")
                    except Exception:
                        pass

                cleaned_goal = command_to_process
                for trigger in ["pro mode", "promode", "agent mode", "pro mod"]:
                    if trigger in cleaned_goal:
                        cleaned_goal = cleaned_goal.replace(trigger, "").strip()

                if cleaned_goal:
                    command_to_process = cleaned_goal
                else:
                    speak("Pro Agent Mode activated. What is your multi-step goal?")
                    continue

            # Exit Pro Mode
            if is_exit_pro_mode(command_to_process):
                pro_mode = False
                play_audio(ROGER_AUDIO)
                if is_gui_running:
                    try:
                        eel.setMode('normal')
                        eel.updateStatus("Online")
                    except Exception:
                        pass
                speak("Exited Pro mode. Back to standard mode.")
                continue

            # Study Mode Toggle
            if "lets study" in command_to_process or "study mode" in command_to_process:
                study_mode = True
                play_audio(ROGER_AUDIO)
                speak("Study mode enabled. Opening ChatGPT.")
                webbrowser.open("https://chatgpt.com")
                continue

            if "stop study" in command_to_process or "exit study" in command_to_process:
                play_audio(ROGER_AUDIO)
                study_mode = False
                speak("Exiting study mode.")
                continue

            # Study Mode Quick Search
            if study_mode and ("search" in command_to_process or command_to_process.startswith("what is")):
                play_audio(ROGER_AUDIO)
                prompt = command_to_process.replace("search", "", 1).strip()
                speak(f"Searching {prompt} in ChatGPT")
                type_and_enter(prompt)
                continue

            # Core Multi-Agent Execution
            print(f"[Processing] {command_to_process}")
            play_audio(ROGER_AUDIO)

            if is_gui_running:
                try:
                    eel.updateStatus("Agent Working...")
                    eel.addSysLog('agent', f"Executing: {command_to_process}")
                except Exception:
                    pass

            try:
                response = run_cosmo_agent(command_to_process)
                speak(response)
            except KeyboardInterrupt:
                raise
            except Exception as e:
                logging.error(f"Agent execution error: {e}")
                speak("I encountered an issue running that command. Please try again.")

    except (KeyboardInterrupt, SystemExit):
        print("\n🛑 Cosmo stopped by user. Goodbye!")
        sys.exit(0)


if __name__ == '__main__':
    main()
