# mediaplayer

A small always-on-top miniplayer for Windows that shows what's playing, controls playback and suggests similar songs.

## Features

- Album art, title and artist from any app that reports media to Windows
- Play/pause, next and previous buttons
- Updates automatically when the track changes
- Song suggestions from ListenBrainz
- Click a suggestion to play it in Spotify (Premium), or to open a Spotify search

## Requirements

- Windows 10 or 11
- Python 3
- A free [ListenBrainz](https://listenbrainz.org) account
- Spotify desktop app (Premium only needed for one-click playback)

## Install and run

With [uv](https://docs.astral.sh/uv/):

```
uv run main.py
```

Or with pip:

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

## Setup

**ListenBrainz (needed for suggestions).** On first launch the app asks for your user token. Copy it from https://listenbrainz.org/settings/. It's saved to `token.txt`.

**Spotify (optional, Premium).** Create an app at https://developer.spotify.com/dashboard, select **Web API** and add this redirect URI:

```
http://127.0.0.1:8888/callback
```

The first time you click a suggestion, paste the app's Client ID (not the secret). It's saved to `client_id.txt`. Without Premium, press **Cancel** and clicks will open a Spotify search instead.

To change either saved value, delete its file and restart.

## Files

| File | Purpose |
|---|---|
| `main.py` | Window and buttons |
| `mediaData.py` | Reads and controls Windows media |
| `recommender.py` | Fetches suggestions from ListenBrainz |
| `spotify_player.py` | Plays a song through the Spotify API |
| `images/defaultAlbumArt.jpg` | Shown when there's no cover |

Don't commit `token.txt`, `client_id.txt` or `.spotify_cache`.
