# ⚔️ Zoro AI - Voice-Controlled Desktop Assistant

![Python](https://img.shields.io/badge/language-python-blue?style=flat&logo=python)
![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20Linux-critical?logo=windows&logoColor=white)
![Status](https://img.shields.io/badge/Development-Active-brightgreen)
![Author](https://img.shields.io/badge/Made%20By-Httpslakshya-red)

**Zoro AI** is a secure, voice-controlled desktop assistant built using **Python**, inspired by Jarvis-style AI systems.  
It combines **wake-word activation**, **face recognition**, and **password fallback** to authenticate the user before executing commands.

Designed and developed by [Httpslakshya](https://github.com/Httpslakshya) as a practical project to explore **AI, automation, system control, and security**.

> ⚠️ Built with an **educational mindset** to understand real-world voice AI pipelines and authentication systems.

---

## 🧠 Core Capabilities

- 🎙️ Wake-word based activation (`Zoro`)
- 🧑‍🦱 Face recognition authentication (3 attempts)
- 🔐 Password fallback system if face auth fails
- 🗣️ Natural voice command understanding
- 🖥️ System-level task execution
- 🌐 Web & browser automation
- 🎵 Media control (songs, YouTube, playback)
- 🤖 AI-based question answering
- 🛑 Safe termination using voice command (`stop`)

---

## 🧱 Feature Breakdown

| Module | Description |
|------|------------|
| 🎧 **Wake Word Engine** | Activates assistant only when user says `Zoro` |
| 🧑‍🦱 **Face Authentication** | Camera-based identity verification |
| 🔐 **Password Security** | Fallback login mechanism |
| 🗣️ **Speech Recognition** | Converts voice to executable commands |
| 🖥️ **System Controller** | Executes OS-level actions |
| 🌐 **Browser Automation** | Opens websites, searches queries |
| 🎵 **Media Handler** | Plays music & YouTube videos |
| 🤖 **AI Query Engine** | Answers general questions (planned/extendable) |

---

## 🎯 What Zoro AI Can Do (Commands & Actions)

### 🌐 Browser & Internet
- Open default browser
- Search anything on Google
- Open specific websites  
  *(YouTube, GitHub, Gmail, Stack Overflow, etc.)*
- Search queries like:
  - “Search Python tutorials”
  - “Find latest AI news”

---

### 🎵 Media & Entertainment
- Play songs from system
- Play songs on YouTube
- Search and play YouTube videos
- Pause / resume playback
- Control volume (extendable)

---

### 🗣️ AI & General Queries
- Ask factual questions
- Ask conceptual questions
- Get explanations on topics
- Use assistant like a conversational AI
- Unknown commands can be forwarded to an AI model

---

### 🖥️ System Control
- Open applications
- Close applications
- Execute mapped system commands
- Automate routine desktop tasks

---

### 🔐 Security & Access Control
- Restricted access via wake word
- Face recognition verification
- Password fallback
- Automatic shutdown on failed authentication

---

### 🛑 Assistant Control
- Start listening after authentication
- Stop assistant using voice command (`stop`)
- Graceful exit without crashing

---

## 🔁 Working Flow

1. Assistant starts and waits for wake word  
2. User says **“Zoro”**  
3. Face recognition starts (maximum 3 attempts)  
4. If face authentication fails → password verification  
5. On successful authentication:
   - User is greeted
   - Assistant starts listening for commands
6. Known commands are executed instantly
7. Unknown commands can be forwarded to AI
8. Saying **“stop”** shuts down the assistant safely

---

## 🛠 Tech Stack

- **Language:** Python  
- **Speech Recognition:** SpeechRecognition  
- **Text-to-Speech:** pyttsx3  
- **Face Recognition:** OpenCV + face-recognition  
- **Automation:** os, subprocess, webbrowser  
- **AI Integration (Planned):** Gemini / OpenAI API  

---

## ▶️ Setup Instructions

### 1️⃣ Clone the Repository
```bash
git clone https://github.com/Httpslakshya/Zoro-Ai.git
cd Zoro-Ai
```

2️⃣ Install Dependencies
```
Copy code
pip install -r requirements.txt
```

3️⃣ Create .env and write
```
GEMINI_API_KEY="GEMINI_API_KEY"
SPOTIFY_CLIENT_ID="CLIENT_ID_SPOTIFY"
SPOTIFY_CLIENT_SECRET="SPOTIFY_API"
YOUTUBE_API_KEY="YOUTUBE_API"
```
4️⃣ Run Zoro AI
```
python main.py
```

## ⚠️ Requirements

- Working microphone

- Camera for face authentication

- Quiet environment for best accuracy

## 🌱 Future Enhancements

- Full conversational AI mode

- Offline command classification using ML

- Noise-robust wake-word detection

- Plugin-based command system

- Mobile / IoT integration

## ⚠️ Disclaimer
This project is strictly for educational and learning purposes

Do NOT use on systems you do not own or have permission to access

The author is not responsible for misuse or damage

## ⭐ Support
If you find Zoro AI useful or interesting, consider giving it a ⭐ on GitHub.
It motivates future AI & automation projects.



### “If I can’t even protect my captain’s dream, then whatever ambition I have is nothing but talk.”
— Roronoa Zoro ⚔️

