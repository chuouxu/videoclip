import asyncio
import json
import subprocess
from pathlib import Path

from config import FFMPEG_PATH, FFPROBE_PATH, TEMP_DIR, OUTPUT_DIR


async def get_video_duration(video_path: str) -> float:
    """Get video duration in seconds using ffprobe."""
    command = [
        FFPROBE_PATH,
        "-v", "quiet",
        "-print_format", "json",
        "-show_format",
        video_path,
    ]
    process = await asyncio.create_subprocess_exec(
        *command,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout, stderr = await process.communicate()
    if process.returncode != 0:
        raise RuntimeError(f"ffprobe failed: {stderr.decode()}")
    info = json.loads(stdout.decode())
    return float(info["format"]["duration"])


async def extract_audio(video_path: str, output_audio_path: str) -> str:
    """Extract audio track from video as WAV for ASR processing."""
    command = [
        FFMPEG_PATH,
        "-i", video_path,
        "-vn",
        "-acodec", "pcm_s16le",
        "-ar", "16000",
        "-ac", "1",
        "-y",
        output_audio_path,
    ]
    process = await asyncio.create_subprocess_exec(
        *command,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    _, stderr = await process.communicate()
    if process.returncode != 0:
        raise RuntimeError(f"Audio extraction failed: {stderr.decode()}")
    return output_audio_path


async def cut_video_segment(
    video_path: str,
    start_time: float,
    end_time: float,
    output_path: str,
) -> str:
    """Cut a segment from the video without re-encoding (fast)."""
    duration = end_time - start_time
    command = [
        FFMPEG_PATH,
        "-ss", str(start_time),
        "-i", video_path,
        "-t", str(duration),
        "-c", "copy",
        "-avoid_negative_ts", "make_zero",
        "-y",
        output_path,
    ]
    process = await asyncio.create_subprocess_exec(
        *command,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    _, stderr = await process.communicate()
    if process.returncode != 0:
        raise RuntimeError(f"Video cutting failed: {stderr.decode()}")
    return output_path


async def extract_frame_at(video_path: str, timestamp: float, output_image_path: str) -> str:
    """Extract a single frame from video at the given timestamp."""
    command = [
        FFMPEG_PATH,
        "-ss", str(timestamp),
        "-i", video_path,
        "-frames:v", "1",
        "-q:v", "2",
        "-y",
        output_image_path,
    ]
    process = await asyncio.create_subprocess_exec(
        *command,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    _, stderr = await process.communicate()
    if process.returncode != 0:
        raise RuntimeError(f"Frame extraction failed: {stderr.decode()}")
    return output_image_path


async def prepend_cover_frame(
    video_path: str,
    cover_image_path: str,
    output_path: str,
    frame_duration: float = 2.0,
) -> str:
    """Prepend a cover image as the first frame(s) of the video, lasting frame_duration seconds."""
    command = [
        FFMPEG_PATH,
        "-loop", "1",
        "-t", str(frame_duration),
        "-i", cover_image_path,
        "-i", video_path,
        "-filter_complex",
        "[0:v]fps=30,format=yuv420p,scale=trunc(iw/2)*2:trunc(ih/2)*2[cover];"
        "[1:v]fps=30,format=yuv420p,scale=trunc(iw/2)*2:trunc(ih/2)*2[main];"
        "[cover][main]concat=n=2:v=1:a=0[outv];"
        "[1:a]adelay=delays=" + str(int(frame_duration * 1000)) + "|" + str(int(frame_duration * 1000)) + "[outa]",
        "-map", "[outv]",
        "-map", "[outa]",
        "-c:v", "libx264",
        "-preset", "fast",
        "-crf", "18",
        "-c:a", "aac",
        "-b:a", "192k",
        "-y",
        output_path,
    ]
    process = await asyncio.create_subprocess_exec(
        *command,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    _, stderr = await process.communicate()
    if process.returncode != 0:
        raise RuntimeError(f"Cover frame prepend failed: {stderr.decode()}")
    return output_path


async def mix_bgm_into_video(
    video_path: str,
    bgm_path: str,
    output_path: str,
    bgm_volume: float = 0.15,
) -> str:
    """Mix BGM audio into video, looping BGM if shorter than video."""
    video_duration = await get_video_duration(video_path)

    filter_complex = (
        f"[1:a]aloop=loop=-1:size=2e+09,atrim=0:{video_duration},"
        f"volume={bgm_volume}[bgm];"
        f"[0:a][bgm]amix=inputs=2:duration=first:dropout_transition=2[aout]"
    )

    command = [
        FFMPEG_PATH,
        "-i", video_path,
        "-i", bgm_path,
        "-filter_complex", filter_complex,
        "-map", "0:v",
        "-map", "[aout]",
        "-c:v", "copy",
        "-c:a", "aac",
        "-b:a", "192k",
        "-shortest",
        "-y",
        output_path,
    ]
    process = await asyncio.create_subprocess_exec(
        *command,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    _, stderr = await process.communicate()
    if process.returncode != 0:
        raise RuntimeError(f"BGM mixing failed: {stderr.decode()}")
    return output_path


async def split_audio_for_asr(audio_path: str, chunk_duration_seconds: int = 600) -> list[dict]:
    """Split long audio into chunks for ASR processing.
    Returns list of dicts with 'path' and 'offset' keys.
    """
    total_duration = await get_video_duration(audio_path)
    chunks = []
    offset = 0.0

    while offset < total_duration:
        chunk_end = min(offset + chunk_duration_seconds, total_duration)
        chunk_path = str(TEMP_DIR / f"audio_chunk_{int(offset)}.wav")

        command = [
            FFMPEG_PATH,
            "-ss", str(offset),
            "-i", audio_path,
            "-t", str(chunk_end - offset),
            "-acodec", "pcm_s16le",
            "-ar", "16000",
            "-ac", "1",
            "-y",
            chunk_path,
        ]
        process = await asyncio.create_subprocess_exec(
            *command,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        _, stderr = await process.communicate()
        if process.returncode != 0:
            raise RuntimeError(f"Audio splitting failed: {stderr.decode()}")

        chunks.append({"path": chunk_path, "offset": offset})
        offset = chunk_end

    return chunks
