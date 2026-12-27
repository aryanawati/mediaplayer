"""Play a song in Spotify by name."""
from pathlib import Path

import spotipy
from spotipy.cache_handler import CacheFileHandler
from spotipy.oauth2 import SpotifyPKCE

FOLDER = Path(__file__).parent
ID_FILE = FOLDER / "client_id.txt"


def load_client_id():
    return ID_FILE.read_text().strip() if ID_FILE.exists() else ""


def save_client_id(client_id):
    ID_FILE.write_text(client_id.strip())


def play_song(title, artist):
    auth = SpotifyPKCE(
        client_id=load_client_id(),
        redirect_uri="http://127.0.0.1:8888/callback",
        scope="user-modify-playback-state user-read-playback-state",
        cache_handler=CacheFileHandler(cache_path=str(FOLDER / ".spotify_cache")))
    spotify = spotipy.Spotify(auth_manager=auth)

    found = spotify.search(q=f"{title} {artist}", type="track", limit=1)["tracks"]["items"]
    if not found:
        raise LookupError("Song not found on Spotify")

    devices = spotify.devices()["devices"]
    if not devices:
        raise RuntimeError("Open Spotify first")
    device = next((d for d in devices if d["is_active"]), devices[0])
    spotify.start_playback(device_id=device["id"], uris=[found[0]["uri"]])