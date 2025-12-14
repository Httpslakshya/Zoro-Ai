import spotipy
from spotipy.oauth2 import SpotifyOAuth
import webbrowser
import os
from dotenv import load_dotenv

load_dotenv()

# Set your credentials here (keep secret)
CLIENT_ID = os.getenv("SPOTIFY_CLIENT_ID")
CLIENT_SECRET = os.getenv("SPOTIFY_CLIENT_SECRET")
REDIRECT_URI = "http://127.0.0.1:8888/callback"

scope = "user-read-playback-state user-modify-playback-state user-read-currently-playing streaming"

sp = spotipy.Spotify(auth_manager=SpotifyOAuth(
    client_id=CLIENT_ID,
    client_secret=CLIENT_SECRET,
    redirect_uri=REDIRECT_URI,
    scope=scope
))

def play_song_on_spotify(query):
    results = sp.search(q=query, type='track', limit=1)
    if results['tracks']['items']:
        song = results['tracks']['items'][0]
        name = song['name']
        artists = ", ".join([artist['name'] for artist in song['artists']])
        print(f"🎵 Playing: {name} by {artists}")
        webbrowser.open(song['external_urls']['spotify'])
    else:
        print("❌ No results found on Spotify.")
