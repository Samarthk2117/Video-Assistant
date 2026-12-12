from pathlib import Path
import re
import shutil
from urllib.parse import urlparse

import requests
import yt_dlp
from yt_dlp.utils import DownloadError
from pydub import AudioSegment
from pydub.utils import which


DOWNLOAD_DIR = Path(__file__).resolve().parents[1] / "downloads"
DOWNLOAD_DIR.mkdir(exist_ok=True)


def ensure_ffmpeg() -> None:
    if not which("ffmpeg") or not which("ffprobe"):
        raise RuntimeError(
            "FFmpeg/ffprobe was not found on PATH. Install FFmpeg and restart the terminal/app."
        )


def is_url(source: str) -> bool:
    parsed = urlparse(source)
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)


def get_js_runtimes() -> dict:
    node_path = shutil.which("node")
    if node_path:
        return {"node": {"path": node_path}}
    return {}


def yt_dlp_base_opts() -> dict:
    return {
        "quiet": True,
        "noplaylist": True,
        "js_runtimes": get_js_runtimes(),
        "remote_components": ["ejs:github"],
    }


def clean_caption_text(text: str) -> str:
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"\[[^\]]+\]", "", text)
    text = text.replace("&amp;", "&").replace("&quot;", '"').replace("&#39;", "'")
    return " ".join(text.split())


def parse_vtt(vtt_text: str) -> str:
    lines = []
    last_line = None

    for raw_line in vtt_text.splitlines():
        line = raw_line.strip()
        if (
            not line
            or line == "WEBVTT"
            or line.startswith(("Kind:", "Language:", "NOTE", "STYLE"))
            or "-->" in line
            or line.isdigit()
        ):
            continue

        cleaned = clean_caption_text(line)
        if cleaned and cleaned != last_line:
            lines.append(cleaned)
            last_line = cleaned

    return " ".join(lines)


def _pick_caption_track(captions: dict, preferred_languages: list[str]) -> dict | None:
    if not captions:
        return None

    language_keys = list(captions.keys())
    ordered_keys = []
    for preferred in preferred_languages:
        ordered_keys.extend([key for key in language_keys if key == preferred])
        ordered_keys.extend([key for key in language_keys if key.startswith(f"{preferred}-")])
    ordered_keys.extend(language_keys)

    seen = set()
    for key in ordered_keys:
        if key in seen:
            continue
        seen.add(key)
        tracks = captions.get(key) or []
        vtt_track = next((track for track in tracks if track.get("ext") == "vtt"), None)
        if vtt_track and vtt_track.get("url"):
            return vtt_track

    return None


def extract_youtube_transcript(url: str, language: str = "english") -> str:
    preferred_languages = ["en"]
    if language.lower() == "hinglish":
        preferred_languages = ["hi", "en"]

    ydl_opts = {
        **yt_dlp_base_opts(),
        "skip_download": True,
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
    except DownloadError:
        return ""

    captions = info.get("subtitles") or {}
    automatic_captions = info.get("automatic_captions") or {}
    track = _pick_caption_track(captions, preferred_languages)
    if track is None:
        track = _pick_caption_track(automatic_captions, preferred_languages)
    if track is None:
        return ""

    response = requests.get(track["url"], timeout=60)
    response.raise_for_status()
    transcript = parse_vtt(response.text)
    return transcript if len(transcript.split()) >= 20 else ""


def download_youtube_audio(url: str) -> str:
    ensure_ffmpeg()
    output_template = str(DOWNLOAD_DIR / "%(title)s.%(ext)s")
    ydl_opts = {
        **yt_dlp_base_opts(),
        "format": "bestaudio/best",
        "outtmpl": output_template,
        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "wav",
                "preferredquality": "192",
            }
        ],
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            filename = ydl.prepare_filename(info)
    except DownloadError as exc:
        raise RuntimeError(
            "YouTube blocked the download. Try updating yt-dlp with "
            "'python -m pip install -U yt-dlp', or upload the audio/video file directly."
        ) from exc

    return str(Path(filename).with_suffix(".wav"))


def convert_to_wav(input_path: str) -> str:
    ensure_ffmpeg()
    source_path = Path(input_path).expanduser()
    if not source_path.exists():
        raise FileNotFoundError(f"Local file not found: {source_path}")
    if not source_path.is_file():
        raise ValueError(f"Expected a file path, got: {source_path}")

    output_path = source_path.with_name(f"{source_path.stem}_converted.wav")
    audio = AudioSegment.from_file(source_path)
    audio = audio.set_channels(1).set_frame_rate(16000)
    audio.export(output_path, format="wav")
    return str(output_path)


def chunk_audio(wav_path: str, chunk_minutes: int = 10) -> list[str]:
    audio = AudioSegment.from_wav(wav_path)
    if len(audio) == 0:
        raise ValueError("The audio file is empty.")

    chunk_ms = chunk_minutes * 60 * 1000
    wav = Path(wav_path)
    chunks = []

    for i, start in enumerate(range(0, len(audio), chunk_ms)):
        chunk = audio[start : start + chunk_ms]
        chunk_path = wav.with_name(f"{wav.stem}_chunk_{i}.wav")
        chunk.export(chunk_path, format="wav")
        chunks.append(str(chunk_path))

    return chunks


def process_input(source: str) -> list[str]:
    source = source.strip().strip('"')
    if not source:
        raise ValueError("Please provide a YouTube URL or local file path.")

    if is_url(source):
        print("Detected URL. Downloading audio...")
        wav_path = download_youtube_audio(source)
    else:
        print("Detected local file. Converting to WAV...")
        wav_path = convert_to_wav(source)

    print("Chunking audio...")
    chunks = chunk_audio(wav_path)
    print(f"Audio ready - {len(chunks)} chunk(s) created.")
    return chunks
