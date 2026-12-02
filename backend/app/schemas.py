from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class ReportOut(BaseModel):
    id: int
    title: str
    category: str
    description: Optional[str]
    latitude: float
    longitude: float
    address: Optional[str]
    status: str
    priority: str
    ai_analysis: Optional[str]
    ai_confidence: Optional[float]
    photo_before_url: Optional[str]
    photo_after_url: Optional[str]
    assigned_team: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True

class ReportStatusUpdate(BaseModel):
    status: Optional[str] = None
    priority: Optional[str] = None
    assigned_team: Optional[str] = None
