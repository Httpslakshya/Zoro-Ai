import requests
import webbrowser
import os
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("YOUTUBE_API_KEY")

def search_and_play_youtube(query):
    print(f"[YouTube API] Searching for: {query}")

    url = "https://www.googleapis.com/youtube/v3/search"
    params = {
        "part": "snippet",
        "q": query,
        "key": API_KEY,
        "maxResults": 1,
        "type": "video"
    }

    response = requests.get(url, params=params)

    if response.status_code == 200:
        results = response.json().get("items")
        if results:
            video_id = results[0]["id"]["videoId"]
            video_url = f"https://www.youtube.com/watch?v={video_id}"
            print(f"[YouTube API] Opening: {video_url}")
            webbrowser.open(video_url)
        else:
            print("[YouTube API] No video found.")
    else:
        print(f"[YouTube API] Error: {response.status_code} - {response.text}")
