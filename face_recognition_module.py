import os
import cv2
import face_recognition
import numpy as np
import time
import pyttsx3

# Voice Setup
engine = pyttsx3.init()
engine.setProperty('voice', engine.getProperty('voices')[0].id)

def speak(text):
    print(f"AI: {text}")
    engine.say(text)
    engine.runAndWait()

def authenticate_face(max_attempts=3):
    known_faces_dir = "known_faces"
    known_face_encodings = []
    known_face_names = []

    if not os.path.exists(known_faces_dir):
        speak("Known faces folder not found.")
        return False

    # Load all face images
    for filename in os.listdir(known_faces_dir):
        if filename.endswith(('.jpg', '.jpeg', '.png')):
            image_path = os.path.join(known_faces_dir, filename)
            image = face_recognition.load_image_file(image_path)
            encodings = face_recognition.face_encodings(image)
            if encodings:
                known_face_encodings.append(encodings[0])
                known_face_names.append(os.path.splitext(filename)[0])
                print(f"✅ Loaded face")
            else:
                print(f"❌ No face found in: {filename}")

    if not known_face_encodings:
        speak("No faces could be loaded from known_faces.")
        return False

    speak("Starting facial authentication.")
    cap = cv2.VideoCapture(0)
    time.sleep(1.5)  # Allow camera to warm up

    for attempt in range(1, max_attempts + 1):
        speak(f"Face recognition attempt {attempt}. Please look at the camera.")
        print(f"📸 Attempt {attempt}/{max_attempts}")
        time.sleep(1)

        ret, frame = cap.read()
        if not ret:
            speak("Camera error.")
            continue

        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        face_locations = face_recognition.face_locations(rgb_frame)
        face_encodings = face_recognition.face_encodings(rgb_frame, face_locations)

        for face_encoding in face_encodings:
            matches = face_recognition.compare_faces(known_face_encodings, face_encoding, tolerance=0.6)
            face_distances = face_recognition.face_distance(known_face_encodings, face_encoding)

            if True in matches:
                best_match_index = np.argmin(face_distances)
                name = known_face_names[best_match_index]
                speak(f"Face match successful. Welcome back, {name}.")
                cap.release()
                cv2.destroyAllWindows()
                return True

        speak(f"Attempt {attempt} failed. Let's try again.")
        time.sleep(1)

    cap.release()
    cv2.destroyAllWindows()
    speak("Authentication failed. Face not recognized.")
    return False
