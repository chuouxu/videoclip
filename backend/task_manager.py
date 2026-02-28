import uuid
from typing import Optional

from models import TaskInfo, TaskStatus


class TaskManager:
    """In-memory task state manager."""

    def __init__(self):
        self._tasks: dict[str, TaskInfo] = {}

    def create_task(self, video_filename: str) -> TaskInfo:
        task_id = uuid.uuid4().hex[:12]
        task = TaskInfo(
            task_id=task_id,
            status=TaskStatus.PENDING,
            video_filename=video_filename,
        )
        self._tasks[task_id] = task
        return task

    def get_task(self, task_id: str) -> Optional[TaskInfo]:
        return self._tasks.get(task_id)

    def update_task(self, task_id: str, **kwargs) -> Optional[TaskInfo]:
        task = self._tasks.get(task_id)
        if not task:
            return None
        for key, value in kwargs.items():
            if hasattr(task, key):
                setattr(task, key, value)
        self._tasks[task_id] = task
        return task

    def list_tasks(self) -> list[TaskInfo]:
        return list(self._tasks.values())


task_manager = TaskManager()
