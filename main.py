import speech_recognition as sr
import pyttsx3
# from face_recognition_module import authenticate_face  # Face recognition disabled
from system_action import process_command
import getpass
import sys
from gemini_module import deep_thought

WAKE_WORD = "zoro"
PASSWORD = "roronoa zoro"

engine = pyttsx3.init()
voices = engine.getProperty('voices')
engine.setProperty('voice', voices[0].id)

face_verified = True  # Skip face recognition (set False + uncomment block to re-enable)


def speak(text):
    print(f"AI: {text}")
    engine.say(text)
    engine.runAndWait()


def listen():
    recognizer = sr.Recognizer()
    with sr.Microphone() as source:
        print("Listening...")
        recognizer.adjust_for_ambient_noise(source)
        audio = recognizer.listen(source)

    try:
        print("Recognizing...")
        command = recognizer.recognize_google(audio, language='en-in')
        print(f"User said: {command}")
        return command.lower()
    except Exception:
        #speak("Sorry, I didn't catch that.")
        return ""



if __name__ == '__main__':
    from ml_fuzzy_match import match_wake_word
    from system_action import type_and_enter
    import webbrowser
    import pygame
    import os

    # Initialize Pygame Mixer
    pygame.mixer.init()

    def play_audio(file_path):
        if os.path.exists(file_path):
            pygame.mixer.music.load(file_path)
            pygame.mixer.music.play()
            while pygame.mixer.music.get_busy():
                pygame.time.Clock().tick(10)
        else:
            print(f"Audio file not found: {file_path}")

    # Paths to audio files
    HELLO_AUDIO = r"voice\whats your order.mp3"
    ROGER_AUDIO = r"voice\roger.mp3"

    # Global State
    study_mode = False

    speak("System Online. Say 'Cosmo' to wake me up.")

    while True:
        command = listen().strip().lower()

        if not command:
            continue

        # Check for Cosmo wake word
        is_wake_word = match_wake_word(command)
        
        if is_wake_word:
            # If the user said JUST "cosmo" or similar
            parts = command.split()
            remaining_command = ""
            if len(parts) > 1:
                remaining_command = " ".join(parts[1:])
            
            # If we just woke up with no command
            if not remaining_command:
                # Play "Hello boss" audio
                play_audio(HELLO_AUDIO)
                # Wait for next command
                remaining_command = listen().strip().lower()
            
            if not remaining_command:
                continue

            print(f"Processing command: {remaining_command}")

            # Every valid command after wake word triggers "Roger" if verified
            # But the requirement says "after each order play roger audio"
            # We should play it BEFORE executing the action to confirm receipt? 
            # "wait for clap sound then may hello boss ... and wait for command, then when i say lets study it play roger sound"
            # Use requested flow: Command -> Play Roger -> Execute.

            # Study Mode Toggle
            if "lets study" in remaining_command or "let's study" in remaining_command:
                study_mode = True
                play_audio(ROGER_AUDIO)
                speak("Opening ChatGPT")
                webbrowser.open("https://chatgpt.com")
            
            # Interaction in Study Mode
            elif study_mode and "search" in remaining_command:
                # Play Roger for confirmation? User said "after each order play roger audio"
                play_audio(ROGER_AUDIO)
                
                # Extract prompt
                prompt = remaining_command.replace("search", "", 1).strip()
                if prompt:
                    # Type directly into the active window (assumed to be ChatGPT)
                    speak(f"Searching {prompt}")
                    type_and_enter(prompt)
                else:
                    speak("What should I search?")

            # Stop/Exit Study Mode
            elif "stop study" in remaining_command:
                play_audio(ROGER_AUDIO)
                study_mode = False
                speak("Exiting study mode.")

            # Default logic
            else:
                 handled = process_command(remaining_command)
                 if handled:
                     play_audio(ROGER_AUDIO)
                 else:
                     if remaining_command:
                          # If not handled by system...
                          if study_mode:
                               # Implicit search in Study Mode
                               play_audio(ROGER_AUDIO)
                               speak(f"Searching {remaining_command}")
                               type_and_enter(remaining_command)
                          else:
                               # Talk to Gemini
                               play_audio(ROGER_AUDIO) # Acknowledge
                               speak(f"Thinking about {remaining_command}...")
                               result = deep_thought(f"Answer briefly: {remaining_command}")
                               speak(result)

            speak("Going silent.")
        
        elif command.startswith("zoro"):
             # Legacy Zoro support
             remaining = command.replace("zoro", "", 1).strip()
             if remaining:
                 speak(f"Thinking about {remaining}...")
                 result = deep_thought(f"Answer briefly: {remaining}")
                 speak(result)
             else:
                 speak("Yes master?")
