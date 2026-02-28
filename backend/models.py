from pydantic import BaseModel
from typing import Optional
from enum import Enum


class TaskStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class Sentence(BaseModel):
    index: int
    text: str
    start_time: float
    end_time: float


class Clip(BaseModel):
    clip_index: int
    sentences: list[Sentence]
    start_time: float
    end_time: float
    duration: float
    title: Optional[str] = None
    cover_path: Optional[str] = None
    output_path: Optional[str] = None


class ASRResult(BaseModel):
    sentences: list[Sentence]
    full_text: str


class SplitRequest(BaseModel):
    task_id: str


class TitleRequest(BaseModel):
    task_id: str


class CoverRequest(BaseModel):
    task_id: str


class BGMRequest(BaseModel):
    task_id: str
    bgm_volume: float = 0.15


class ExportRequest(BaseModel):
    task_id: str
    selected_clips: Optional[list[int]] = None


class TaskInfo(BaseModel):
    task_id: str
    status: TaskStatus
    video_filename: Optional[str] = None
    asr_result: Optional[ASRResult] = None
    clips: Optional[list[Clip]] = None
    bgm_path: Optional[str] = None
    progress: float = 0.0
    current_step: Optional[str] = None
    error: Optional[str] = None
