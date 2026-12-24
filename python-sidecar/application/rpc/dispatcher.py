import json
import logging
import traceback
from typing import Any, Callable, Dict, List

from application.app import Application
from application.rpc.schemas import JRPCRequest, JRPCResponse, JRPCErrorResponse, JRPCError
from common.schema import PersonSearchResult, FaceAnalysisResult


class RpcDispatcher:

    def __init__(self, application: Application):
        self.application = application
        self.logger = logging.getLogger(__name__)
        # Register available handlers that frontend can use
        self.method_registry: Dict[str, Callable] = {
            "queue.rescan": self.queue_rescan,
            "scan.fetch": self.fetch_scan_result,
            "faces.purge": self.purge_faces,
            "people.fetch": self.fetch_people,
            "queue.fetch": self.fetch_queue,
            "person.assign": self.assign_person,
            "person.accept": self.accept_match,
            "person.create": self.create_person,
            "person.search": self.search_people,
            "scan.start": self.scan_start,
            "task.get": self.task_get,
            "task.cancel": self.task_cancel,
        }

    def dispatch(self, request: JRPCRequest) -> JRPCResponse | JRPCErrorResponse:
        self.logger.debug("Request: %s", json.dumps(request.model_dump()))
        # Get callable from registry using request method
        handler = self.method_registry.get(request.method)
        if handler is None:
            return self._error(request.id, -32601, "Method not found",)
        try:
            # Execute callable
            result = handler(request.params)
            # Construct response object including result
            return JRPCResponse(id=request.id, result=result)
        except ValueError as exc:
            self.logger.debug(traceback.format_exc())
            # Construct error response
            return self._error(request.id, -32602, str(exc),)
        except Exception: # noqa
            self.logger.debug(traceback.format_exc())
            # Construct error response
            return self._error(request.id, -32603, "Internal error",)

    @staticmethod
    def _error(request_id, code: int, message: str) -> JRPCErrorResponse:
        return JRPCErrorResponse(id=request_id, error=JRPCError(code=code, message=message))

    # -----------------------------------
    #   Handlers
    # -----------------------------------

    def scan_start(self, params: dict) -> dict:
        """Start scan job"""
        # Get paths from params
        paths = params.get("paths")
        # Validate paths
        if not isinstance(paths, list) or not paths:
            raise ValueError("'paths' must be a non-empty list")
        # Run scan job
        return self.application.scan(paths)

    def search_people(self, params: dict) -> dict:
        """Search people"""
        # Pull query string
        query = params.get("query", "")
        # Execute search people method
        people: List[PersonSearchResult] = self.application.search_people(query)
        # Return people response
        return {"people": [p.model_dump(mode="json") for p in people]}

    def create_person(self, params: dict) -> dict:
        """Create person"""
        name = params.get("name")
        review_id = params.get("review_id")
        res = self.application.create_person_from_face(name=name, review_id=review_id)
        return {"person": res.model_dump(mode="json")}

    def accept_match(self, params: dict) -> dict:
        """Approve match given in review model"""
        review_id = params.get("review_id")
        res = self.application.accept_match(review_id)
        return {"status": "success" if res else "failed"}

    def assign_person(self, params: dict) -> dict:
        """Assign person to review item"""
        review_id = params.get("review_id")
        person_id = params.get("person_id")
        res = self.application.assign_person(review_id, person_id)
        return {"status": "success" if res else "failed"}

    def fetch_queue(self, params: dict) -> dict:
        """Fetch queue"""
        limit = params.get("limit", 20)
        offset = params.get("offset", 0)
        res = self.application.fetch_queue(limit, offset)
        return {"items": [i.model_dump(exclude={"embedding"}) for i in res]}

    def fetch_people(self, params: dict) -> dict:
        """Fetch people"""
        limit = params.get("limit", 20)
        offset = params.get("offset", 0)
        people = self.application.fetch_people(limit, offset)
        return {"people": [i.model_dump(mode="json") for i in people]}

    def task_get(self, params: dict) -> dict:
        task_id = params.get("task_id")

        if not isinstance(task_id, str) or not task_id:
            raise ValueError("'task_id' is required")

        task = self.application.get_task(task_id)

        if task is None:
            raise ValueError("Task not found")

        def format_result(result: Any) -> Any:
            if isinstance(result, list) and len(result) > 0 and all(isinstance(i, FaceAnalysisResult) for i in result):
                logging.getLogger(__name__).debug("World")
                return [i.model_dump(mode="json", exclude={"embedding"}) for i in result]
            return result

        return {
            "id": task.id,
            "status": task.status.value,
            "progress": task.progress,
            "total": task.total,
            "message": task.message,
            "result": format_result(task.result),
            "error": task.error,
        }

    def task_cancel(self, params: dict) -> dict:
        task_id = params.get("task_id")

        if not isinstance(task_id, str) or not task_id:
            raise ValueError("'task_id' is required")

        cancelled = self.application.cancel_task(task_id)

        return {"cancelled": cancelled}

    def purge_faces(self, params: dict):
        res = self.application.purge_faces()
        return {"status": "success" if res else "failed"}

    def fetch_scan_result(self, params) -> dict:
        job_id = params.get("job_id")
        results = self.application.fetch_scan_result(job_id)
        return results.model_dump(mode="json", exclude={"embedding"})

    def queue_rescan(self, params: dict) -> dict:
        return self.application.queue_rescan()

