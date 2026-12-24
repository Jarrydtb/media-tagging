import pytest
import io
import json
import time

from application.app import Application
from application.rpc.schemas import JRPCRequest
from application.task_manager import TaskStatus
from application.rpc.dispatcher import RpcDispatcher
from application.rpc.server import RpcServer


def wait_for_terminal_status(application, task_id, timeout=120):
    deadline = time.monotonic() + timeout

    while time.monotonic() < deadline:
        task = application.get_task(task_id)

        if task.status in {
            TaskStatus.COMPLETED,
            TaskStatus.FAILED,
            TaskStatus.CANCELLED,
        }:
            return task

        time.sleep(0.1)

    raise TimeoutError(f"Task {task_id} did not finish")


def test_rpc_scan_real_directory(test_config, database_path):
    # Setup test person with images
    person = list(test_config.keys())[0]
    train_dir = test_config[person]["train"].resolve()
    recognise_dir = test_config[person]["recognise"].resolve()

    assert train_dir.exists()
    assert train_dir.is_dir()

    assert recognise_dir.exists()
    assert recognise_dir.is_dir()

    # Create the application.
    application = Application(
        database_path=database_path,
        workers=1,
    )

    try:
        dispatcher = RpcDispatcher(application)

        rpc_input = io.StringIO(
            json.dumps({
                "jsonrpc": "2.0",
                "id": 1,
                "method": "scan.start",
                "params": {
                    "paths": [str(train_dir)],
                },
            }) + "\n"
            + json.dumps({
                "jsonrpc": "2.0",
                "id": 2,
                "method": "task.get",
                "params": {
                    # Replaced after the first response below.
                    "task_id": "PLACEHOLDER",
                },
            }) + "\n"
        )

        rpc_output = io.StringIO()

        server = RpcServer(
            dispatcher=dispatcher,
            stdin=rpc_input,
            stdout=rpc_output,
        )

        # Process the scan.start request.
        first_line = rpc_input.readline()
        first_request = json.loads(first_line)

        task_response = dispatcher.dispatch(
            JRPCRequest.model_validate(first_request)
        )

        first_result = task_response.result
        task_id = first_result["task_id"]

        # Process task.get while the scan is running.
        second_request = {
            "jsonrpc": "2.0",
            "id": 2,
            "method": "task.get",
            "params": {
                "task_id": task_id,
            },
        }

        second_response = dispatcher.dispatch(
            JRPCRequest.model_validate(second_request)
        )

        # The task should not have completed because of our delay.
        assert second_response.result["status"] in {
            "pending",
            "running",
        }

        # Wait for the actual scan to complete.
        task = wait_for_terminal_status(application, task_id)

        assert task.status == TaskStatus.COMPLETED
        assert task.error is None
        assert isinstance(task.result, list)

        print(f"Task ID: {task_id}")
        print(f"Status: {task.status.value}")
        print(f"Images scanned: {task.total}")
        print(f"Faces detected: {len(task.result)}")

    finally:
        application.shutdown()