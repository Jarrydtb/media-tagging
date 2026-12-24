from typing import Dict, Any, Literal

from pydantic import BaseModel, Field, ConfigDict


class JRPCBase(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
    )

    jsonrpc: Literal["2.0"] = "2.0"

class JRPCRequest(JRPCBase):
    id: int|str|None = Field(default=None, alias="id")
    method: str = Field(..., alias="method")
    params: Dict[str, Any] = Field(..., alias="params")


class JRPCResult(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    task_id: str | None = None
    status: str | None = None
    progress: int = 0
    total: int = 0
    message: str | None = None
    data: Any = None
    error: str | None = None


class JRPCResponse(BaseModel):
    jsonrpc: str = "2.0"
    id: str | int | None
    result: Any

class JRPCError(BaseModel):
    code: int
    message: str
    data: Any | None = None


class JRPCErrorResponse(JRPCBase):
    id: str | int | None
    error: JRPCError