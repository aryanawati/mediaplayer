import asyncio
import os
import queue
import threading
from urllib.parse import quote
from pathlib import Path
import csv
import time

import customtkinter as ctk
from PIL import Image
from winrt.windows.media.control import GlobalSystemMediaTransportControlsSessionManager as MediaManager

from mediaData import playPause, skipNext, skipPrevious, updateMediaControls
from recommender import load_token, recommend, save_token
from spotify_player import load_client_id, play_song, save_client_id

DEFAULT_ART = r"images\defaultAlbumArt.jpg"
BG = "#14121c"
ACCENT = "#8b6cf6"
MUTED = "#a7a3b8"
ART_SIZE = 272

# All WinRT work runs on this background loop so the window never blocks
loop = asyncio.new_event_loop()
threading.Thread(target=loop.run_forever, daemon=True).start()

listeningDataPath = Path(r"data\listeningHistory.csv")
if not listeningDataPath.is_file():
    with open(listeningDataPath, "w", newline="", encoding="utf-8") as file:
        csv.writer(file).writerow(["Song Title", "Artist", "Timestamp"])

async def fetch_recommendations(updates, title, artist):
    try:
        # recommend() uses blocking web requests, so give it its own thread
        songs = await asyncio.to_thread(recommend, title, artist)
        result = songs or "No suggestions found"
    except Exception as e:
        print("Recommendation error:", e)
        result = "Couldn't load suggestions"
    updates.put(("recs", (title, artist), result))


async def watch_media(updates):
    # Runs on the background thread and sleeps until Windows reports a change
    changed = asyncio.Event()

    def notify(sender, args):
        # WinRT calls this from its own thread, so pass the signal to our loop
        loop.call_soon_threadsafe(changed.set)

    manager = await MediaManager.request_async()
    manager.add_current_session_changed(notify)  # a different player took over
    session, token = None, None
    last_track, task = None, None
    changed.set()  # load whatever is playing at startup

    while True:
        await changed.wait()
        await asyncio.sleep(0.5)  # events often arrive in bursts
        changed.clear()
        try:
            old, session = session, None
            if old:
                old.remove_media_properties_changed(token)
            session = manager.get_current_session()
            if session:
                token = session.add_media_properties_changed(notify)  # track changed
            title, artist, art_path = await updateMediaControls()
            updates.put(("track", (title, artist), art_path))
            if (title, artist) != last_track:
                last_track = (title, artist)
                if artist:
                    task = asyncio.create_task(fetch_recommendations(updates, title, artist))
        except Exception as e:
            print("Media error:", e)


