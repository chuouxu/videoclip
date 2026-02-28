import json
import logging
import os
import shutil
import traceback
import zipfile
from pathlib import Path

import aiofiles
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

logger = logging.getLogger(__name__)

from config import UPLOAD_DIR, OUTPUT_DIR, TEMP_DIR, COVER_DIR, MAX_UPLOAD_SIZE_MB
from models import (
    ASRResult,
    SplitRequest,
    TitleRequest,
    CoverRequest,
    BGMRequest,
    ExportRequest,
    TaskStatus,
)
from task_manager import task_manager
from services.asr_service import run_asr
from services.ai_service import ai_split_sentences, generate_titles_for_clips
from services.cover_service import generate_cover
from services.ffmpeg_service import cut_video_segment, mix_bgm_into_video

app = FastAPI(title="XClip - Video Slicer", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static/covers", StaticFiles(directory=str(COVER_DIR)), name="covers")
app.mount("/static/outputs", StaticFiles(directory=str(OUTPUT_DIR)), name="outputs")


@app.post("/api/upload")
async def upload_video(file: UploadFile = File(...)):
    """Upload a video file and create a new task."""
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided")

    allowed_extensions = {".mp4", ".avi", ".mov", ".mkv", ".wav", ".mp3", ".flv", ".wmv", ".webm"}
    file_ext = Path(file.filename).suffix.lower()
    if file_ext not in allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file format: {file_ext}. Supported: {', '.join(allowed_extensions)}",
        )

    task = task_manager.create_task(file.filename)
    task_upload_dir = UPLOAD_DIR / task.task_id
    task_upload_dir.mkdir(parents=True, exist_ok=True)

    save_path = task_upload_dir / file.filename
    async with aiofiles.open(str(save_path), "wb") as out_file:
        while True:
            chunk = await file.read(1024 * 1024)
            if not chunk:
                break
            await out_file.write(chunk)

    task_manager.update_task(task.task_id, status=TaskStatus.PENDING, current_step="uploaded")

    return {
        "task_id": task.task_id,
        "filename": file.filename,
        "message": "Video uploaded successfully",
    }


