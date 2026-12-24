from typing import Any, Tuple
import sys
import json

def _rpc_error(req_id: Any, code: int, message: str) -> dict[str, Any]:
    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": code, "message": message},
    }

def emit_notification(job_id: str, result: Any, out: Any = sys.stdout) -> None:
    """Write a JSON-RPC 2.0 notification (no id) on a single line."""
    payload = {"jsonrpc": "2.0", "result": result, "id": job_id}
    out.write(json.dumps(payload, separators=(",", ":")) + "\n")
    out.flush()


def format_rpc_line(raw: str) -> Tuple[str, str, dict[str, Any]]|None:
    """Parse one stdin line, dispatch it, and return a serialized response line."""
    line = raw.strip()
    if not line:
        return None
    try:
        request = json.loads(line)
    except json.JSONDecodeError as exc:
        raise Exception(json.dumps(_rpc_error(None, -32700, f"Parse error: {exc}"), ensure_ascii=False))

    if not isinstance(request, dict):
        raise Exception(json.dumps(_rpc_error(None, -32600, "Invalid Request"), ensure_ascii=False))

    # Isolate request keys
    req_id = request.get("id")
    method = request.get("method")
    params = request.get("params", {})

    # Validate JSONRPC Version
    if request.get("jsonrpc") != "2.0":
        raise Exception(json.dumps(_rpc_error(None, -32500, "Unsupported JSON-RPC version")))

    # Validate params input type
    if not isinstance(params, dict):
        raise Exception(json.dumps(_rpc_error(None, -32600, "Request params must be an object")))

    return req_id, method, params