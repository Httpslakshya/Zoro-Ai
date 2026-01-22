import google.generativeai as genai
import os
from dotenv import load_dotenv

load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")
if not api_key:
    print("API Key not found in .env")
    exit(1)

genai.configure(api_key=api_key)

with open("models_new.txt", "w", encoding="utf-8") as f:
    try:
        f.write(f"Checking models for key ending in ...{api_key[-4:]}\n")
        f.write("Listing models...\n")
        for m in genai.list_models():
            if 'generateContent' in m.supported_generation_methods:
                f.write(f"{m.name}\n")
        f.write("Done.\n")
    except Exception as e:
        f.write(f"Error: {e}\n")
        print(f"Error: {e}")