@app.post("/api/asr")
async def run_asr_task(request: SplitRequest):
    """Run ASR transcription on the uploaded video."""
    task = task_manager.get_task(request.task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    video_path = str(UPLOAD_DIR / task.task_id / task.video_filename)
    if not os.path.exists(video_path):
        raise HTTPException(status_code=404, detail="Video file not found")

    task_manager.update_task(
        request.task_id,
        status=TaskStatus.PROCESSING,
        current_step="asr",
        progress=0.1,
    )

    try:
        sentences = await run_asr(video_path)
        asr_result = ASRResult(
            sentences=sentences,
            full_text=" ".join(s.text for s in sentences),
        )
        task_manager.update_task(
            request.task_id,
            asr_result=asr_result,
            progress=0.3,
            current_step="asr_completed",
        )
        return {
            "task_id": request.task_id,
            "sentence_count": len(sentences),
            "sentences": [s.model_dump() for s in sentences],
        }
    except Exception as error:
        task_manager.update_task(
            request.task_id,
            status=TaskStatus.FAILED,
            error=str(error),
        )
        raise HTTPException(status_code=500, detail=f"ASR failed: {str(error)}")


@app.post("/api/split")
async def split_video(request: SplitRequest):
    """Use AI to split sentences into clips."""
    task = task_manager.get_task(request.task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    if not task.asr_result or not task.asr_result.sentences:
        raise HTTPException(status_code=400, detail="ASR not completed yet. Run /api/asr first.")

    task_manager.update_task(
        request.task_id,
        status=TaskStatus.PROCESSING,
        current_step="splitting",
        progress=0.4,
    )

    try:
        clips = await ai_split_sentences(task.asr_result.sentences)
        task_manager.update_task(
            request.task_id,
            clips=clips,
            progress=0.5,
            current_step="split_completed",
        )
        return {
            "task_id": request.task_id,
            "clip_count": len(clips),
            "clips": [c.model_dump() for c in clips],
        }
    except Exception as error:
        task_manager.update_task(
            request.task_id,
            status=TaskStatus.FAILED,
            error=str(error),
        )
        raise HTTPException(status_code=500, detail=f"Split failed: {str(error)}")


@app.post("/api/title")
async def generate_titles(request: TitleRequest):
    """Generate titles for all clips."""
    task = task_manager.get_task(request.task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    if not task.clips:
        raise HTTPException(status_code=400, detail="No clips found. Run /api/split first.")

    task_manager.update_task(
        request.task_id,
        status=TaskStatus.PROCESSING,
        current_step="generating_titles",
        progress=0.55,
    )

    try:
        clips_with_titles = await generate_titles_for_clips(task.clips)
        task_manager.update_task(
            request.task_id,
            clips=clips_with_titles,
            progress=0.65,
            current_step="titles_completed",
        )

        # Generate JSON file with clip titles in format {ID: "000:title"}
        titles_dict = {
            str(clip.clip_index): f"{clip.clip_index:03d}:{clip.title or ''}"
            for clip in clips_with_titles
        }
        json_dir = OUTPUT_DIR / request.task_id
        json_dir.mkdir(parents=True, exist_ok=True)
        json_path = json_dir / "clip_titles.json"
        with open(str(json_path), "w", encoding="utf-8") as json_file:
            json.dump(titles_dict, json_file, ensure_ascii=False, indent=2)

        return {
            "task_id": request.task_id,
            "clips": [
                {"clip_index": c.clip_index, "title": c.title, "duration": c.duration}
                for c in clips_with_titles
            ],
            "titles_json_path": str(json_path),
        }
    except Exception as error:
        task_manager.update_task(
            request.task_id,
            status=TaskStatus.FAILED,
            error=str(error),
        )
        raise HTTPException(status_code=500, detail=f"Title generation failed: {str(error)}")


@app.post("/api/cover")
async def generate_covers(request: CoverRequest):
    """Generate cover images for all clips."""
    task = task_manager.get_task(request.task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    if not task.clips:
        raise HTTPException(status_code=400, detail="No clips found. Run /api/split first.")

    video_path = str(UPLOAD_DIR / task.task_id / task.video_filename)

    task_manager.update_task(
        request.task_id,
        status=TaskStatus.PROCESSING,
        current_step="generating_covers",
        progress=0.7,
    )

    try:
        for clip in task.clips:
            cover_path = await generate_cover(video_path, clip, request.task_id)
            clip.cover_path = cover_path

        task_manager.update_task(
            request.task_id,
            clips=task.clips,
            progress=0.8,
            current_step="covers_completed",
        )
        return {
            "task_id": request.task_id,
            "covers": [
                {
                    "clip_index": c.clip_index,
                    "cover_url": f"/static/covers/{request.task_id}/clip_{c.clip_index}_cover.jpg",
                }
                for c in task.clips
            ],
        }
    except Exception as error:
        task_manager.update_task(
            request.task_id,
            status=TaskStatus.FAILED,
            error=str(error),
        )
        raise HTTPException(status_code=500, detail=f"Cover generation failed: {str(error)}")


@app.post("/api/bgm/upload")
async def upload_bgm(task_id: str, file: UploadFile = File(...)):
    """Upload a BGM audio file for a task."""
    task = task_manager.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided")

    allowed_audio_extensions = {".mp3", ".wav", ".aac", ".flac", ".ogg", ".m4a"}
    file_ext = Path(file.filename).suffix.lower()
    if file_ext not in allowed_audio_extensions:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported audio format: {file_ext}. Supported: {', '.join(allowed_audio_extensions)}",
        )

    bgm_dir = UPLOAD_DIR / task_id / "bgm"
    bgm_dir.mkdir(parents=True, exist_ok=True)
    bgm_path = bgm_dir / file.filename

    async with aiofiles.open(str(bgm_path), "wb") as out_file:
        while True:
            chunk = await file.read(1024 * 1024)
            if not chunk:
                break
            await out_file.write(chunk)

    task_manager.update_task(task_id, bgm_path=str(bgm_path))

    return {
        "task_id": task_id,
        "bgm_filename": file.filename,
        "message": "BGM uploaded successfully",
    }


@app.post("/api/export")
async def export_clips(request: ExportRequest):
    """Cut video clips, optionally mix BGM, and package for download."""
    task = task_manager.get_task(request.task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    if not task.clips:
        raise HTTPException(status_code=400, detail="No clips found. Run the pipeline first.")

    video_path = str(UPLOAD_DIR / task.task_id / task.video_filename)
    export_dir = OUTPUT_DIR / task.task_id
    export_dir.mkdir(parents=True, exist_ok=True)

    task_manager.update_task(
        request.task_id,
        status=TaskStatus.PROCESSING,
        current_step="exporting",
        progress=0.85,
    )

    try:
        clips_to_export = task.clips
        if request.selected_clips is not None:
            selected_set = set(request.selected_clips)
            clips_to_export = [c for c in task.clips if c.clip_index in selected_set]

        logger.info("Exporting %d clips for task %s", len(clips_to_export), request.task_id)

        # Use a dedicated sub-directory for export artifacts to avoid conflicts
        export_artifacts_dir = export_dir / "export_files"
        export_artifacts_dir.mkdir(parents=True, exist_ok=True)

        # Auto-generate covers for all clips to export
        for clip in clips_to_export:
            cover_path = await generate_cover(video_path, clip, request.task_id)
            clip.cover_path = cover_path

        for clip in clips_to_export:
            safe_title = (clip.title or f"clip_{clip.clip_index}").replace("/", "_").replace("\\", "_")
            clip_filename = f"{clip.clip_index:03d}_{safe_title}.mp4"
            raw_clip_path = str(export_artifacts_dir / f"raw_{clip_filename}")

            await cut_video_segment(
                video_path,
                clip.start_time,
                clip.end_time,
                raw_clip_path,
            )

            if task.bgm_path and os.path.exists(task.bgm_path):
                final_clip_path = str(export_artifacts_dir / clip_filename)
                await mix_bgm_into_video(
                    raw_clip_path,
                    task.bgm_path,
                    final_clip_path,
                    bgm_volume=0.15,
                )
                try:
                    os.remove(raw_clip_path)
                except OSError:
                    pass
            else:
                final_renamed = str(export_artifacts_dir / clip_filename)
                if raw_clip_path != final_renamed:
                    os.rename(raw_clip_path, final_renamed)
                final_clip_path = final_renamed

            clip.output_path = final_clip_path

            if clip.cover_path and os.path.exists(clip.cover_path):
                cover_dest = str(export_artifacts_dir / f"{clip.clip_index:03d}_{safe_title}_cover.jpg")
                if os.path.abspath(clip.cover_path) != os.path.abspath(cover_dest):
                    shutil.copy2(clip.cover_path, cover_dest)

        # Include titles JSON in export
        titles_json_source = OUTPUT_DIR / request.task_id / "clip_titles.json"
        if titles_json_source.exists():
            dest_json = export_artifacts_dir / "clip_titles.json"
            if titles_json_source.resolve() != dest_json.resolve():
                shutil.copy2(str(titles_json_source), str(dest_json))

        zip_filename = f"xclip_export_{task.task_id}.zip"
        zip_path = str(OUTPUT_DIR / zip_filename)
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zipf:
            for file_path in export_artifacts_dir.iterdir():
                if file_path.is_file():
                    zipf.write(str(file_path), file_path.name)

        # Clean up the temporary export artifacts directory
        try:
            shutil.rmtree(str(export_artifacts_dir))
        except OSError:
            pass

        task_manager.update_task(
            request.task_id,
            clips=task.clips,
            status=TaskStatus.COMPLETED,
            progress=1.0,
            current_step="export_completed",
        )

        return {
            "task_id": request.task_id,
            "download_url": f"/api/download/{task.task_id}/{zip_filename}",
            "clip_count": len(clips_to_export),
            "message": "Export completed successfully",
        }
    except Exception as error:
        logger.error("Export failed for task %s: %s\n%s", request.task_id, error, traceback.format_exc())
        task_manager.update_task(
            request.task_id,
            status=TaskStatus.FAILED,
            error=str(error),
        )
        raise HTTPException(status_code=500, detail=f"Export failed: {str(error)}")


@app.get("/api/download/{task_id}/{filename}")
async def download_file(task_id: str, filename: str):
    """Download an exported file."""
    file_path = OUTPUT_DIR / filename
    if not file_path.exists():
        file_path = OUTPUT_DIR / task_id / filename
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File not found")
    return FileResponse(
        str(file_path),
        media_type="application/octet-stream",
        filename=filename,
    )


@app.get("/api/status/{task_id}")
async def get_task_status(task_id: str):
    """Get the current status of a task."""
    task = task_manager.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    response = {
        "task_id": task.task_id,
        "status": task.status,
        "video_filename": task.video_filename,
        "progress": task.progress,
        "current_step": task.current_step,
        "error": task.error,
        "has_asr": task.asr_result is not None,
        "has_clips": task.clips is not None and len(task.clips) > 0,
        "has_bgm": task.bgm_path is not None,
        "clip_count": len(task.clips) if task.clips else 0,
    }

    if task.clips:
        response["clips"] = [c.model_dump() for c in task.clips]
    if task.asr_result:
        response["sentences"] = [s.model_dump() for s in task.asr_result.sentences]

    return response


@app.get("/api/health")
async def health_check():
    return {"status": "ok", "service": "XClip Video Slicer"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
