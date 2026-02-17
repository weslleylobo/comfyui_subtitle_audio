import os

from aiohttp import web
from server import PromptServer
import folder_paths

from .nodes import (
    ReadSRTSubtitles,
    PlanTTSSpeeds,
    AssembleAudioByTimeline,
    FitAudioToDuration,
    ReplaceVideoAudioFromAUDIO,
    LoadMediaAudioWithPath,
    NumbersToWords,  
)


# Diz pro ComfyUI carregar os arquivos JS desse pacote
# Estrutura esperada: custom_nodes/SEU_PACOTE/web/js/media_upload.js
WEB_DIRECTORY = "./web/js"

routes = PromptServer.instance.routes


@routes.post("/upload/media")
async def upload_media(request):
    post = await request.post()
    f = post.get("media")

    if f is None or not hasattr(f, "file"):
        return web.json_response({"error": "missing_file"}, status=400)

    filename = os.path.basename(getattr(f, "filename", "") or "")
    if filename == "":
        return web.json_response({"error": "empty_filename"}, status=400)

    ext = os.path.splitext(filename)[1].lower()
    allowed = {
        ".wav", ".mp3", ".flac", ".m4a", ".aac", ".ogg", ".wma",
        ".mp4", ".mkv", ".mov", ".webm", ".avi", ".m4v"
    }
    if ext not in allowed:
        return web.json_response({"error": "invalid_extension", "ext": ext}, status=400)

    input_dir = folder_paths.get_input_directory()
    os.makedirs(input_dir, exist_ok=True)

    save_path = os.path.join(input_dir, filename)

    # Se já existir, cria nome incremental: name_1.ext, name_2.ext...
    if os.path.exists(save_path):
        base, ext2 = os.path.splitext(filename)
        i = 1
        while True:
            cand = os.path.join(input_dir, f"{base}_{i}{ext2}")
            if not os.path.exists(cand):
                save_path = cand
                filename = os.path.basename(cand)
                break
            i += 1

    with open(save_path, "wb") as out:
        out.write(f.file.read())

    return web.json_response({"name": filename})


NODE_CLASS_MAPPINGS = {
    "ReadSRTSubtitles": ReadSRTSubtitles,
    "PlanTTSSpeeds": PlanTTSSpeeds,
    "AssembleAudioByTimeline": AssembleAudioByTimeline,
    "FitAudioToDuration": FitAudioToDuration,
    "ReplaceVideoAudioFromAUDIO": ReplaceVideoAudioFromAUDIO,
    "LoadMediaAudioWithPath": LoadMediaAudioWithPath,
    "NumbersToWords": NumbersToWords,  # <- novo
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "ReadSRTSubtitles": "Read SRT Subtitles (Text+Time)",
    "PlanTTSSpeeds": "Plan TTS Speeds (Fit per Subtitle)",
    "AssembleAudioByTimeline": "Assemble Audio (Timeline Start/End)",
    "FitAudioToDuration": "Fit Audio to Duration (Resample/Pad)",
    "ReplaceVideoAudioFromAUDIO": "Replace Video Audio (from AUDIO + FFmpeg)",
    "LoadMediaAudioWithPath": "Load Audio/Video (Input) + Path",
    "NumbersToWords": "Numbers → Words (num2words)",  # <- novo
}


__all__ = [
    "NODE_CLASS_MAPPINGS",
    "NODE_DISPLAY_NAME_MAPPINGS",
    "WEB_DIRECTORY",
]
