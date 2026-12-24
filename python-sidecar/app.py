
# application.py

import json
import logging
import sys
import threading

from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4


class Application:

    def __init__(self, max_workers=2):

        self.running = threading.Event()
        self.output_lock = threading.Lock()
        self.tasks_lock = threading.Lock()
        self.shutdown_lock = threading.Lock()

        self.executor = ThreadPoolExecutor(
            max_workers=max_workers,
            thread_name_prefix="sidecar-worker"
        )

        self.tasks = {}
        self.handlers = {}
        self._shutdown = False

        # Initialise application services.
        self.database = None
        self.face_service = None

        self._register_handlers()

    # -----------------------------------------------
    # Lifecycle
    # -----------------------------------------------

    def run(self):

        self.running.set()

        self.send_notification("application.ready", {})

        try:
            while self.running.is_set():

                line = sys.stdin.readline()

                if not line:
                    break

                try:
                    request = json.loads(line)
                    response = self.handle_request(request)

                    if response is not None:
                        self.send_response(response)

                except json.JSONDecodeError:
                    logging.error("Invalid JSON received")

                except Exception:
                    logging.exception("Request processing failed")

        finally:
            self.shutdown()

    def shutdown(self):

        with self.shutdown_lock:

            if self._shutdown:
                return

            self._shutdown = True
            self.running.clear()

        logging.info("Shutting down application")

        self.executor.shutdown(
            wait=True,
            cancel_futures=True
        )

        if self.database:
            self.database.close()

        logging.info("Application shutdown complete")

    # -----------------------------------------------
    # RPC registration and dispatch
    # -----------------------------------------------

    def _register_handlers(self):

        self.handlers = {
            "ping": self.handle_ping,
            "scan_directory": self.handle_scan_directory,
            "get_task_status": self.handle_get_task_status,
            "cancel_task": self.handle_cancel_task,
            "shutdown": self.handle_shutdown
        }

    def handle_request(self, request):

        if not isinstance(request, dict):
            return self.error_response(None, -32600, "Invalid Request")

        request_id = request.get("id")
        is_notification = "id" not in request

        if request.get("jsonrpc") != "2.0":
            return self.error_response(
                request_id, -32600, "Invalid Request"
            ) if not is_notification else None

        method = request.get("method")
        params = request.get("params", {})

        if not isinstance(method, str):
            return self.error_response(
                request_id, -32600, "Invalid Request"
            ) if not is_notification else None

        if not isinstance(params, (dict, list)):
            return self.error_response(
                request_id, -32600, "Invalid params"
            ) if not is_notification else None

        handler = self.handlers.get(method)

        if handler is None:
            return self.error_response(
                request_id, -32601, "Method not found"
            ) if not is_notification else None

        if not isinstance(params, dict):
            return self.error_response(
                request_id, -32602, "Invalid params"
            ) if not is_notification else None

        try:
            result = handler(params)

            if is_notification:
                return None

            return {
                "jsonrpc": "2.0",
                "id": request_id,
                "result": result
            }

        except Exception:
            logging.exception("RPC handler failed: %s", method)

            if is_notification:
                return None

            return self.error_response(
                request_id, -32603, "Internal error"
            )

    # -----------------------------------------------
    # Output
    # -----------------------------------------------

    def _send_message(self, message):

        encoded = json.dumps(message)

        with self.output_lock:
            sys.stdout.write(encoded + "\n")
            sys.stdout.flush()

    def send_response(self, response):
        self._send_message(response)

    def send_notification(self, method, params):
        self._send_message({
            "jsonrpc": "2.0",
            "method": method,
            "params": params
        })

    @staticmethod
    def error_response(request_id, code, message):
        return {
            "jsonrpc": "2.0",
            "id": request_id,
            "error": {
                "code": code,
                "message": message
            }
        }

    # -----------------------------------------------
    # Task management
    # -----------------------------------------------

    def submit_task(self, func, *args, **kwargs):

        task_id = str(uuid4())
        cancel_event = threading.Event()

        # Prevent worker execution until its task record
        # has been registered.
        start_event = threading.Event()

        future = self.executor.submit(
            self._execute_task,
            start_event,
            task_id,
            func,
            cancel_event,
            args,
            kwargs
        )

        with self.tasks_lock:
            self.tasks[task_id] = {
                "future": future,
                "cancel_event": cancel_event,
                "status": "running",
                "result": None,
                "error": None
            }

        start_event.set()

        return task_id

    def _execute_task(
        self,
        start_event,
        task_id,
        func,
        cancel_event,
        args,
        kwargs
    ):

        start_event.wait()

        try:

            result = func(
                *args,
                cancel_event=cancel_event,
                **kwargs
            )

            if cancel_event.is_set():
                self._update_task(
                    task_id, "cancelled"
                )

                self.send_notification(
                    "task.cancelled",
                    {"task_id": task_id}
                )
                return

            self._update_task(
                task_id, "completed", result=result
            )

            self.send_notification(
                "task.completed",
                {
                    "task_id": task_id,
                    "result": result
                }
            )

        except Exception as exc:

            logging.exception("Task failed: %s", task_id)

            self._update_task(
                task_id, "failed", error=str(exc)
            )

            self.send_notification(
                "task.failed",
                {
                    "task_id": task_id,
                    "error": str(exc)
                }
            )

    def _update_task(self, task_id, status, **kwargs):

        with self.tasks_lock:
            task = self.tasks.get(task_id)

            if task:
                task.update({
                    "status": status,
                    **kwargs
                })

    # -----------------------------------------------
    # RPC handlers
    # -----------------------------------------------

    def handle_ping(self, params):
        return {"status": "ok"}

    def handle_scan_directory(self, params):

        directory = params.get("directory")

        if not directory:
            raise ValueError("Directory is required")

        task_id = self.submit_task(
            self.scan_directory_task,
            directory
        )

        return {
            "task_id": task_id,
            "status": "running"
        }

    def handle_get_task_status(self, params):

        task_id = params.get("task_id")

        with self.tasks_lock:

            task = self.tasks.get(task_id)

            if not task:
                return None

            return {
                "task_id": task_id,
                "status": task["status"],
                "result": task["result"],
                "error": task["error"]
            }

    def handle_cancel_task(self, params):

        task_id = params.get("task_id")

        with self.tasks_lock:

            task = self.tasks.get(task_id)

            if not task:
                return {"success": False}

            if task["status"] != "running":
                return {"success": False}

            # Cooperative cancellation for running tasks.
            task["cancel_event"].set()

            # Also attempt to cancel if not yet started.
            task["future"].cancel()

            return {"success": True}

    def handle_shutdown(self, params):

        self.running.clear()

        return {"status": "shutting_down"}

    # -----------------------------------------------
    # Background operations
    # -----------------------------------------------

    def scan_directory_task(self, directory, cancel_event):

        logging.info("Scanning directory: %s", directory)

        # Replace with your actual scanning implementation.

        return {
            "directory": directory,
            "processed": 0
        }


if __name__ == "__main__":

    logging.basicConfig(
        stream=sys.stderr,
        level=logging.INFO
    )

    app = Application(max_workers=2)
    app.run()
