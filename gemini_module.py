# gemini_module.py
import google.generativeai as genai
import os
from dotenv import load_dotenv

load_dotenv()

# Set your API key
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

# Load Gemini Pro Model (you can change it later if needed)
model = genai.GenerativeModel("models/gemini-1.5-flash")


def deep_thought(prompt: str) -> str:
    try:
        response = model.generate_content(prompt)
        return response.text.strip()
    except Exception as e:
        return f"Sorry, I had trouble thinking deeply about that. ({str(e)})"
