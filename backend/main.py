import os
import shutil
import uuid
from typing import Optional, List
from fastapi import FastAPI, Depends, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from backend.app.database import engine, Base, get_db, SessionLocal
from backend.app import models, schemas
from backend.app.ai_analyzer import analyze_report_image

Base.metadata.create_all(bind=engine)

app = FastAPI(title="CityPulse API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")
app.mount("/static", StaticFiles(directory="frontend"), name="static")

def seed_initial_data():
    db = SessionLocal()
    try:
        if db.query(models.Report).count() == 0:
            samples = [
                models.Report(
                    title="Nid-de-poule profond Avenue Mohammed V",
                    category="Voirie & Nids-de-poule",
                    description="Chaussée affaissée dangereuse pour les deux-roues près du croisement.",
                    latitude=34.0181,
                    longitude=-6.8356,
                    address="Avenue Mohammed V, Rabat",
                    status="En cours",
                    priority="Haute",
                    ai_analysis="Dégradation chaussée détectée (Asphalte fissuré)",
                    ai_confidence=0.95,
                    assigned_team="Équipe Voirie Centre",
                ),
                models.Report(
                    title="Dépôt sauvage près du Parc Hassan II",
                    category="Déchets & Propreté",
                    description="Encombrants et sacs poubelles accumulés sur le trottoir.",
                    latitude=34.0125,
                    longitude=-6.8312,
                    address="Quartier Hassan, Rabat",
                    status="En attente",
                    priority="Haute",
                    ai_analysis="Accumulation de déchets urbains détectée",
                    ai_confidence=0.97,
                    assigned_team="Brigade Propreté Sud",
                ),
                models.Report(
                    title="Lampadaire éteint Boulevard de la Résistance",
                    category="Éclairage public",
                    description="Zone très sombre le soir au niveau du passage piéton.",
                    latitude=34.0234,
                    longitude=-6.8410,
                    address="Boulevard de la Résistance, Rabat",
                    status="Résolu",
                    priority="Moyenne",
                    ai_analysis="Lampadaire défectueux / absence de luminosité",
                    ai_confidence=0.90,
                    assigned_team="Équipe Éclairage Urbain",
                ),
            ]
            db.add_all(samples)
            db.commit()
    finally:
        db.close()

seed_initial_data()

@app.get("/")
def serve_frontend():
    return FileResponse("frontend/index.html")

@app.get("/api/reports", response_model=List[schemas.ReportOut])
def list_reports(
    category: Optional[str] = None,
    status: Optional[str] = None,
    db: Session = Depends(get_db),
):
    query = db.query(models.Report).order_by(models.Report.created_at.desc())
    if category and category != "Toutes":
        query = query.filter(models.Report.category == category)
    if status and status != "Tous":
        query = query.filter(models.Report.status == status)
    return query.all()

@app.post("/api/reports", response_model=schemas.ReportOut)
async def create_report(
    title: str = Form(...),
    category: str = Form(...),
    description: str = Form(""),
    latitude: float = Form(...),
    longitude: float = Form(...),
    address: str = Form("Rabat, Maroc"),
    photo: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db),
):
    photo_url = None
    saved_path = None
    if photo and photo.filename:
        ext = os.path.splitext(photo.filename)[1] or ".jpg"
        filename = f"before_{uuid.uuid4().hex}{ext}"
        saved_path = os.path.join(UPLOAD_DIR, filename)
        with open(saved_path, "wb") as buffer:
            shutil.copyfileobj(photo.file, buffer)
        photo_url = f"/uploads/{filename}"

    ai_label, ai_conf, suggested_priority = analyze_report_image(saved_path, category)

    new_report = models.Report(
        title=title,
        category=category,
        description=description,
        latitude=latitude,
        longitude=longitude,
        address=address,
        status="En attente",
        priority=suggested_priority,
        ai_analysis=ai_label,
        ai_confidence=ai_conf,
        photo_before_url=photo_url,
    )
    db.add(new_report)
    db.commit()
    db.refresh(new_report)
    return new_report

@app.patch("/api/reports/{report_id}", response_model=schemas.ReportOut)
def update_report(
    report_id: int,
    payload: schemas.ReportStatusUpdate,
    db: Session = Depends(get_db),
):
    report = db.query(models.Report).filter(models.Report.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Signalement introuvable")
    if payload.status:
        report.status = payload.status
    if payload.priority:
        report.priority = payload.priority
    if payload.assigned_team:
        report.assigned_team = payload.assigned_team
    db.commit()
    db.refresh(report)
    return report

@app.post("/api/reports/{report_id}/resolve", response_model=schemas.ReportOut)
async def resolve_report_with_photo(
    report_id: int,
    photo_after: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db),
):
    report = db.query(models.Report).filter(models.Report.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Signalement introuvable")

    if photo_after and photo_after.filename:
        ext = os.path.splitext(photo_after.filename)[1] or ".jpg"
        filename = f"after_{uuid.uuid4().hex}{ext}"
        saved_path = os.path.join(UPLOAD_DIR, filename)
        with open(saved_path, "wb") as buffer:
            shutil.copyfileobj(photo_after.file, buffer)
        report.photo_after_url = f"/uploads/{filename}"

    report.status = "Résolu"
    db.commit()
    db.refresh(report)
    return report

@app.delete("/api/reports/{report_id}")
def delete_report(report_id: int, db: Session = Depends(get_db)):
    report = db.query(models.Report).filter(models.Report.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Signalement introuvable")
    db.delete(report)
    db.commit()
    return {"ok": True}
