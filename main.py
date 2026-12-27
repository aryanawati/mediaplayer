import asyncio
import queue
import threading

import customtkinter as ctk
from PIL import Image
from winrt.windows.media.control import GlobalSystemMediaTransportControlsSessionManager as MediaManager

from mediaData import playPause, skipNext, skipPrevious, updateMediaControls

DEFAULT_ART = r"images\defaultAlbumArt.jpg"
BG = "#14121c"
ACCENT = "#8b6cf6"
MUTED = "#a7a3b8"
ART_SIZE = 272

# All WinRT work runs on this background loop so the window never blocks
loop = asyncio.new_event_loop()
threading.Thread(target=loop.run_forever, daemon=True).start()


async def watch_media(updates):
    # Runs on the background thread and sleeps until Windows reports a change
    changed = asyncio.Event()

    def notify(sender, args):
        # WinRT calls this from its own thread, so pass the signal to our loop
        loop.call_soon_threadsafe(changed.set)

    manager = await MediaManager.request_async()
    manager.add_current_session_changed(notify)  # a different player took over
    session, token = None, None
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
            updates.put(await updateMediaControls())
        except Exception as e:
            print("Media error:", e)


class App(ctk.CTk):
    def check_updates(self):
        # Runs on the main thread, so it's safe to update widgets here
        try:
            while not self.updates.empty():
                title, artist, art_path = self.updates.get()
                image = Image.open(art_path)
                image.load()
                self.albumArt = ctk.CTkImage(light_image=image, dark_image=image, size=(ART_SIZE, ART_SIZE))
                self.albumArtLabel.configure(image=self.albumArt)
                self.songTitle.configure(text=self.shorten(title, 28))
                self.artistName.configure(text=self.shorten(artist, 36))
        except Exception as e:
            print("Display error:", e)
        self.after(100, self.check_updates)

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
        self.geometry("304x440")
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

        # Listen for track changes
        self.updates = queue.Queue()
        asyncio.run_coroutine_threadsafe(watch_media(self.updates), loop)
        self.check_updates()


app = App()
app.mainloop()