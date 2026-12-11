from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class SessionOut(BaseModel):
    id: UUID
    device_info: str
    user_agent: str
    ip_address: str
    last_active: datetime
    created_at: datetime
