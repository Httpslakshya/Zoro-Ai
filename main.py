import warnings
warnings.filterwarnings("ignore")

import logging
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("chromadb").setLevel(logging.WARNING)
logging.getLogger("comtypes").setLevel(logging.WARNING)
logging.getLogger("urllib3").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)

import speech_recognition as sr
import pyttsx3
import sys
import os
import io
import time
from dotenv import load_dotenv

load_dotenv()

from llm_gateway import gateway
from agent_graph import run_cosmo_agent
from ml_fuzzy_match import extract_wake_word, is_pro_mode_trigger, is_exit_pro_mode

engine = pyttsx3.init()
voices = engine.getProperty('voices')
engine.setProperty('voice', voices[0].id)

face_verified = True


def speak(text):
    print(f"🤖 Cosmo: {text}")
    engine.say(text)
    engine.runAndWait()


def listen():
    recognizer = sr.Recognizer()
    recognizer.dynamic_energy_threshold = True
    with sr.Microphone() as source:
        print("\n🎤 Listening...")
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
            # Filter out whisper hallucinations on empty background audio
            if clean.lower() not in ["thank you.", "thank you", "you", "bye.", "okay."]:
                print(f"🗣️ User: {clean}")
                return clean.lower()
    except Exception as e:
        pass

    # 2. Fallback STT: Google Speech Recognition
    try:
        command = recognizer.recognize_google(audio, language='en-in')
        print(f"🗣️ User (Google): {command}")
        return command.lower()
    except Exception:
        return ""


if __name__ == '__main__':
    if "--gui" in sys.argv or "-g" in sys.argv:
        from run_gui import main as run_gui_main
        run_gui_main()
        sys.exit(0)

    from system_action import type_and_enter
    import webbrowser
    import pygame

    pygame.mixer.init()

    def play_audio(file_path):
        if os.path.exists(file_path):
            pygame.mixer.music.load(file_path)
            pygame.mixer.music.play()
            while pygame.mixer.music.get_busy():
                pygame.time.Clock().tick(10)

    HELLO_AUDIO = r"voice\whats your order.mp3"
    ROGER_AUDIO = r"voice\roger.mp3"

    study_mode = False
    pro_mode = False
    is_awake = False
    last_interaction_time = 0
    SESSION_TIMEOUT = 25  # seconds to stay in active conversation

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

            # Check if conversation session timed out
            if is_awake and (now - last_interaction_time > SESSION_TIMEOUT):
                is_awake = False
                speak("Going to sleep. Say 'Cosmo' whenever you need me.")

            if not command:
                continue

            # Check for wake word
            has_wake_word, remaining_command = extract_wake_word(command)

            # If not awake and wake word detected
            if not is_awake:
                if has_wake_word:
                    is_awake = True
                    last_interaction_time = time.time()
                    
                    # If said just 'Cosmo'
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

            # User wants to exit or sleep
            if command_to_process in ["stop", "exit", "sleep", "go to sleep", "be quiet", "shut up", "bye"]:
                play_audio(ROGER_AUDIO)
                is_awake = False
                pro_mode = False
                speak("Going to sleep. Have a great day!")
                continue

            # Pro Mode / Agent Mode trigger
            if is_pro_mode_trigger(command_to_process):
                pro_mode = True
                play_audio(ROGER_AUDIO)
                # Check if there's an attached goal
                cleaned_goal = command_to_process
                for trigger in ["pro mode", "promode", "agent mode", "pro mod"]:
                    if trigger in cleaned_goal:
                        cleaned_goal = cleaned_goal.replace(trigger, "").strip()
                if cleaned_goal:
                    command_to_process = cleaned_goal
                else:
                    speak("Pro Agent Mode activated. What is your multi-step goal?")
                    continue

            if is_exit_pro_mode(command_to_process):
                pro_mode = False
                play_audio(ROGER_AUDIO)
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

            # Core Execution through LangGraph Multi-Agent Architecture
            print(f"[Processing] {command_to_process}")
            play_audio(ROGER_AUDIO)
            
            try:
                response = run_cosmo_agent(command_to_process)
                speak(response)
            except KeyboardInterrupt:
                raise
            except Exception as e:
                logging.error(f"Error executing agent graph: {e}")
                speak("I encountered an issue running that command. Please try again.")

    except (KeyboardInterrupt, SystemExit):
        print("\n🛑 Cosmo stopped by user. Goodbye!")
        sys.exit(0)


