import json
import logging
import sys
import traceback
from typing import TextIO

from .dispatcher import RpcDispatcher
from .schemas import JRPCRequest, JRPCResponse, JRPCErrorResponse


class RpcServer:

    def __init__(self, dispatcher: RpcDispatcher, stdin: TextIO = sys.stdin, stdout: TextIO = sys.stdout):
        self.dispatcher = dispatcher
        self.stdin = stdin
        self.stdout = stdout
        self.running = False
        self.logger = logging.getLogger(__name__)

    def send(self, message: dict):
        msg = json.dumps(message)
        self.stdout.write(msg + "\n")
        self.stdout.flush()

    def serve(self):
        self.running = True

        while self.running:
            # Read line from Sys standard input
            line = self.stdin.readline()

            if not line:
                break

            try:
                # Get Dict from String
                payload = json.loads(line)
                # Create JRPCRequest object from dict.
                request: JRPCRequest = JRPCRequest.model_validate(payload)
                # Pass request object to dispatcher and obtain response object
                response: JRPCResponse | JRPCErrorResponse = self.dispatcher.dispatch(request)
                # If response exists, flush to stdout
                if response is not None:
                    # self.logger.debug("Response: %s", response.result if response is not None else None)
                    self.send(response.model_dump(by_alias=True))

            except Exception as exc:
                self.logger.error("Exception: %s", traceback.format_exc())
                self.send({
                    "jsonrpc": "2.0",
                    "id": None,
                    "error": {
                        "code": -32700,
                        "message": "Parse error",
                        "data": str(exc),
                    },
                })

    def stop(self):
        self.running = False