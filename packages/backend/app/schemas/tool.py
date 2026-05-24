from datetime import datetime

from pydantic import BaseModel


class ToolResponse(BaseModel):
    id: int
    code: str
    name: str
    description: str | None
    category: str
    icon: str | None
    is_enabled: bool
    display_order: int

    model_config = {"from_attributes": True}


class UsageLogResponse(BaseModel):
    id: int
    user_id: int
    tool_code: str | None = None
    tool_name: str | None = None
    action: str
    status: str
    input_summary: dict | None
    output_summary: dict | None
    error_message: str | None
    duration_ms: int | None
    created_at: datetime

    model_config = {"from_attributes": True}
