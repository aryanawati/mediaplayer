import customtkinter as ctk
import asyncio
from winrt.windows.media.control import GlobalSystemMediaTransportControlsSessionManager as MediaManager
from PIL import Image
from mediaData import nowPlaying

currentMedia = asyncio.run(nowPlaying())
if currentMedia == None:
    currentSongTitle = "No Song Playing"
    currentArtist = ""
    currentAlbumArt = r"images\defaultAlbumArt.jpg"
else:
    currentSongTitle = currentMedia.title
    currentArtist = currentMedia.artist
    currentAlbumArt = r"images\album_art.png"

class App(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("mediamanager")
        self.geometry("400x600")
        self.grid_columnconfigure(0, weight=1)

        self.titleframe = ctk.CTkFrame(self)
        self.titleframe.grid(row=0, column=0, padx=20, pady=10, sticky="ew")

        self.titleframe.grid_columnconfigure(0, weight=1)

        self.mediatitle = ctk.CTkLabel(self.titleframe, text="Media Player")
        self.mediatitle.grid(row=0, column=0, padx=20, pady=20, sticky="ew")

        self.mediacontentframe = ctk.CTkFrame(self)
        self.mediacontentframe.grid(row=1, column=0, padx=20, pady=10, sticky="ew")
        self.mediacontentframe.grid_columnconfigure(0, weight=1)
        
        self.albumArt = ctk.CTkImage(light_image=Image.open(currentAlbumArt), dark_image=Image.open(currentAlbumArt), size=(220,220))
        self.albumArtLabel = ctk.CTkLabel(self.mediacontentframe, image=self.albumArt, text="")
        self.albumArtLabel.grid(row=0, column=0, padx=20, pady=20)

        self.songTitle = ctk.CTkLabel(self.mediacontentframe, text=str(currentSongTitle))
        self.songTitle.grid(row=1, column=0, padx=20, pady=5)

        self.artistName = ctk.CTkLabel(self.mediacontentframe, text=str(currentArtist))
        self.artistName.grid(row=2, column=0, padx=20, pady=5)


app = App()
app.mainloop()