from winrt.windows.media.control import GlobalSystemMediaTransportControlsSessionManager as MediaManager
from io import BytesIO
import asyncio
from PIL import Image
from winrt.windows.storage.streams import InputStreamOptions

async def getCurrentSession():
    manager = await MediaManager.request_async()
    return manager.get_current_session()

async def getAlbumArt(mediaInfo):
    if mediaInfo.thumbnail is None:
        return None
    stream = await mediaInfo.thumbnail.open_read_async()
    buffer = bytearray(stream.size)
    result = await stream.read_async(buffer, stream.size, InputStreamOptions.NONE)
    imageBytes = bytes(result)
    image = Image.open(BytesIO(imageBytes))
    return image.copy()

async def nowPlaying():
    manager = await MediaManager.request_async()
    current_session = manager.get_current_session()
    if current_session is None:
        print("No compatible media session is active.")
        return
    media_info = await current_session.try_get_media_properties_async()

    albumArt = await getAlbumArt(media_info)
    if albumArt:
        albumArt.save("images/album_art.png")
        print("Album art saved.")
    else:
        print("No Album Art Available.")
    return media_info

async def playPause():
    session = await getCurrentSession()
    if session is None:
        return False
    return await session.try_toggle_play_pause_async()

async def skipNext():
    session = await getCurrentSession()
    if session is None:
        return False
    return await session.try_skip_next_async()

async def skipPrevious():
    session = await getCurrentSession()
    if session is None:
        return False
    return await session.try_skip_previous_async()

async def updateMediaControls():
    currentMedia = await nowPlaying()
    if currentMedia == None:
        currentSongTitle = "No Song Playing"
        currentArtist = ""
        currentAlbumArt = r"images\defaultAlbumArt.jpg"
    else:
        currentSongTitle = currentMedia.title
        currentArtist = currentMedia.artist
        currentAlbumArt = r"images\album_art.png"
    return currentSongTitle, currentArtist, currentAlbumArt
