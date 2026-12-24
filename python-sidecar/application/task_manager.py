import logging
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass, field
from enum import Enum
from pickle import NONE
from threading import Event, Lock
from typing import Any, Callable
from uuid import uuid4


class TaskStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class TaskCancelled(Exception):
    """Raised when a running task detects a cancellation request."""


@dataclass
class Task:
    id: str

    status: TaskStatus = TaskStatus.PENDING

    progress: int = 0
    total: int = 0
    message: str | None = None

    result: Any = None
    error: str | None = None

    start_event: Event = field(default_factory=Event)
    cancel_event: Event = field(default_factory=Event)
    future: Future | None = None

@dataclass(frozen=True)
class TaskSnapshot:
    id: str

    status: TaskStatus

    progress: int
    total: int
    message: str | None

    result: Any
    error: str | None

class TaskContext:
    def __init__(self, manager: "TaskManager", task_id: str):
        self._manager = manager
        self.task_id = task_id

    def report_progress(
        self,
        completed: int,
        total: int,
        message: str | None = None,
    ):
        self._manager.update_progress(
            self.task_id,
            completed,
            total,
            message,
        )

    def raise_if_cancelled(self):
        if self._manager.is_cancelled(self.task_id):
            raise TaskCancelled(
                f"Task {self.task_id} was cancelled"
            )


