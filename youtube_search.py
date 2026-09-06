import requests
import webbrowser
import urllib.parse
import os
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("YOUTUBE_API_KEY")

def search_and_play_youtube(query: str):
    print(f"[YouTube Search] Searching for: {query}")

    # 1. Try YouTube Data API if key is provided
    if API_KEY:
        try:
            url = "https://www.googleapis.com/youtube/v3/search"
            params = {
                "part": "snippet",
                "q": query,
                "key": API_KEY,
                "maxResults": 1,
                "type": "video"
            }
            response = requests.get(url, params=params, timeout=5)
            if response.status_code == 200:
                results = response.json().get("items")
                if results:
                    video_id = results[0]["id"]["videoId"]
                    video_url = f"https://www.youtube.com/watch?v={video_id}"
                    print(f"[YouTube Search] Opening Video: {video_url}")
                    webbrowser.open(video_url)
                    return
        except Exception as e:
            print(f"[YouTube Search] API lookup failed: {e}")

    # 2. Resilient Direct Video Playback (Extracts first video without API key)
    try:
        encoded_query = urllib.parse.quote(query)
        search_url = f"https://www.youtube.com/results?search_query={encoded_query}"
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        }
        resp = requests.get(search_url, headers=headers, timeout=5)
        if resp.status_code == 200:
            import re
            # Extract video IDs from watch?v= links
            video_ids = re.findall(r'/watch\?v=([a-zA-Z0-9_-]{11})', resp.text)
            if video_ids:
                first_video_id = video_ids[0]
                direct_video_url = f"https://www.youtube.com/watch?v={first_video_id}&autoplay=1"
                print(f"[YouTube Search] Directly Playing Video: {direct_video_url}")
                webbrowser.open(direct_video_url)
                return direct_video_url
    except Exception as e:
        print(f"[YouTube Search] Direct video extraction failed: {e}")

    # 3. Fallback to search results page
    encoded_query = urllib.parse.quote(query)
    fallback_url = f"https://www.youtube.com/results?search_query={encoded_query}"
    print(f"[YouTube Search] Opening YouTube search: {fallback_url}")
    webbrowser.open(fallback_url)
    return fallback_url
