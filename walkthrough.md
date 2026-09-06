# Cosmo AI Upgrade & Chroma Cloud Integration Walkthrough

We have upgraded Cosmo from an `if-elif` voice assistant into a production-grade multi-agent architecture with hybrid search cloud memory and high-speed LLM inference.

---

## 1. Key Upgrades Implemented

### Multi-Agent Architecture (LangGraph)
- Built [`agent_graph.py`](file:///d:/Codes/just%20timepass/voice%20ai/agent_graph.py) implementing a **Supervisor-Worker StateGraph**:
  - **Supervisor / Router**: Evaluates user intent augmented with real-time Chroma Cloud memories. Routes simple commands directly to tools and complex goals to the Planner.
  - **Planner Agent**: Decomposes high-level goals into step-by-step subtasks.
  - **Executor Agent**: Specialized automation for OS (`start`), Web (`webbrowser`), and GUI (`pyautogui`).
  - **Critic / Verifier Agent**: Inspects execution status and processes (via `psutil`) after every step before advancing, with an automated 2-attempt retry loop.

### Chroma Cloud Hybrid Search Memory
- Integrated [`chroma_cloud_memory.py`](file:///d:/Codes/just%20timepass/voice%20ai/chroma_cloud_memory.py) connecting to Chroma Cloud:
  - **Database**: `cosmo`, **Tenant**: `3608cf70-c4e9-416b-bd67-6e38a4fff985`.
  - **Sharded Collections**:
    - `cosmo_user_preferences`: User profile, preferred apps, music taste, personality.
    - `cosmo_notes_reminders`: Real notes and reminders with timestamps.
    - `cosmo_execution_history`: Cached multi-step plans for fast reuse.
  - **Dense + Sparse Hybrid Search**: Configured with `ChromaCloudSpladeEmbeddingFunction` and `ChromaCloudQwenEmbeddingFunction` via Reciprocal Rank Fusion (RRF).
  - **16 KiB Chunking & GroupBy Deduplication**: Documents exceeding 12–16 KB are chunked line-by-line with `doc_id` and `chunk_index` metadata.

### Unified Resilient LLM Gateway
- Built [`llm_gateway.py`](file:///d:/Codes/just%20timepass/voice%20ai/llm_gateway.py):
  - **Primary Engine (Groq)**:
    - Fast Tool Dispatch: `openai/gpt-oss-20b` (low token consumption, sub-300ms latency).
    - Reasoning & Planning: `openai/gpt-oss-120b`.
    - Speech-to-Text: `whisper-large-v3-turbo` (sub-250ms transcription).
  - **Fallback Engine (OpenRouter)**: Free-tier models like `nvidia/nemotron-3.5-lightning:free`.
  - **Tertiary Fallback**: Google Gemini (`gemini-2.5-flash`).

### Structured Function Calling
- Replaced hardcoded string matching with typed Pydantic tools in [`agent_tools.py`](file:///d:/Codes/just%20timepass/voice%20ai/agent_tools.py):
  - `open_application(app_name)`
  - `media_control(platform, query)` (Spotify & YouTube)
  - `system_status(metric)` (CPU, RAM, Battery)
  - `take_screenshot(filename)`
  - `web_navigation(target, query)`
  - `save_memory(memory_type, key, content)`
  - `query_memory(query)`
  - `tell_joke()`

---

## 2. Verification & Test Results

### Chroma Cloud Seeding & Hybrid RRF Search
Executed `seed_chroma_cloud.py`:
```
Query: 'What code editor does Lakshya use?'
Retrieved Context:
 User Preferences:
- user_name: Lakshya (call me boss or master)
- code_editor: Visual Studio Code (VS Code) is the primary code editor
- study_mode: In study mode, automatically open ChatGPT and focus on learning
Relevant Notes & Reminders:
- Project Cosmo: Upgrade to multi-agent architecture with LangGraph and Chroma Cloud.
- Daily goal: Build hands-free automation for coding, music playback, and desktop workflows.
[SUCCESS] Chroma Cloud seeding and hybrid retrieval verified!
```

### LangGraph Multi-Agent Pipeline
Executed `test_agent_graph.py`:
- **Direct Memory Action**:
  - Input: *"What is my name and default code editor according to my preferences?"*
  - Output: *"Your name is Lakshya (feel free to call me boss or master), and your default code editor is Visual Studio Code (VS Code)."*
- **Direct Tool Action**:
  - Input: *"Check my battery and CPU status"*
  - Output: *"CPU usage is at 22.7%. Battery is at 80% (charging). RAM usage is at 63.6%."*
- **Multi-Step Planner + Verifier**:
  - Input: *"Open notepad, wait 1 second, and type Cosmo is online"*
  - Result: Generated 3-step DAG -> Launched Notepad -> Critic Verified -> Waited 1s -> Typed text -> Critic Verified -> *"Successfully executed all 3 steps for goal."*

### Ultra-Fast STT (Groq Whisper Turbo)
- Transcribed project audio `voice/roger.mp3` directly from in-memory byte buffers in **< 250ms**, eliminating Google Speech latency and rate limits.

---

### 3. Verification & Live Voice Run Insights
The system was tested live in the interactive voice loop with significant milestones:
- **8-Step Complex Goal Decomposition & Verification**:
  ```text
  Goal: "Open Chrome, search YouTube and on YouTube search triggered insan."
  Step 1: OPEN_APP -> chrome [Critic Verified]
  Step 2: WAIT -> 1.0 [Critic Verified]
  Step 3: TYPE -> https://www.youtube.com [Critic Verified]
  Step 4: PRESS -> enter [Critic Verified]
  Step 5: WAIT -> 2.5 [Critic Verified]
  Step 6: TYPE -> triggered insan [Critic Verified]
  Step 7: PRESS -> enter [Critic Verified]
  Step 8: VERIFY -> search results for 'triggered insan' displayed [Critic Verified]
  Result: Successfully executed all 8 steps!
  ```
- **New Git & GitHub Tool (`git_repository_info`)**:
  - Automatically answers user queries like *"My github and tell me what's my last commit"*.
  - Tested: Returns `Your last git commit was: Commit 6e5907e by Httpslakshya (4 months ago): feat: Add pro agent and advanced mode features`.
- **Application Validation Fix**:
  - `open_application` now uses `shutil.which` and process status checking to avoid false "Opened successfully" messages for nonexistent programs.
- **Strict Socket Timeouts & Hang Prevention**:
  - Configured `httpx.Timeout(10.0, connect=4.0)` across Groq and OpenRouter clients in `LLMGateway`.
  - Added clean exception and interrupt handling to `main.py` to prevent raw tracebacks on `Ctrl+C`.
- **Direct YouTube Video Auto-Playback**:
  - Automatically extracts the top video ID using `re.findall(r'/watch\?v=([a-zA-Z0-9_-]{11})')` in [`youtube_search.py`](file:///d:/Codes/just%20timepass/voice%20ai/youtube_search.py).
  - Opens `https://www.youtube.com/watch?v={video_id}&autoplay=1` to directly stream and play the video immediately, avoiding manual page searching or accidental logo clicks.
  - Added dedicated `PLAY_MEDIA` action to [`agent_graph.py`](file:///d:/Codes/just%20timepass/voice%20ai/agent_graph.py).
- **Desktop Sci-Fi HUD Web GUI**:
  - Created [`run_gui.py`](file:///d:/Codes/just%20timepass/voice%20ai/run_gui.py) and added `--gui` support to [`main.py`](file:///d:/Codes/just%20timepass/voice%20ai/main.py).
  - Displays the glowing orb visualizer (Cyan for Normal Mode, Orange for Alert/Pro Mode), real-time step log container, Puter.js ElevenLabs TTS, and dual voice/text inputs.

---

## 4. How to Run Cosmo

### Desktop Sci-Fi GUI Mode
Run with the visual interface and live terminal console:
```powershell
python run_gui.py
# or
python main.py --gui
```

### Voice-Only Terminal Mode
Run in background voice loop:
```powershell
python main.py
```