class TaskManager:

    def __init__(
        self,
        max_workers: int = 1,
        event_callback: Callable[[dict], None] | None = None,
    ):
        self._executor = ThreadPoolExecutor(
            max_workers=max_workers,
            thread_name_prefix="media-tagger",
        )

        self._tasks: dict[str, Task] = {}
        self.logger = logging.getLogger(__name__)
        self._lock = Lock()
        self._accepting_tasks = True
        self._event_callback = event_callback

    # ---------------------------------------------------------
    # Events
    # ---------------------------------------------------------

    def _emit(self, event: dict):
        if self._event_callback is None:
            return

        try:
            self._event_callback(event)
        except Exception as e:
            # Notification failures must not crash task execution.
            self.logger.error(e)
            pass

    def _emit_status(
        self,
        task_id: str,
        status: TaskStatus,
        **extra,
    ):
        self._emit({
            "method": f"task.{status.value}",
            "params": {
                "task_id": task_id,
                **extra,
            },
        })

    # ---------------------------------------------------------
    # Submission
    # ---------------------------------------------------------

    def submit(
        self,
        operation: Callable,
        *args,
        **kwargs,
    ) -> str:

        task_id = str(uuid4())
        task = Task(id=task_id)

        with self._lock:
            if not self._accepting_tasks:
                raise RuntimeError(
                    "TaskManager is shutting down"
                )

            self._tasks[task_id] = task

            # Submit while holding the lock so the worker cannot
            # transition the task before its Future is assigned.
            task.future = self._executor.submit(
                self._execute,
                task_id,
                operation,
                args,
                kwargs,
            )

        self._emit_status(
            task_id,
            TaskStatus.PENDING,
        )

        task.start_event.set()

        return task_id

    # ---------------------------------------------------------
    # Execution
    # ---------------------------------------------------------

    def _execute(
        self,
        task_id: str,
        operation: Callable,
        args: tuple,
        kwargs: dict,
    ):
        with self._lock:
            task = self._tasks[task_id]

        task.start_event.wait()

        with self._lock:
            if task.cancel_event.is_set():
                task.status = TaskStatus.CANCELLED
                cancelled_before_start = True
            else:
                task.status = TaskStatus.RUNNING
                cancelled_before_start = False

        if cancelled_before_start:
            self._emit_status(
                task_id,
                TaskStatus.CANCELLED,
            )
            return

        self._emit_status(
            task_id,
            TaskStatus.RUNNING,
        )

        context = TaskContext(self, task_id)

        try:
            result = operation(
                context,
                *args,
                **kwargs,
            )

            with self._lock:
                task = self._tasks[task_id]

                if task.cancel_event.is_set():
                    task.status = TaskStatus.CANCELLED
                    task.result = None
                    cancelled = True
                else:
                    task.status = TaskStatus.COMPLETED
                    task.result = result
                    cancelled = False

            if cancelled:
                self._emit_status(
                    task_id,
                    TaskStatus.CANCELLED,
                )
            else:
                self._emit_status(
                    task_id,
                    TaskStatus.COMPLETED,
                )

        except TaskCancelled:
            with self._lock:
                task = self._tasks[task_id]
                task.status = TaskStatus.CANCELLED

            self._emit_status(
                task_id,
                TaskStatus.CANCELLED,
            )

        except Exception as exc:
            with self._lock:
                task = self._tasks[task_id]
                task.status = TaskStatus.FAILED
                task.error = str(exc)

            self._emit_status(
                task_id,
                TaskStatus.FAILED,
                error=str(exc),
            )

    # ---------------------------------------------------------
    # Progress
    # ---------------------------------------------------------

    def update_progress(
        self,
        task_id: str,
        completed: int,
        total: int,
        message: str | None = None,
    ):
        self.logger.debug(f"Updating progress for task {task_id} with completed {completed}/{total}")
        if total < 0 or completed < 0 or completed > total:
            raise ValueError("Invalid progress values")

        with self._lock:
            task = self._tasks.get(task_id)

            self.logger.debug(f"Task: {task.id if task is not None else str(None)}")

            if task is None:
                return

            if task.status != TaskStatus.RUNNING:
                return

            if task.cancel_event.is_set():
                return

            task.progress = completed
            task.total = total
            task.message = message


        self._emit({
            "method": "task.progress",
            "params": {
                "task_id": task_id,
                "completed": completed,
                "total": total,
                "message": message,
            },
        })

    # ---------------------------------------------------------
    # Retrieval
    # ---------------------------------------------------------

    @staticmethod
    def _create_snapshot(task: Task) -> TaskSnapshot:
        return TaskSnapshot(
            id=task.id,
            status=task.status,
            progress=task.progress,
            total=task.total,
            message=task.message,
            result=task.result,
            error=task.error,
        )

    def get_task(self, task_id: str) -> TaskSnapshot | None:
        with self._lock:
            task = self._tasks.get(task_id)
            if task is None:
                return None

            return self._create_snapshot(task)

    def is_cancelled(self, task_id: str) -> bool:
        with self._lock:
            task = self._tasks.get(task_id)

            return (
                task is None
                or task.cancel_event.is_set()
            )

    # ---------------------------------------------------------
    # Cancellation
    # ---------------------------------------------------------

    def cancel(self, task_id: str) -> bool:
        cancelled_immediately = False

        with self._lock:
            task = self._tasks.get(task_id)

            if task is None:
                return False

            if task.status not in (
                TaskStatus.PENDING,
                TaskStatus.RUNNING,
            ):
                return False

            task.cancel_event.set()

            if task.status == TaskStatus.PENDING:
                if task.future and task.future.cancel():
                    task.status = TaskStatus.CANCELLED
                    cancelled_immediately = True

        if cancelled_immediately:
            self._emit_status(
                task_id,
                TaskStatus.CANCELLED,
            )

        return True

    # ---------------------------------------------------------
    # Shutdown
    # ---------------------------------------------------------

    def shutdown(self):
        with self._lock:
            if not self._accepting_tasks:
                return

            self._accepting_tasks = False

            pending_tasks = []

            for task in self._tasks.values():
                if task.status in (
                    TaskStatus.PENDING,
                    TaskStatus.RUNNING,
                ):
                    task.cancel_event.set()

                    if task.status == TaskStatus.PENDING:
                        if task.future and task.future.cancel():
                            task.status = TaskStatus.CANCELLED
                            pending_tasks.append(task.id)

        for task_id in pending_tasks:
            self._emit_status(
                task_id,
                TaskStatus.CANCELLED,
            )

        self._executor.shutdown(
            wait=True,
            cancel_futures=True,
        )
