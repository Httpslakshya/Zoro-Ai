import os
from dotenv import load_dotenv

def verify():
    load_dotenv()
    
    keys = [
        "GEMINI_API_KEY",
        "SPOTIFY_CLIENT_ID",
        "SPOTIFY_CLIENT_SECRET",
        "YOUTUBE_API_KEY"
    ]
    
    print("Verifying environment variables...")
    all_good = True
    for key in keys:
        value = os.getenv(key)
        if value:
            print(f"[OK] {key} is set.")
        else:
            print(f"[FAIL] {key} is MISSING.")
            all_good = False
            
    if all_good:
        print("\nSUCCESS: All keys are present.")
    else:
        print("\nFAILURE: Some keys are missing.")

if __name__ == "__main__":
    verify()
