// Expose functions to Python
window.eel.expose(setMode);
window.eel.expose(updateStatus);
window.eel.expose(showResponse);
window.eel.expose(addSysLog);
window.eel.expose(speakText);

let isMiniMode = false;

function toggleConsole() {
    isMiniMode = !isMiniMode;
    const panel = document.getElementById('console-panel');
    const orb = document.getElementById('orb-container');
    const toggleIcon = document.getElementById('toggle-icon');

    if (isMiniMode) {
        // Hide Console
        panel.classList.add('translate-x-[120%]', 'opacity-0');
        panel.classList.remove('translate-x-0', 'opacity-100');

        // Center Orb (move right to center of screen since panel is gone)
        // Actually Orb is centered in main, panel is absolute right.
        // If panel is gone, Orb is already centered.
        // But maybe we want to make it larger?
        orb.classList.add('scale-125');

        toggleIcon.textContent = "chevron_left"; // Click to Open
    } else {
        // Show Console
        panel.classList.remove('translate-x-[120%]', 'opacity-0');
        panel.classList.add('translate-x-0', 'opacity-100');

        // Reset Orb
        orb.classList.remove('scale-125');

        toggleIcon.textContent = "chevron_right"; // Click to Close
    }
}

function setMode(mode) {
    const body = document.body;
    const modeLabel = document.getElementById('mode-label');
    const orbIcon = document.getElementById('orb-icon');

    // Add glitch effect class
    body.classList.add('glitch-active');
    setTimeout(() => body.classList.remove('glitch-active'), 500);

    if (mode === 'pro') {
        body.classList.add('pro-mode');
        modeLabel.textContent = "ALERT MODE";
        orbIcon.textContent = "warning";
    } else {
        body.classList.remove('pro-mode');
        modeLabel.textContent = "NORMAL MODE";
        orbIcon.textContent = "assistant";
    }
}

function updateStatus(text) {
    const statusEl = document.getElementById('system-status');
    if (statusEl) statusEl.textContent = "System Status: " + text;

    const orbText = document.getElementById('orb-text');
    if (orbText) orbText.textContent = text.toUpperCase();
}

function showResponse(text) {
    const logContainer = document.getElementById('log-container');
    const entry = document.createElement('div');
    entry.className = "group mb-4 animate-in fade-in slide-in-from-bottom-2 duration-300";

    const timestamp = new Date().toLocaleTimeString('en-US', { hour12: false });

    entry.innerHTML = `
        <p class="text-[var(--primary)] opacity-40 mb-1">[${timestamp}] COSMO_RESPONSE</p>
        <p class="text-[var(--primary)] bg-[var(--primary)]/10 p-2 border-l border-[var(--primary)]/30 leading-relaxed">
            ${text}
        </p>
    `;

    logContainer.appendChild(entry);
    logContainer.scrollTop = logContainer.scrollHeight;
}

function addSysLog(type, message) {
    const logContainer = document.getElementById('log-container');
    const entry = document.createElement('div');
    entry.className = "group mb-4 animate-in fade-in slide-in-from-bottom-2 duration-300";

    const timestamp = new Date().toLocaleTimeString('en-US', { hour12: false });
    const colorClass = type === 'user' ? 'text-[var(--accent)]' : 'text-[var(--primary)]';

    entry.innerHTML = `
        <p class="text-[var(--primary)] opacity-40 mb-1">[${timestamp}] ${type.toUpperCase()}</p>
        <p class="${colorClass} bg-[var(--primary)]/5 p-2 border-l border-[var(--primary)]/30">
            ${message}
        </p>
    `;

    logContainer.appendChild(entry);
    logContainer.scrollTop = logContainer.scrollHeight;
}

// Input handling
document.addEventListener('DOMContentLoaded', () => {
    const inputField = document.getElementById('command-input');

    // Initial State: Full Mode
    document.getElementById('toggle-icon').textContent = "chevron_right";

    inputField.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') {
            const text = inputField.value.trim();
            if (text) {
                addSysLog('user', text);
                eel.receive_text_input(text); // Call Python
                inputField.value = '';
            }
        }
    });

    // Initial Clock
    setInterval(() => {
        const now = new Date();
        const timeStr = now.toLocaleTimeString('en-US', { hour12: false, hour: '2-digit', minute: '2-digit', second: '2-digit' });
        const clockEl = document.getElementById('time-display');
        if (clockEl) clockEl.textContent = timeStr;
    }, 1000);
});

// Puter.js ElevenLabs TTS Handler
function speakText(text) {
    return new Promise((resolve) => {
        if (typeof puter === 'undefined') {
            console.error("Puter.js not loaded.");
            resolve();
            return;
        }

        // Using eleven_multilingual_v2 for Hinglish support
        puter.ai.txt2speech(text, { 
            provider: "elevenlabs", 
            model: "eleven_multilingual_v2" 
        })
        .then(audio => { 
            audio.onended = resolve; 
            audio.play(); 
        })
        .catch(err => {
            console.error("Puter TTS Error:", err);
            resolve();
        });
    });
}
