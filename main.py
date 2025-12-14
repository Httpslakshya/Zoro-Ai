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
    speak("Say wake word")

    while True:
        command = listen().strip().lower()

        if not command:
            continue

        if command.startswith(WAKE_WORD):
            remaining = command.replace(WAKE_WORD, "", 1).strip()

        
            # Face recognition disabled; uncomment this block to require it again.
            # if not face_verified:
            #     speak("Wake word accepted.")
            #     if authenticate_face():
            #         speak("Face recognition successful")
            #         face_verified = True
            #     else:
            #         speak("Face recognition failed. Please type your password.")
            #         typed_password = getpass.getpass("Enter password: ")
            #         if typed_password != PASSWORD:
            #             speak("Incorrect password. Shutting down Chopper.")
            #             sys.exit()
            #         else:
            #             speak("Password accepted. Access granted.")
            #             face_verified = True

            # If something said after "zoro", use Gemini directly
            if remaining:
                speak(f"Thinking about {remaining}...")
                result = deep_thought(f"Answer briefly: {remaining}")
                speak(result)
                speak("Going to sleep. Say wake word to continue.")
                continue

            # Only "zoro" was said, wake and ask for full command
            speak("Hello master Lakshya. Give me your order.")

            while True:
                query = listen().strip().lower()

                if not query:
                    #speak("I didn't understand. Say again.")
                    continue

                if "stop" in query:
                    speak("Stopping. Goodbye master.")
                    sys.exit()

                if "no" in query:
                    speak("Going to sleep. Say wake word to continue.")
                    break

                # Check if this command is a Gemini query (optional)
                if query.startswith(WAKE_WORD):
                    short_cmd = query.replace(WAKE_WORD, "", 1).strip()
                    if short_cmd:
                        speak(f"Thinking about {short_cmd}...")
                        result = deep_thought(f"Answer briefly: {short_cmd}")
                        speak(result)
                        speak("Going to sleep. Say wake word to continue.")
                        break
                    else:
                        continue

                # Try system commands
                handled = process_command(query)

                if not handled:
                    speak("Deep thinking about this...")
                    result = deep_thought(f"Answer briefly: {query}")
                    speak(result)

                speak("Going to sleep. Say wake word to continue.")
                break

        else:
            speak("Wrong wake word. Try again.")
