from sqlalchemy import Column, Integer, String, Float, DateTime, Text
from datetime import datetime, timezone
from .database import Base

class Report(Base):
    __tablename__ = "reports"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False)
    category = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    address = Column(String(255), nullable=True)
    status = Column(String(50), default="En attente")  # En attente, En cours, Résolu
    priority = Column(String(50), default="Moyenne")   # Basse, Moyenne, Haute, Critique
    ai_analysis = Column(String(255), nullable=True)
    ai_confidence = Column(Float, nullable=True)
    photo_before_url = Column(String(255), nullable=True)
    photo_after_url = Column(String(255), nullable=True)
    assigned_team = Column(String(100), default="Équipe Voirie Nord")
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
