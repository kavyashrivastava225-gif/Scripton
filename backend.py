from pathlib import Path
import logging
import re
import json
import tempfile
from threading import Lock
from urllib.parse import urlencode
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, HttpUrl
from youtube_transcript_api import YouTubeTranscriptApi

try:
    from faster_whisper import WhisperModel
except ImportError:
    WhisperModel = None

ROOT = Path(__file__).parent
ASSETS = ROOT / "public" / "assets"
app = FastAPI(title="Scripton MVP")
app.mount("/assets", StaticFiles(directory=ASSETS), name="assets")
_whisper_model = None
_model_lock = Lock()
_instagram_lock = Lock()

class TranscriptRequest(BaseModel):
    url: HttpUrl

def video_id(url: str) -> str:
    match = re.search(r"(?:youtu\.be/|youtube\.com/(?:watch\?.*?v=|embed/|shorts/))([A-Za-z0-9_-]{11})", url)
    if not match:
        raise HTTPException(400, "Enter a valid YouTube video, Short, or youtu.be link.")
    return match.group(1)

def timestamp(seconds: float) -> str:
    total = int(seconds)
    hours, remainder = divmod(total, 3600)
    minutes, seconds = divmod(remainder, 60)
    return f"{hours:02}:{minutes:02}:{seconds:02}" if hours else f"{minutes:02}:{seconds:02}"

def duration_label(seconds):
    if not seconds:
        return None
    return timestamp(seconds)

def video_title(url: str, fallback: str) -> str:
    return video_metadata(url, fallback)["title"]

def video_metadata(url: str, fallback: str):
    try:
        endpoint = "https://www.youtube.com/oembed?" + urlencode({"url": url, "format": "json"})
        request = Request(endpoint, headers={"User-Agent": "ScriptonMVP/1.0"})
        with urlopen(request, timeout=4) as response:
            metadata = json.loads(response.read())
            return {"title": metadata.get("title") or fallback, "thumbnail": metadata.get("thumbnail_url")}
    except Exception:
        return {"title": fallback, "thumbnail": None}

def _run_instagram_transcription(url: str):
    if WhisperModel is None:
        raise HTTPException(503, "Instagram speech transcription is not enabled on the hosted Vercel MVP. YouTube transcripts are available now. For Instagram, run the app locally with requirements-local.txt and FFmpeg.")
    try:
        import yt_dlp
    except ImportError as exc:
        raise HTTPException(503, "Instagram support needs yt-dlp. Install the requirements and restart the app.") from exc

    global _whisper_model
    with tempfile.TemporaryDirectory(prefix="scripton-") as temp_dir:
        options = {
            "format": "bestaudio/best",
            "outtmpl": str(Path(temp_dir) / "media.%(ext)s"),
            "noplaylist": True,
            "quiet": True,
            "no_warnings": True,
            "noprogress": True,
            "socket_timeout": 20,
            "retries": 1,
            "max_filesize": 100 * 1024 * 1024,
            "match_filter": lambda info, incomplete: "This Reel is longer than the 20-minute MVP limit." if info.get("duration") and info["duration"] > 1200 else None,
        }
        try:
            with yt_dlp.YoutubeDL(options) as downloader:
                info = downloader.extract_info(url, download=True)
            media_files = list(Path(temp_dir).glob("media.*"))
            if not media_files:
                raise HTTPException(422, "Instagram did not provide an accessible audio track for this Reel.")
            with _model_lock:
                if _whisper_model is None:
                    _whisper_model = WhisperModel("base", device="cpu", compute_type="int8")
                model = _whisper_model
            pieces, segments = model.transcribe(str(media_files[0]), beam_size=1, vad_filter=True)
            rendered = []
            for piece in pieces:
                line = piece.text.strip()
                if line:
                    start = timestamp(piece.start)
                    rendered.append({"start": start, "text": line})
            text = "\n".join(f"{item['start']}  {item['text']}" for item in rendered)
            if not text:
                raise HTTPException(422, "No speech was detected in this Reel.")
            return {"title": info.get("title") or "Instagram Reel transcript", "thumbnail": info.get("thumbnail"), "duration": duration_label(info.get("duration")), "platform": "Instagram", "transcript": text, "segments": rendered, "word_count": sum(len(item["text"].split()) for item in rendered)}
        except HTTPException:
            raise
        except Exception as exc:
            logging.exception("Instagram transcription failed")
            message = str(exc).lower()
            if "ffmpeg" in message:
                raise HTTPException(503, "FFmpeg is required for local audio transcription. Install FFmpeg and restart the app.") from exc
            raise HTTPException(422, "This Reel could not be accessed. It may be private, restricted, or blocked by Instagram.") from exc

def instagram_transcript(url: str):
    if not _instagram_lock.acquire(blocking=False):
        raise HTTPException(429, "Another Reel is being processed. Please try again in a moment.")
    try:
        return _run_instagram_transcription(url)
    finally:
        _instagram_lock.release()

@app.get("/")
def home():
    return FileResponse(ROOT / "index.html")

@app.post("/api/transcript")
def transcript(request: TranscriptRequest):
    url = str(request.url)
    parsed_url = urlsplit(url)
    if parsed_url.hostname and parsed_url.hostname.lower() in {"instagram.com", "www.instagram.com"}:
        if not re.match(r"^/(?:reel|reels|p)/[A-Za-z0-9_-]+/?$", parsed_url.path):
            raise HTTPException(400, "Paste a public Instagram Reel link.")
        return instagram_transcript(url)
    if "youtube.com" not in url and "youtu.be" not in url:
        raise HTTPException(400, "Paste a YouTube video or public Instagram Reel link.")
    identifier = video_id(url)
    try:
        fetched = YouTubeTranscriptApi().fetch(identifier)
        segments = [{"start": timestamp(item.start), "text": item.text.strip()} for item in fetched if item.text.strip()]
        text = "\n".join(f"{item['start']}  {item['text']}" for item in segments)
        if not text:
            raise HTTPException(422, "No captions were found for this video.")
        fallback = f"YouTube video · {identifier}"
        metadata = video_metadata(url, fallback)
        return {**metadata, "platform": "YouTube", "transcript": text, "segments": segments, "word_count": sum(len(item["text"].split()) for item in segments)}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(422, "Captions could not be retrieved. This video may be private, restricted, or have captions disabled.") from exc

