
import os
import shutil
import uuid
from pathlib import Path
from typing import Optional, List

from fastapi import (
    FastAPI,
    Depends,
    UploadFile,
    File,
    Form,
    HTTPException,
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from backend.app.database import engine, Base, get_db, SessionLocal
from backend.app import models, schemas
from backend.app.ai_analyzer import analyze_report_image


# ============================================================
# PATH CONFIGURATION
# ============================================================

# Project root: CityPulse/
BASE_DIR = Path(__file__).resolve().parent.parent

FRONTEND_DIR = BASE_DIR / "frontend"
UPLOAD_DIR = BASE_DIR / "uploads"

# Create uploads directory if missing
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


# ============================================================
# DATABASE INITIALIZATION
# ============================================================

Base.metadata.create_all(bind=engine)


# ============================================================
# FASTAPI APPLICATION
# ============================================================

app = FastAPI(
    title="CityPulse API",
    version="1.0.0",
    description="CityPulse - Urban Reporting and Management API",
)


# ============================================================
# CORS CONFIGURATION
# ============================================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================
# STATIC FILES
# ============================================================

if FRONTEND_DIR.exists():
    app.mount(
        "/static",
        StaticFiles(directory=str(FRONTEND_DIR)),
        name="static",
    )
else:
    print(f"WARNING: Frontend directory not found: {FRONTEND_DIR}")


app.mount(
    "/uploads",
    StaticFiles(directory=str(UPLOAD_DIR)),
    name="uploads",
)


# ============================================================
# INITIAL DATA SEEDING
# ============================================================

def seed_initial_data():
    db = SessionLocal()

    try:
        if db.query(models.Report).count() == 0:

            samples = [
                models.Report(
                    title="Nid-de-poule profond Avenue Mohammed V",
                    category="Voirie & Nids-de-poule",
                    description=(
                        "Chaussée affaissée dangereuse pour les deux-roues "
                        "près du croisement."
                    ),
                    latitude=34.0181,
                    longitude=-6.8356,
                    address="Avenue Mohammed V, Rabat",
                    status="En cours",
                    priority="Haute",
                    ai_analysis=(
                        "Dégradation chaussée détectée "
                        "(Asphalte fissuré)"
                    ),
                    ai_confidence=0.95,
                    assigned_team="Équipe Voirie Centre",
                ),

                models.Report(
                    title="Dépôt sauvage près du Parc Hassan II",
                    category="Déchets & Propreté",
                    description=(
                        "Encombrants et sacs poubelles accumulés "
                        "sur le trottoir."
                    ),
                    latitude=34.0125,
                    longitude=-6.8312,
                    address="Quartier Hassan, Rabat",
                    status="En attente",
                    priority="Haute",
                    ai_analysis=(
                        "Accumulation de déchets urbains détectée"
                    ),
                    ai_confidence=0.97,
                    assigned_team="Brigade Propreté Sud",
                ),

                models.Report(
                    title=(
                        "Lampadaire éteint Boulevard de la Résistance"
                    ),
                    category="Éclairage public",
                    description=(
                        "Zone très sombre le soir au niveau "
                        "du passage piéton."
                    ),
                    latitude=34.0234,
                    longitude=-6.8410,
                    address="Boulevard de la Résistance, Rabat",
                    status="Résolu",
                    priority="Moyenne",
                    ai_analysis=(
                        "Lampadaire défectueux / absence de luminosité"
                    ),
                    ai_confidence=0.90,
                    assigned_team="Équipe Éclairage Urbain",
                ),
            ]

            db.add_all(samples)
            db.commit()

            print("Initial CityPulse data inserted successfully.")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


seed_initial_data()


# ============================================================
# FRONTEND
# ============================================================

@app.get("/")
def serve_frontend():

    index_file = FRONTEND_DIR / "index.html"

    if not index_file.exists():
        raise HTTPException(
            status_code=404,
            detail="Frontend index.html not found",
        )

    return FileResponse(str(index_file))


# ============================================================
# GET ALL REPORTS
# ============================================================

@app.get(
    "/api/reports",
    response_model=List[schemas.ReportOut],
)
def list_reports(
    category: Optional[str] = None,
    status: Optional[str] = None,
    db: Session = Depends(get_db),
):

    query = db.query(models.Report).order_by(
        models.Report.created_at.desc()
    )

    if category and category != "Toutes":
        query = query.filter(
            models.Report.category == category
        )

    if status and status != "Tous":
        query = query.filter(
            models.Report.status == status
        )

    return query.all()


# ============================================================
# CREATE REPORT
# ============================================================

@app.post(
    "/api/reports",
    response_model=schemas.ReportOut,
)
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

        ext = Path(photo.filename).suffix or ".jpg"

        filename = f"before_{uuid.uuid4().hex}{ext}"

        saved_path = UPLOAD_DIR / filename

        try:
            with open(saved_path, "wb") as buffer:
                shutil.copyfileobj(photo.file, buffer)

        finally:
            await photo.close()

        photo_url = f"/uploads/{filename}"

    # AI image analysis
    ai_label, ai_conf, suggested_priority = analyze_report_image(
        str(saved_path) if saved_path else None,
        category,
    )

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

    try:
        db.add(new_report)
        db.commit()
        db.refresh(new_report)

    except Exception:
        db.rollback()
        raise

    return new_report


# ============================================================
# UPDATE REPORT
# ============================================================

@app.patch(
    "/api/reports/{report_id}",
    response_model=schemas.ReportOut,
)
def update_report(
    report_id: int,
    payload: schemas.ReportStatusUpdate,
    db: Session = Depends(get_db),
):

    report = (
        db.query(models.Report)
        .filter(models.Report.id == report_id)
        .first()
    )

    if not report:
        raise HTTPException(
            status_code=404,
            detail="Signalement introuvable",
        )

    if payload.status is not None:
        report.status = payload.status

    if payload.priority is not None:
        report.priority = payload.priority

    if payload.assigned_team is not None:
        report.assigned_team = payload.assigned_team

    try:
        db.commit()
        db.refresh(report)

    except Exception:
        db.rollback()
        raise

    return report


# ============================================================
# RESOLVE REPORT WITH AFTER PHOTO
# ============================================================

@app.post(
    "/api/reports/{report_id}/resolve",
    response_model=schemas.ReportOut,
)
async def resolve_report_with_photo(
    report_id: int,
    photo_after: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db),
):

    report = (
        db.query(models.Report)
        .filter(models.Report.id == report_id)
        .first()
    )

    if not report:
        raise HTTPException(
            status_code=404,
            detail="Signalement introuvable",
        )

    if photo_after and photo_after.filename:

        ext = Path(photo_after.filename).suffix or ".jpg"

        filename = f"after_{uuid.uuid4().hex}{ext}"

        saved_path = UPLOAD_DIR / filename

        try:
            with open(saved_path, "wb") as buffer:
                shutil.copyfileobj(photo_after.file, buffer)

        finally:
            await photo_after.close()

        report.photo_after_url = f"/uploads/{filename}"

    report.status = "Résolu"

    try:
        db.commit()
        db.refresh(report)

    except Exception:
        db.rollback()
        raise

    return report


# ============================================================
# DELETE REPORT
# ============================================================

@app.delete("/api/reports/{report_id}")
def delete_report(
    report_id: int,
    db: Session = Depends(get_db),
):

    report = (
        db.query(models.Report)
        .filter(models.Report.id == report_id)
        .first()
    )

    if not report:
        raise HTTPException(
            status_code=404,
            detail="Signalement introuvable",
        )

    try:
        db.delete(report)
        db.commit()

    except Exception:
        db.rollback()
        raise

    return {"ok": True}


# ============================================================
# HEALTH CHECK
# ============================================================

@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "application": "CityPulse API",
        "version": "1.0.0",
    }
