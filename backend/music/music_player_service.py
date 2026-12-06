
import os
import vlc

# VLC installation paths
VLC_PATH = r"C:\Program Files\VideoLAN\VLC"
VLC_PLUGIN_PATH = os.path.join(VLC_PATH, "plugins")

# Make VLC DLL files available to Python
vlc_dll_handle = None

if hasattr(os, "add_dll_directory"):
    vlc_dll_handle = os.add_dll_directory(VLC_PATH)

# Set VLC plugin directory
os.environ["VLC_PLUGIN_PATH"] = VLC_PLUGIN_PATH

# Initialize VLC engine
vlc_instance = vlc.Instance()

# Create a reusable media player
media_player = vlc_instance.media_player_new()

# Current music information
current_music = None

# Music playback queue
music_queue = []

# Current queue position
queue_index = -1