class App(ctk.CTk):
    def check_updates(self):
        # Runs on the main thread, so it's safe to update widgets here
        try:
            while not self.updates.empty():
                kind, track, data = self.updates.get()
                if kind == "track":
                    title, artist = track
                    print(f"The currently playing song is called: {title} by {artist}")
                    if track != self.track:
                        self.track = track
                        if title != "No Song Playing":
                            with open(listeningDataPath, "a", newline="", encoding="utf-8") as file:
                                csv.writer(file).writerow([title, artist, time.strftime("%Y-%m-%d %H:%M:%S")])
                        self.updateRecents()
                        self.show_recommendations("Finding songs..." if artist else "")
                    image = Image.open(data)
                    image.load()
                    self.albumArt = ctk.CTkImage(light_image=image, dark_image=image, size=(ART_SIZE, ART_SIZE))
                    self.albumArtLabel.configure(image=self.albumArt)
                    self.songTitle.configure(text=self.shorten(title, 28))
                    self.artistName.configure(text=self.shorten(artist, 36))
                elif kind == "status":
                    self.heading.configure(text=data)
                elif track == self.track:  # ignore results for a song you've skipped past
                    self.show_recommendations(data)
        except Exception as e:
            print("Display error:", e)
        self.after(100, self.check_updates)

    def ensure_token(self):
        if load_token():
            return
        dialog = ctk.CTkInputDialog(title="ListenBrainz setup",
                                    text="Paste your token from listenbrainz.org/settings")
        token = dialog.get_input()
        if token and token.strip():
            save_token(token)

    def show_recommendations(self, result):
        for widget in self.recFrame.winfo_children():
            widget.destroy()
        self.heading.configure(text="You might like")

        if isinstance(result, str):  # a message, not a list of songs
            ctk.CTkLabel(self.recFrame, text=result, text_color=MUTED, anchor="w").pack(fill="x")
            return

        for song, by in result:
            ctk.CTkButton(self.recFrame, text=self.shorten(f"{song} - {by}", 40), anchor="w",
                          fg_color=BG, hover_color="#2a2638", text_color=MUTED,
                          command=lambda s=song, a=by: self.on_recommendation(s, a)).pack(fill="x")

    skip_api = False  # set if you cancel the Client ID prompt

    def on_recommendation(self, song, artist):
        def open_search():
            os.startfile(f"spotify:search:{quote(f'{song} {artist}', safe='')}")

        if not load_client_id() and not self.skip_api:
            dialog = ctk.CTkInputDialog(title="Spotify setup",
                                        text="Paste your Client ID (Cancel if no Premium)")
            client_id = dialog.get_input()
            if client_id and client_id.strip():
                save_client_id(client_id)
            else:
                self.skip_api = True

        if not load_client_id():
            open_search()
            return

        async def job():
            try:
                await asyncio.to_thread(play_song, song, artist)
            except Exception as e:  # no Premium, no open device, etc.
                print("Couldn't auto-play, opening search instead:", e)
                open_search()

        asyncio.run_coroutine_threadsafe(job(), loop)

    def updateRecents(self):
        with open(listeningDataPath, "r", newline="", encoding="utf-8") as file:
            rows = [row for row in csv.reader(file) if row][1:]  # skip blanks and header

        for widget in self.recentFrame.winfo_children():
            widget.destroy()

        for song, artist, played_at in reversed(rows[-4:-1]):  # skip the newest (current) song
            ctk.CTkButton(self.recentFrame, text=self.shorten(f"{song} - {artist}", 40), anchor="w",
                          fg_color=BG, hover_color="#2a2638", text_color=MUTED,
                          command=lambda s=song, a=artist: self.on_recommendation(s, a)).pack(fill="x")


    def send(self, command):
        asyncio.run_coroutine_threadsafe(command(), loop)

    def on_play_pause(self):
        self.send(playPause)

    def on_next(self):
        self.send(skipNext)

    def on_previous(self):
        self.send(skipPrevious)

    @staticmethod
    def shorten(text, limit):
        text = str(text)
        return text if len(text) <= limit else text[:limit - 1] + "…"

    def make_button(self, parent, symbol, command, size, color, hover):
        return ctk.CTkButton(parent, text=symbol, command=command, width=size, height=size,
                             corner_radius=size // 2, fg_color=color, hover_color=hover,
                             font=("Segoe UI Symbol", size // 2 - 4))
    
    def __init__(self):
        super().__init__(fg_color=BG)

        self.title("mediamanager")
        self.geometry("304x680")
        self.resizable(False, False)
        self.attributes("-topmost", True)  # float above other windows
        self.grid_columnconfigure(0, weight=1)

        placeholder = Image.open(DEFAULT_ART)
        self.albumArt = ctk.CTkImage(light_image=placeholder, dark_image=placeholder, size=(ART_SIZE, ART_SIZE))
        self.albumArtLabel = ctk.CTkLabel(self, image=self.albumArt, text="")
        self.albumArtLabel.grid(row=0, column=0, padx=16, pady=(16, 10))

        self.songTitle = ctk.CTkLabel(self, text="Loading...", text_color="white",
                                      font=("Segoe UI", 17, "bold"), anchor="w")
        self.songTitle.grid(row=1, column=0, padx=16, sticky="ew")

        self.artistName = ctk.CTkLabel(self, text="", text_color=MUTED, font=("Segoe UI", 13), anchor="w")
        self.artistName.grid(row=2, column=0, padx=16, sticky="ew")

        controls = ctk.CTkFrame(self, fg_color="transparent")
        controls.grid(row=3, column=0, pady=(14, 10))

        self.previousButton = self.make_button(controls, "⏮", self.on_previous, 40, BG, "#2a2638")
        self.previousButton.grid(row=0, column=0, padx=10)
        self.playButton = self.make_button(controls, "⏯", self.on_play_pause, 54, ACCENT, "#7656e8")
        self.playButton.grid(row=0, column=1, padx=10)
        self.nextButton = self.make_button(controls, "⏭", self.on_next, 40, BG, "#2a2638")
        self.nextButton.grid(row=0, column=2, padx=10)

        self.heading = ctk.CTkLabel(self, text="You might like", text_color=ACCENT,
                                    font=("Segoe UI", 13, "bold"), anchor="w")
        self.heading.grid(row=4, column=0, padx=16, sticky="ew")
        self.recFrame = ctk.CTkFrame(self, fg_color="transparent")
        self.recFrame.grid(row=5, column=0, padx=10, sticky="ew")

        self.recentHeading = ctk.CTkLabel(self, text="Recently Played", text_color=ACCENT, font=("Segoe UI", 13, "bold"), anchor="w")
        self.recentHeading.grid(row=6, column=0, padx=16, sticky="ew")
        self.recentFrame = ctk.CTkFrame(self, fg_color="transparent")
        self.recentFrame.grid(row=7, column=0, padx=10, sticky="ew")

        self.track = None
        self.after(200, self.ensure_token)

        # Listen for track changes
        self.updates = queue.Queue()
        asyncio.run_coroutine_threadsafe(watch_media(self.updates), loop)
        self.check_updates()


app = App()
app.mainloop()