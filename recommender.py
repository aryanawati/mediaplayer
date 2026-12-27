"""Suggest songs similar to a given one using ListenBrainz."""
import random
from pathlib import Path

import requests

API = "https://api.listenbrainz.org/1"
TOKEN_FILE = Path(__file__).parent / "token.txt"


def load_token():
    return TOKEN_FILE.read_text().strip() if TOKEN_FILE.exists() else ""


def save_token(token):
    TOKEN_FILE.write_text(token.strip())


def get(path, **params):
    # Token comes from https://listenbrainz.org/settings/
    headers = {"Authorization": f"Token {load_token()}"}
    response = requests.get(f"{API}/{path}", params=params, headers=headers, timeout=10)
    response.raise_for_status()
    return response.json()


def recommend(title, artist, n=3):
    # 1. Turn the names into ListenBrainz/MusicBrainz IDs
    match = get("metadata/lookup/", artist_name=artist, recording_name=title)
    if not match.get("artist_mbids"):
        return []

    # 2. Get recordings from similar artists
    radio = get(f"lb-radio/artist/{match['artist_mbids'][0]}",
                mode="easy", max_similar_artists=8, max_recordings_per_artist=3,
                pop_begin=30, pop_end=100)

    ids = [track["recording_mbid"]
           for tracks in radio.values() for track in tracks
           if track["recording_mbid"] != match.get("recording_mbid")]
    if not ids:
        return []
    ids = random.sample(ids, min(n, len(ids)))

    # 3. Turn the IDs back into names
    info = get("metadata/recording/", recording_mbids=",".join(ids), inc="artist")
    return [(info[i]["recording"]["name"], info[i]["artist"]["name"])
            for i in ids if i in info]


if __name__ == "__main__":
    for song, by in recommend("Get Lucky", "Daft Punk"):
        print(f"{song} by {by}")